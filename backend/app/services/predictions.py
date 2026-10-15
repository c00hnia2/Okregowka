from pathlib import Path

import pandas as pd
from sqlalchemy import select, update
from sqlalchemy.orm import Session, joinedload

from app.models import GoalLinePrediction, Match, MatchStatus, ModelVersion, Prediction
from ml.artifact import ModelArtifact
from ml.data_loader import REQUIRED_COLUMNS, prepare_matches
from ml.predict import Fixture, predict_fixtures
from ml.train import train_model


def load_training_matches(db: Session) -> pd.DataFrame:
    """Rozegrane mecze z bazy w kolejności z arkusza, w formacie oczekiwanym przez `ml`."""
    stmt = (
        select(Match)
        .where(Match.status == MatchStatus.FINISHED, Match.sequence.is_not(None))
        .order_by(Match.sequence)
        .options(joinedload(Match.home_team), joinedload(Match.away_team))
    )
    rows = [
        (m.season, m.home_team.name, m.away_team.name, m.home_goals, m.away_goals)
        for m in db.scalars(stmt)
    ]
    return prepare_matches(pd.DataFrame(rows, columns=REQUIRED_COLUMNS))


def get_active_version(db: Session) -> ModelVersion | None:
    return db.scalar(select(ModelVersion).where(ModelVersion.is_active.is_(True)))


def load_active_model(db: Session) -> tuple[ModelVersion, ModelArtifact] | None:
    version = get_active_version(db)
    if version is None:
        return None
    return version, ModelArtifact.load(Path(version.artifact_path))


def train_new_version(
    db: Session, matches: pd.DataFrame, model_name: str, artifacts_dir: Path
) -> tuple[ModelVersion, ModelArtifact]:
    """Trenuje model, zapisuje artefakt na dysku i oznacza nową wersję jako aktywną."""
    artifact = train_model(matches, model_name)
    version = artifact.trained_at.strftime("%Y%m%d%H%M%S%f")
    path = artifact.save(artifacts_dir / f"{model_name}_{version}.joblib")

    db.execute(update(ModelVersion).values(is_active=False))
    model_version = ModelVersion(
        version=version,
        model_name=model_name,
        trained_at=artifact.trained_at,
        n_matches=artifact.n_matches,
        metrics=artifact.metrics,
        artifact_path=str(path),
        is_active=True,
    )
    db.add(model_version)
    db.flush()
    return model_version, artifact


def refresh_predictions(
    db: Session,
    model_version: ModelVersion,
    artifact: ModelArtifact,
    only_missing: bool = False,
) -> int:
    """Zapisuje predykcje dla zaplanowanych meczów i zwraca ich liczbę.

    only_missing=True pomija mecze, które mają już aktualną predykcję
    (np. po imporcie terminarza, gdy model się nie zmienił).
    """
    stmt = (
        select(Match)
        .where(Match.status == MatchStatus.SCHEDULED)
        .options(joinedload(Match.home_team), joinedload(Match.away_team))
        .order_by(Match.id)
    )
    if only_missing:
        has_current = (
            select(Prediction.id)
            .where(Prediction.match_id == Match.id, Prediction.is_current.is_(True))
            .exists()
        )
        stmt = stmt.where(~has_current)

    matches = list(db.scalars(stmt))
    if not matches:
        return 0

    fixtures = [Fixture(m.home_team.name, m.away_team.name) for m in matches]
    predictions, _unknown = predict_fixtures(artifact, fixtures)

    db.execute(
        update(Prediction)
        .where(Prediction.match_id.in_([m.id for m in matches]), Prediction.is_current.is_(True))
        .values(is_current=False)
    )
    for match, p in zip(matches, predictions, strict=True):
        db.add(
            Prediction(
                match_id=match.id,
                model_version_id=model_version.id,
                p_home=p.p_home,
                p_draw=p.p_draw,
                p_away=p.p_away,
                home_xg=p.goals.home_xg if p.goals else None,
                away_xg=p.goals.away_xg if p.goals else None,
                goal_lines=[
                    GoalLinePrediction(line=ou.line, p_over=ou.p_over)
                    for ou in (p.goals.over_under if p.goals else ())
                ],
            )
        )
    db.flush()
    return len(matches)
