import itertools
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
