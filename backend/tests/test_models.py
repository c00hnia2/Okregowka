import numpy as np
import pytest

from ml.evaluation import compare_models, walk_forward
from ml.models import CANDIDATE_MODELS, MODEL_REGISTRY, DixonColesModel, EloModel, make_model
from ml.models.base import Predictor, ScorePredictor
from ml.models.elo import goal_difference_multiplier
from ml.outcomes import Outcome
from tests.conftest import make_matches


@pytest.mark.parametrize("name", list(CANDIDATE_MODELS))
def test_candidates_return_valid_probabilities(name, league_matches):
    model = CANDIDATE_MODELS[name]().fit(league_matches)
    assert isinstance(model, Predictor)
    proba = model.predict_proba([("A", "B"), ("C", "Nowa drużyna")])
    assert proba.shape == (2, 3)
    assert np.all(proba >= 0)
    np.testing.assert_allclose(proba.sum(axis=1), 1, atol=1e-6)


def test_make_model_unknown_name():
    with pytest.raises(ValueError, match="Nieznany model"):
        make_model("xgboost")


def test_goal_difference_multiplier():
    assert goal_difference_multiplier(0) == 1
    assert goal_difference_multiplier(-1) == 1
    assert goal_difference_multiplier(2) == 1.5
    assert goal_difference_multiplier(5) == pytest.approx(2.0)


def test_elo_winner_gains_rating():
    elo = EloModel()
    elo.update("A", "B", 3, 0)
    assert elo.ratings["A"] > 1500 > elo.ratings["B"]
    assert elo.ratings["A"] + elo.ratings["B"] == pytest.approx(3000)


def test_dixon_coles_learns_strong_team():
    rows = [("25/26", "A", "B", 4, 0), ("25/26", "B", "A", 0, 3)] * 10
    rows += [("25/26", "A", "C", 3, 1), ("25/26", "C", "B", 1, 1)] * 5
    model = DixonColesModel(half_life=None).fit(make_matches(rows))
    assert model.converged
    proba = model.predict_proba([("A", "B")])[0]
    assert proba[Outcome.HOME_WIN] > 0.7
    assert sum(model.attack.values()) == pytest.approx(0, abs=1e-6)


def test_dixon_coles_score_matrix(league_matches):
    model = MODEL_REGISTRY["dixon_coles"]().fit(league_matches)
    assert isinstance(model, ScorePredictor)
    m = model.score_matrix("A", "B")
    assert m.shape == (11, 11)
    assert m.sum() == pytest.approx(1)


def test_dixon_coles_decay_weights():
    w = DixonColesModel(half_life=2)._weights(5)
    assert w[-1] == pytest.approx(1)
    assert w[-3] == pytest.approx(0.5)
    np.testing.assert_array_equal(DixonColesModel(half_life=None)._weights(3), np.ones(3))


def test_walk_forward_never_sees_future(league_matches):
    result = walk_forward(league_matches, CANDIDATE_MODELS["baseline"], min_train=20, step=5)
    assert result.predictions["match_index"].min() == 20
    assert len(result.predictions) == len(league_matches) - 20


def test_compare_models_sorted_by_rps(league_matches):
    candidates = {k: CANDIDATE_MODELS[k] for k in ("baseline", "elo")}
    table, results = compare_models(league_matches, candidates, min_train=20, step=8)
    assert table["rps"].is_monotonic_increasing
    assert set(results) == set(candidates)
