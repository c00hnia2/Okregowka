import itertools
import math
import random
from collections.abc import Iterator

import pandas as pd
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.api.deps import get_db, get_matches_loader
from app.core.config import Settings, get_settings
from app.core.database import Base, make_engine
from app.main import create_app
from ml.data_loader import REQUIRED_COLUMNS, prepare_matches

TEAMS = ["A", "B", "C", "D"]
ADMIN_TOKEN = "test-token"
ADMIN_HEADERS = {"X-Admin-Token": ADMIN_TOKEN}


def make_matches(rows: list[tuple]) -> pd.DataFrame:
    return prepare_matches(pd.DataFrame(rows, columns=REQUIRED_COLUMNS))


@pytest.fixture
def league_matches() -> pd.DataFrame:
    """Dwa sezony po dwie rundy każdy z każdym (pary powtarzają się w sezonie)."""
    rng = random.Random(0)
    rows = [
        (season, home, away, rng.randint(0, 4), rng.randint(0, 3))
        for season in ("24/25", "25/26")
        for _ in range(2)
        for home, away in itertools.permutations(TEAMS, 2)
    ]
    return make_matches(rows)


@pytest.fixture
def sheet_matches() -> pd.DataFrame:
    """Dane jak w arkuszu: każda para gospodarz–gość raz na sezon."""
    rng = random.Random(1)
    rows = [
        (season, home, away, rng.randint(0, 4), rng.randint(0, 3))
        for season in ("23/24", "24/25", "25/26")
        for home, away in itertools.permutations(TEAMS, 2)
    ]
    return make_matches(rows)


@pytest.fixture
def db_engine() -> Iterator[Engine]:
    engine = make_engine("sqlite://")
    Base.metadata.create_all(engine)
    yield engine
    engine.dispose()


@pytest.fixture
def db(db_engine: Engine) -> Iterator[Session]:
    with sessionmaker(bind=db_engine, autoflush=False, expire_on_commit=False)() as session:
        yield session


@pytest.fixture
def settings(tmp_path) -> Settings:
    return Settings(
        _env_file=None,
        database_url="sqlite://",
        artifacts_dir=tmp_path / "artifacts",
        admin_token=ADMIN_TOKEN,
        sync_interval_minutes=0,
        ai_player_enabled=False,
        jwt_secret="test-secret-test-secret-test-secret",
    )


@pytest.fixture
def sheet(sheet_matches: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Zmienny „arkusz”, który test może podmienić między synchronizacjami."""
    return {"matches": sheet_matches}


@pytest.fixture
def client(db_engine: Engine, settings: Settings, sheet) -> Iterator[TestClient]:
    factory = sessionmaker(bind=db_engine, autoflush=False, expire_on_commit=False)

    def _db() -> Iterator[Session]:
        with factory() as session:
            yield session

    app = create_app()
    app.dependency_overrides[get_db] = _db
    app.dependency_overrides[get_settings] = lambda: settings
    app.dependency_overrides[get_matches_loader] = lambda: lambda _source: sheet["matches"]
    with TestClient(app) as test_client:
        yield test_client


FIXTURES = {
    "season": "26/27",
    "round": 1,
    "matches": [
        {"home": "A", "away": "B", "kickoff": "2099-10-18T15:00:00+02:00"},
        {"home": "B", "away": "C", "kickoff": "2099-10-18T17:00:00+02:00"},
        {"home": "C", "away": "D", "kickoff": "2020-10-17T15:00:00+02:00"},
    ],
}


@pytest.fixture
def setup(client):
    """Terminarz z dwoma otwartymi meczami i jednym rozpoczętym oraz zalogowany gracz."""
    assert client.post("/api/admin/fixtures", json=FIXTURES, headers=ADMIN_HEADERS).is_success
    assert client.post("/api/admin/sync", headers=ADMIN_HEADERS).is_success
    token = client.post(
        "/api/auth/register",
        json={"username": "gracz", "email": "gracz@example.com", "password": "tajne-haslo"},
    ).json()["access_token"]
    matches = client.get("/api/matches", params={"status": "scheduled"}).json()
    by_home = {m["home_team"]["name"]: m for m in matches}
    return {
        "auth": {"Authorization": f"Bearer {token}"},
        "open": by_home["A"],
        "open2": by_home["B"],
        "started": by_home["C"],
    }


def bet_leg(match, **overrides):
    return {
        "match_id": match["id"],
        "market": "1x2",
        "selection": "home",
        "odds": match["prediction"]["odds"]["home"],
        **overrides,
    }


def place_coupons(client, setup, *coupons):
    return client.post("/api/bets", json={"coupons": list(coupons)}, headers=setup["auth"])


def place_single(client, setup, match=None, stake=100, **leg_overrides):
    return place_coupons(
        client, setup, {"stake": stake, "legs": [bet_leg(match or setup["open"], **leg_overrides)]}
    )


def player_balance(client, setup):
    return client.get("/api/me", headers=setup["auth"]).json()["balance"]


def expected_payout(stake, odds):
    cents = math.floor(round(stake * 100) * round(odds * 100) / 100)
    return cents / 100
