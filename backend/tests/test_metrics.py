import numpy as np
import pytest

from ml.metrics import (
    accuracy,
    brier_score,
    expected_calibration_error,
    log_loss,
    ranked_probability_score,
)
from ml.outcomes import Outcome

# Kolumny: [remis, gospodarz, gość]
PERFECT_HOME = np.array([[0.0, 1.0, 0.0]])


def test_perfect_prediction():
    actual = np.array([Outcome.HOME_WIN])
    assert ranked_probability_score(PERFECT_HOME, actual) == pytest.approx(0)
    assert brier_score(PERFECT_HOME, actual) == pytest.approx(0)
    assert log_loss(PERFECT_HOME, actual) == pytest.approx(0, abs=1e-9)
    assert accuracy(PERFECT_HOME, actual) == 1


def test_rps_penalizes_distant_errors_more():
    near = ranked_probability_score(PERFECT_HOME, np.array([Outcome.DRAW]))
    far = ranked_probability_score(PERFECT_HOME, np.array([Outcome.AWAY_WIN]))
    assert near == pytest.approx(0.5)
    assert far == pytest.approx(1.0)


def test_uniform_log_loss():
    proba = np.full((3, 3), 1 / 3)
    assert log_loss(proba, np.array([0, 1, 2])) == pytest.approx(np.log(3))


def test_ece_of_calibrated_forecast_is_small():
    rng = np.random.default_rng(0)
    proba = np.tile([0.3, 0.5, 0.2], (5000, 1))
    actual = rng.choice(3, size=5000, p=[0.3, 0.5, 0.2])
    assert expected_calibration_error(proba, actual) < 0.02
