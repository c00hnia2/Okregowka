from decimal import Decimal

import pandas as pd
import pytest

from app.services.ai_player import AI_STAKE, AI_USERNAME
from tests.conftest import ADMIN_HEADERS, make_matches, place_single


def _sync(client):
    response = client.post("/api/admin/sync", headers=ADMIN_HEADERS)
    assert response.status_code == 200
    return response.json()


def _play(client, sheet, *results):
    played = make_matches([("26/27", home, away, hg, ag) for home, away, hg, ag in results])
    sheet["matches"] = pd.concat([sheet["matches"], played], ignore_index=True)
    return _sync(client)


@pytest.fixture
def ai_on(settings):
    settings.ai_player_enabled = True


def _register(client, username):
    response = client.post(
        "/api/auth/register",
        json={"username": username, "email": f"{username}@example.com", "password": "tajne-haslo"},
    )
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def test_ai_player_disabled_by_setting(client, setup):
    assert _sync(client)["ai_bets_placed"] == 0
    assert client.get("/api/leaderboard").json() == []


def test_ai_bets_once_on_each_open_match(client, setup, ai_on):
    assert _sync(client)["ai_bets_placed"] == 2  # trzeci mecz już się rozpoczął
    assert _sync(client)["ai_bets_placed"] == 0

    profile = client.get(f"/api/players/{AI_USERNAME}").json()
    assert profile["stats"]["is_bot"] is True
    assert profile["stats"]["bets_open"] == 2
    assert {b["status"] for b in profile["recent_bets"]} == {"open"}
    assert len(profile["recent_bets"]) == 2


def test_ai_picks_the_favourite(client, setup, ai_on, db):
    from sqlalchemy import select

    from app.models import Bet, BetLeg, User

    _sync(client)
    ai = db.scalar(select(User).where(User.username == AI_USERNAME))
    legs = db.scalars(select(BetLeg).join(Bet).where(Bet.user_id == ai.id)).all()
    by_match = {leg.match_id: leg for leg in legs}

    for match in (setup["open"], setup["open2"]):
        p = match["prediction"]
        favourite = max(
            [("home", p["p_home"]), ("draw", p["p_draw"]), ("away", p["p_away"])],
            key=lambda pick: pick[1],
        )[0]
        assert by_match[match["id"]].selection == favourite
    assert all(b.stake == AI_STAKE for b in db.scalars(select(Bet).where(Bet.user_id == ai.id)))


def test_ai_account_is_protected(client, setup, ai_on):
    _sync(client)
    taken = client.post(
        "/api/auth/register",
        json={"username": "ai_okregowka", "email": "x@example.com", "password": "tajne-haslo"},
    )
    assert taken.status_code == 409
    login = client.post(
        "/api/auth/login", json={"login": "ai@okregowka.invalid", "password": "cokolwiek"}
    )
    assert login.status_code == 401


def test_leaderboard_orders_by_profit(client, setup, sheet):
    winner = setup["auth"]
    loser = _register(client, "pechowiec")
    place_single(client, setup, stake=100)  # gospodarz A wygrywa
    client.post(
        "/api/bets",
        json={"coupons": [{"stake": 50, "legs": [{
            "match_id": setup["open"]["id"], "market": "1x2", "selection": "away",
            "odds": setup["open"]["prediction"]["odds"]["away"],
        }]}]},
        headers=loser,
    )

    _play(client, sheet, ("A", "B", 2, 0))

    board = client.get("/api/leaderboard").json()
    assert [row["username"] for row in board] == ["gracz", "pechowiec"]
    first, second = board
    assert first["position"] == 1
    assert first["bets_won"] == 1
    assert first["profit"] == pytest.approx(first["returned"] - 100)
    assert first["roi"] == pytest.approx(first["profit"] / 100)
    assert first["hit_rate"] == 1.0
    assert first["biggest_win"] == first["returned"]
    assert second["profit"] == -50
    assert second["roi"] == -1.0
    assert second["hit_rate"] == 0.0

    me = client.get("/api/me/stats", headers=winner).json()
    assert me == first


def test_open_bets_do_not_count_towards_profit(client, setup):
    place_single(client, setup, stake=100)
    [row] = client.get("/api/leaderboard").json()
    assert row["bets_open"] == 1
    assert row["bets_settled"] == 0
    assert row["profit"] == 0
    assert row["roi"] is None
    assert row["hit_rate"] is None


def test_player_profile_shows_settled_bets(client, setup, sheet):
    place_single(client, setup, stake=100)
    _play(client, sheet, ("A", "B", 2, 0))

    profile = client.get("/api/players/GRACZ").json()
    assert profile["stats"]["username"] == "gracz"
    assert profile["stats"]["position"] == 1
    assert [b["status"] for b in profile["recent_bets"]] == ["won"]


def test_player_without_bets(client, setup):
    profile = client.get("/api/players/gracz").json()
    assert profile["stats"]["position"] is None
    assert profile["stats"]["bets_settled"] == 0
    assert client.get("/api/me/stats", headers=setup["auth"]).json()["position"] is None


def test_human_open_bets_stay_private(client, setup):
    place_single(client, setup, stake=100)
    profile = client.get("/api/players/gracz").json()
    assert profile["stats"]["bets_open"] == 1
    assert profile["recent_bets"] == []


def test_ai_refills_wallet_when_broke(client, setup, ai_on, db):
    from sqlalchemy import select

    from app.models import TransactionKind, User
    from app.services.wallet import get_balance, post_transaction

    _sync(client)
    ai = db.scalar(select(User).where(User.username == AI_USERNAME))
    leftover = get_balance(db, ai.id) - Decimal("0.50")
    post_transaction(db, ai.id, -leftover, TransactionKind.ADJUSTMENT, "drain")
    db.commit()

    extra = {
        "season": "26/27",
        "round": 1,
        "matches": [{"home": "D", "away": "A", "kickoff": "2099-11-01T15:00:00+02:00"}],
    }
    report = client.post("/api/admin/fixtures", json=extra, headers=ADMIN_HEADERS).json()
    assert report["ai_bets_placed"] == 1
    assert get_balance(db, ai.id) > Decimal("900")


def test_unknown_player(client):
    assert client.get("/api/players/nikt").status_code == 404


def test_my_stats_require_login(client):
    assert client.get("/api/me/stats").status_code == 401
