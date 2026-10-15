import pytest

from ml.odds import Odds, fair_odds


def test_fair_odds():
    assert fair_odds(0.5) == pytest.approx(2.0)
    assert fair_odds(0.25) == pytest.approx(4.0)


def test_zero_probability_has_no_odds():
    assert fair_odds(0.0) is None


def test_odds_from_probabilities():
    odds = Odds.from_probabilities(0.5, 0.25, 0.25)
    assert (odds.home, odds.draw, odds.away) == pytest.approx((2.0, 4.0, 4.0))
