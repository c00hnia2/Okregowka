from ml.features import (
    FEATURE_COLUMNS,
    TeamEncoding,
    build_feature_matrix,
    compute_state_features,
)
from tests.conftest import make_matches


def test_features_use_only_past_matches():
    matches = make_matches([("25/26", "A", "B", 3, 0), ("25/26", "A", "B", 0, 0)])
    features, _ = compute_state_features(matches)
    first, second = features.iloc[0], features.iloc[1]
    assert first["Punkty_Sezon_Gosp"] == 0
    assert second["Punkty_Sezon_Gosp"] == 3
    assert second["H2H_Gosp"] == 3


def test_season_points_reset_between_seasons():
    matches = make_matches([("24/25", "A", "B", 3, 0), ("25/26", "A", "B", 1, 0)])
    features, _ = compute_state_features(matches)
    assert features.iloc[1]["Punkty_Sezon_Gosp"] == 0
    # H2H przechodzi między sezonami.
    assert features.iloc[1]["H2H_Gosp"] == 3


def test_feature_matrix_columns(league_matches):
    X, state = build_feature_matrix(league_matches, TeamEncoding.fit(league_matches))
    assert list(X.columns) == FEATURE_COLUMNS
    assert len(X) == len(league_matches)
    assert set(state.teams) == {"A", "B", "C", "D"}
