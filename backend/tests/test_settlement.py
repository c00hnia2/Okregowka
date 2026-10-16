import math

import pandas as pd
import pytest

from app.models import BetLeg, BetMarket, BetSelection, BetStatus, Match, MatchStatus
from app.services.settlement import leg_outcome
from app.services.wallet import SIGNUP_BONUS
from tests.conftest import (
    ADMIN_HEADERS,
    bet_leg,
    expected_payout,
    make_matches,
    place_coupons,
    place_single,
    player_balance,
)


def _play(client, sheet, *results):
    """Dopisuje wyniki do „arkusza” i uruchamia synchronizację."""
    played = make_matches([("26/27", home, away, hg, ag) for home, away, hg, ag in results])
    sheet["matches"] = pd.concat([sheet["matches"], played], ignore_index=True)
    response = client.post("/api/admin/sync", headers=ADMIN_HEADERS)
    assert response.status_code == 200
    return response.json()["settlement"]


def _bets(client, setup):
    return {b["id"]: b for b in client.get("/api/me/bets", headers=setup["auth"]).json()}


def _wallet_kinds(client, setup):
    wallet = client.get("/api/me/wallet", headers=setup["auth"]).json()
    return [(t["kind"], t["amount"]) for t in wallet["transactions"]]


def test_won_single_is_paid_out(client, setup, sheet):
    bet = place_single(client, setup, stake=100).json()["bets"][0]

    report = _play(client, sheet, ("A", "B", 2, 1))

    assert report["bets_won"] == 1
    assert report["paid_out"] == bet["potential_payout"]
    settled = _bets(client, setup)[bet["id"]]
    assert settled["status"] == "won"
    assert settled["payout"] == bet["potential_payout"]
    assert settled["settled_at"] is not None
    assert settled["legs"][0]["status"] == "won"
    assert player_balance(client, setup) == pytest.approx(
        float(SIGNUP_BONUS) - 100 + bet["potential_payout"]
    )
    assert _wallet_kinds(client, setup)[0] == ("bet_payout", bet["potential_payout"])


def test_lost_single_pays_nothing(client, setup, sheet):
    bet = place_single(client, setup, stake=100).json()["bets"][0]

    _play(client, sheet, ("A", "B", 1, 1))

    settled = _bets(client, setup)[bet["id"]]
    assert settled["status"] == "lost"
    assert settled["payout"] == 0
    assert player_balance(client, setup) == float(SIGNUP_BONUS) - 100


def test_accumulator_is_lost_as_soon_as_one_leg_loses(client, setup, sheet):
    legs = [bet_leg(setup["open"]), bet_leg(setup["open2"])]
    bet = place_coupons(client, setup, {"stake": 10, "legs": legs}).json()["bets"][0]

    _play(client, sheet, ("A", "B", 0, 1))
    settled = _bets(client, setup)[bet["id"]]
    assert settled["status"] == "lost"
    assert [leg["status"] for leg in settled["legs"]] == ["lost", "open"]

    # Pozostałe zdarzenie dostaje wynik, ale kupon pozostaje przegrany.
    report = _play(client, sheet, ("B", "C", 3, 0))
    assert report["legs_settled"] == 1
    assert report["bets_settled"] == 0
    settled = _bets(client, setup)[bet["id"]]
    assert settled["status"] == "lost"
    assert [leg["status"] for leg in settled["legs"]] == ["lost", "won"]
    assert player_balance(client, setup) == float(SIGNUP_BONUS) - 10


def test_accumulator_waits_for_all_legs_then_pays(client, setup, sheet):
    legs = [bet_leg(setup["open"]), bet_leg(setup["open2"])]
    bet = place_coupons(client, setup, {"stake": 10, "legs": legs}).json()["bets"][0]

    report = _play(client, sheet, ("A", "B", 2, 0))
    assert report["legs_settled"] == 1
    assert report["bets_settled"] == 0
    assert _bets(client, setup)[bet["id"]]["status"] == "open"

    _play(client, sheet, ("B", "C", 1, 0))
    settled = _bets(client, setup)[bet["id"]]
    assert settled["status"] == "won"
    assert settled["payout"] == bet["potential_payout"]


@pytest.mark.parametrize(("selection", "status"), [("over", "won"), ("under", "lost")])
def test_goal_line_settlement(client, setup, sheet, selection, status):
    line = setup["open"]["prediction"]["goal_lines"][0]
    bet = place_single(
        client,
        setup,
        market="total_goals",
        selection=selection,
        line=line["line"],
        odds=line[f"odds_{selection}"],
    ).json()["bets"][0]

    goals = math.ceil(line["line"])
    _play(client, sheet, ("A", "B", goals, 0))
    assert _bets(client, setup)[bet["id"]]["status"] == status


def test_settlement_is_idempotent(client, setup, sheet):
    place_single(client, setup, stake=100)
    _play(client, sheet, ("A", "B", 2, 1))
    balance = player_balance(client, setup)

    response = client.post("/api/admin/sync", headers=ADMIN_HEADERS)
    assert response.json()["settlement"]["bets_settled"] == 0
    assert player_balance(client, setup) == balance


def test_cancelled_match_refunds_single(client, setup):
    bet = place_single(client, setup, stake=100).json()["bets"][0]

    response = client.post(
        f"/api/admin/matches/{setup['open']['id']}/cancel", headers=ADMIN_HEADERS
    )
    assert response.status_code == 200
    assert response.json()["bets_refunded"] == 1

    settled = _bets(client, setup)[bet["id"]]
    assert settled["status"] == "refunded"
    assert settled["payout"] == 100
    assert player_balance(client, setup) == float(SIGNUP_BONUS)
    assert _wallet_kinds(client, setup)[0] == ("bet_refund", 100)


def test_cancelled_leg_counts_as_odds_one(client, setup, sheet):
    legs = [bet_leg(setup["open"]), bet_leg(setup["open2"])]
    bet = place_coupons(client, setup, {"stake": 10, "legs": legs}).json()["bets"][0]

    client.post(f"/api/admin/matches/{setup['open2']['id']}/cancel", headers=ADMIN_HEADERS)
    pending = _bets(client, setup)[bet["id"]]
    assert pending["status"] == "open"
    assert [leg["status"] for leg in pending["legs"]] == ["open", "refunded"]

    _play(client, sheet, ("A", "B", 2, 0))
    settled = _bets(client, setup)[bet["id"]]
    assert settled["status"] == "won"
    assert [leg["status"] for leg in settled["legs"]] == ["won", "refunded"]
    assert settled["payout"] == expected_payout(10, settled["legs"][0]["odds"])


def test_cannot_cancel_finished_or_unknown_match(client, setup, sheet):
    _play(client, sheet, ("A", "B", 2, 0))
    cancel = f"/api/admin/matches/{setup['open']['id']}/cancel"
    assert client.post(cancel, headers=ADMIN_HEADERS).status_code == 409
    assert client.post("/api/admin/matches/9999/cancel", headers=ADMIN_HEADERS).status_code == 404
    assert client.post(cancel).status_code in (401, 403)


@pytest.mark.parametrize(
    ("home", "away", "selection", "expected"),
    [
        (2, 1, BetSelection.HOME, BetStatus.WON),
        (1, 1, BetSelection.DRAW, BetStatus.WON),
        (1, 1, BetSelection.HOME, BetStatus.LOST),
        (0, 3, BetSelection.AWAY, BetStatus.WON),
    ],
)
def test_leg_outcome_match_result(home, away, selection, expected):
    match = Match(status=MatchStatus.FINISHED, home_goals=home, away_goals=away)
    leg = BetLeg(market=BetMarket.MATCH_RESULT, selection=selection, odds=2.0)
    assert leg_outcome(leg, match) == expected


def test_leg_outcome_waits_for_result():
    match = Match(status=MatchStatus.SCHEDULED)
    leg = BetLeg(market=BetMarket.MATCH_RESULT, selection=BetSelection.HOME, odds=2.0)
    assert leg_outcome(leg, match) is None
