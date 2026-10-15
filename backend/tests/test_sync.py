from datetime import UTC, datetime

import pytest
from sqlalchemy import func, select

from app.models import Match, MatchStatus, ModelVersion, Prediction, Team
from app.schemas.fixtures import FixtureFileIn
from app.services.fixtures import import_fixtures
from app.services.predictions import load_training_matches
from app.services.sync import run_sync, sync_results
from ml.data_loader import DataValidationError
from tests.conftest import make_matches

FIXTURES = FixtureFileIn(
    season="26/27",
    round=1,
    matches=[
        {"home": "A", "away": "B", "kickoff": "2026-10-17T15:00:00+02:00"},
        {"home": "C", "away": "D"},
    ],
)


def _count(db, model) -> int:
    return db.scalar(select(func.count()).select_from(model))


def test_sync_results_creates_teams_and_matches(db, sheet_matches):
    report = sync_results(db, sheet_matches)
    assert sorted(report.teams_created) == ["A", "B", "C", "D"]
    assert report.matches_created == len(sheet_matches)
    assert _count(db, Match) == len(sheet_matches)


def test_sync_results_is_idempotent(db, sheet_matches):
    sync_results(db, sheet_matches)
    report = sync_results(db, sheet_matches)
    assert not report.changed
    assert report.teams_created == []


def test_sync_results_corrects_score(db, sheet_matches):
    sync_results(db, sheet_matches)
    changed = sheet_matches.copy()
    changed.loc[0, "Gole_G"] = changed.loc[0, "Gole_G"] + 5
    report = sync_results(db, changed)
    assert report.scores_corrected == 1


def test_sync_results_rejects_duplicate_pairs(db, league_matches):
    with pytest.raises(DataValidationError, match="więcej niż raz"):
        sync_results(db, league_matches)


def test_team_names_match_case_insensitively(db, sheet_matches):
    sync_results(db, sheet_matches)
    data = FixtureFileIn(season="26/27", matches=[{"home": "a", "away": "b"}])
    report = import_fixtures(db, data)
    assert report.teams_created == []
    assert _count(db, Team) == 4


def test_training_matches_round_trip(db, sheet_matches):
    sync_results(db, sheet_matches)
    loaded = load_training_matches(db)
    assert loaded.equals(sheet_matches)


def test_run_sync_trains_and_predicts(db, sheet_matches, settings):
    import_fixtures(db, FIXTURES)
    report = run_sync(db, sheet_matches, settings)
    assert report.retrained
    assert report.predictions_created == 2
    version = db.scalar(select(ModelVersion).where(ModelVersion.is_active.is_(True)))
    assert version is not None and version.version == report.model_version
    prediction = db.scalar(select(Prediction).where(Prediction.is_current.is_(True)))
    assert prediction.home_xg is not None
    assert [gl.line for gl in prediction.goal_lines] == [3.5, 4.5, 5.5]


def test_run_sync_without_changes_does_not_retrain(db, sheet_matches, settings):
    run_sync(db, sheet_matches, settings)
    report = run_sync(db, sheet_matches, settings)
    assert not report.retrained
    assert _count(db, ModelVersion) == 1


def test_forced_sync_replaces_current_predictions(db, sheet_matches, settings):
    import_fixtures(db, FIXTURES)
    run_sync(db, sheet_matches, settings)
    run_sync(db, sheet_matches, settings, force=True)
    assert _count(db, ModelVersion) == 2
    assert _count(db, Prediction) == 4
    current = db.scalar(
        select(func.count()).select_from(Prediction).where(Prediction.is_current.is_(True))
    )
    assert current == 2
    active = db.scalars(select(ModelVersion).where(ModelVersion.is_active.is_(True))).all()
    assert len(active) == 1


def test_finished_fixture_becomes_finished(db, sheet_matches, settings):
    import_fixtures(db, FIXTURES)
    run_sync(db, sheet_matches, settings)
    played = make_matches(
        [*sheet_matches.drop(columns="Wynik_1X2").itertuples(index=False, name=None),
         ("26/27", "A", "B", 2, 2)]
    )
    report = run_sync(db, played, settings)
    assert report.results.matches_finished == 1
    match = db.scalar(select(Match).where(Match.season == "26/27", Match.round == 1,
                                          Match.home_goals.is_not(None)))
    assert match.status == MatchStatus.FINISHED
    assert match.kickoff_at == datetime(2026, 10, 17, 13, 0, tzinfo=UTC)


def test_import_fixtures_skips_finished(db, sheet_matches):
    sync_results(db, sheet_matches)
    data = FixtureFileIn(season="25/26", matches=[{"home": "A", "away": "B"}])
    report = import_fixtures(db, data)
    assert report.skipped_finished == 1
    assert report.created == 0
