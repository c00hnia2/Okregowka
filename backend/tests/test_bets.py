import math

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Match, MatchStatus
from app.services.wallet import SIGNUP_BONUS
from tests.conftest import ADMIN_HEADERS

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


def _leg(match, **overrides):
    return {
        "match_id": match["id"],
        "market": "1x2",
        "selection": "home",
        "odds": match["prediction"]["odds"]["home"],
        **overrides,
    }


def _post(client, setup, *coupons):
    return client.post("/api/bets", json={"coupons": list(coupons)}, headers=setup["auth"])


def _single(client, setup, match=None, stake=100, **leg_overrides):
    return _post(
        client, setup, {"stake": stake, "legs": [_leg(match or setup["open"], **leg_overrides)]}
    )


def _balance(client, setup):
    return client.get("/api/me", headers=setup["auth"]).json()["balance"]


def _payout(stake, odds):
    cents = math.floor(round(stake * 100) * round(odds * 100) / 100)
    return cents / 100


def test_place_single_debits_wallet(client, setup):
    response = _single(client, setup)
    assert response.status_code == 201
    data = response.json()
    assert data["balance"] == SIGNUP_BONUS - 100
    [bet] = data["bets"]
    assert bet["kind"] == "single"
    assert bet["status"] == "open"
    assert bet["potential_payout"] == _payout(100, bet["odds"])
    assert bet["legs"][0]["match"]["home_team"]["name"] == "A"

    wallet = client.get("/api/me/wallet", headers=setup["auth"]).json()
    assert wallet["transactions"][0]["kind"] == "bet_stake"
    assert wallet["transactions"][0]["reference"] == f"bet:{bet['id']}"

    [mine] = client.get("/api/me/bets", headers=setup["auth"]).json()
    assert mine["id"] == bet["id"]
    assert client.get("/api/me/bets", params={"settled": True}, headers=setup["auth"]).json() == []


def test_accumulator_multiplies_odds(client, setup):
    legs = [
        _leg(setup["open"]),
        _leg(setup["open2"], selection="draw", odds=setup["open2"]["prediction"]["odds"]["draw"]),
    ]
    response = _post(client, setup, {"stake": 10, "legs": legs})
    assert response.status_code == 201
    [bet] = response.json()["bets"]
    assert bet["kind"] == "acca"
    leg_odds = [leg["odds"] for leg in bet["legs"]]
    assert bet["odds"] == round(math.prod(leg_odds), 2)
    assert bet["potential_payout"] == _payout(10, bet["odds"])
    assert _balance(client, setup) == SIGNUP_BONUS - 10


def test_stake_and_payout_have_cents(client, setup):
    response = _single(client, setup, stake=12.34)
    assert response.status_code == 201
    [bet] = response.json()["bets"]
    assert bet["stake"] == 12.34
    assert bet["potential_payout"] == _payout(12.34, bet["odds"])
    assert _balance(client, setup) == 987.66

    wallet = client.get("/api/me/wallet", headers=setup["auth"]).json()
    assert wallet["transactions"][0]["amount"] == -12.34
    assert wallet["transactions"][0]["balance_after"] == 987.66


def test_payout_is_rounded_down_to_cents():
    from decimal import Decimal

    from app.services.bets import payout_for

    assert payout_for(Decimal("13"), 7.77) == Decimal("101.01")
    assert payout_for(Decimal("0.99"), 1.01) == Decimal("0.99")
    assert payout_for(Decimal("50"), 8.24) == Decimal("412.00")


def test_accumulator_rejects_two_picks_from_one_match(client, setup):
    legs = [
        _leg(setup["open"]),
        _leg(setup["open"], selection="away", odds=setup["open"]["prediction"]["odds"]["away"]),
    ]
    assert _post(client, setup, {"stake": 10, "legs": legs}).status_code == 422


def test_several_singles_are_all_or_nothing(client, setup):
    ok = {"stake": 600, "legs": [_leg(setup["open"])]}
    too_much = {"stake": 600, "legs": [_leg(setup["open2"])]}
    response = _post(client, setup, ok, too_much)
    assert response.status_code == 422
    assert "Za mało punktów" in response.json()["detail"]
    assert _balance(client, setup) == SIGNUP_BONUS
    assert client.get("/api/me/bets", headers=setup["auth"]).json() == []

    assert _post(client, setup, ok, {**too_much, "stake": 400}).status_code == 201
    assert _balance(client, setup) == 0


def test_goal_line_bet(client, setup):
    goal_line = setup["open"]["prediction"]["goal_lines"][0]
    response = _single(
        client,
        setup,
        market="total_goals",
        selection="over",
        line=goal_line["line"],
        odds=goal_line["odds_over"],
    )
    assert response.status_code == 201
    assert response.json()["bets"][0]["legs"][0]["line"] == goal_line["line"]


def test_odds_changed_is_rejected_with_new_odds(client, setup):
    response = _single(client, setup, odds=99.0)
    assert response.status_code == 409
    [change] = response.json()["detail"]["changes"]
    assert change["match_id"] == setup["open"]["id"]
    assert change["odds"] == round(setup["open"]["prediction"]["odds"]["home"], 2)
    assert _balance(client, setup) == SIGNUP_BONUS


def test_cannot_bet_more_than_balance(client, setup):
    response = _single(client, setup, stake=float(SIGNUP_BONUS) + 0.01)
    assert response.status_code == 422
    assert "1000,00" in response.json()["detail"]
    assert _single(client, setup, stake=float(SIGNUP_BONUS)).status_code == 201
    assert _single(client, setup, stake=1).status_code == 422


def test_match_exposes_betting_open(setup):
    assert setup["open"]["betting_open"] is True
    assert setup["started"]["betting_open"] is False


def test_cannot_bet_after_kickoff(client, setup):
    response = _single(client, setup, match=setup["started"])
    assert response.status_code == 422
    assert "rozpoczął" in response.json()["detail"]


def test_started_match_rejects_whole_accumulator(client, setup):
    legs = [_leg(setup["open"]), _leg(setup["started"])]
    assert _post(client, setup, {"stake": 10, "legs": legs}).status_code == 422
    assert _balance(client, setup) == SIGNUP_BONUS


def test_cannot_bet_on_finished_match(client, setup, db_engine):
    with Session(db_engine) as session:
        match = session.scalar(select(Match).where(Match.id == setup["open"]["id"]))
        match.status = MatchStatus.FINISHED
        session.commit()
    assert _single(client, setup).status_code == 422


@pytest.mark.parametrize(
    "overrides",
    [
        {"market": "1x2", "selection": "over"},
        {"market": "total_goals", "selection": "over"},
        {"market": "total_goals", "selection": "over", "line": 0.5},
        {"market": "1x2", "line": 2.5},
    ],
)
def test_invalid_selection(client, setup, overrides):
    assert _single(client, setup, **overrides).status_code == 422


@pytest.mark.parametrize("stake", [0, -5, 100_001, 0.99, 10.005])
def test_invalid_stake(client, setup, stake):
    assert _single(client, setup, stake=stake).status_code == 422


def test_empty_coupon_rejected(client, setup):
    assert _post(client, setup, {"stake": 10, "legs": []}).status_code == 422


def test_bet_requires_login(client, setup):
    assert client.post("/api/bets", json={"coupons": []}).status_code == 401


def test_unknown_match(client, setup):
    assert _single(client, setup, match={**setup["open"], "id": 9999}).status_code == 404
