"""Synchronizacja wyników z arkusza Google do bazy oraz ponowny trening modelu."""

from dataclasses import dataclass, field

import pandas as pd
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.models import Match, MatchStatus
from app.services.ai_player import place_ai_bets
from app.services.predictions import (
    get_active_version,
    load_active_model,
    load_training_matches,
    refresh_predictions,
    train_new_version,
)
from app.services.settlement import SettlementReport, settle_bets
from app.services.teams import TeamResolver
from ml.data_loader import (
    AWAY_GOALS,
    AWAY_TEAM,
    HOME_GOALS,
    HOME_TEAM,
    SEASON,
    DataValidationError,
)


@dataclass
class ResultsSyncReport:
    teams_created: list[str] = field(default_factory=list)
    matches_created: int = 0
    matches_finished: int = 0
    scores_corrected: int = 0

    @property
    def changed(self) -> bool:
        return bool(self.matches_created or self.matches_finished or self.scores_corrected)


@dataclass
class SyncReport:
    results: ResultsSyncReport
    settlement: SettlementReport
    retrained: bool
    model_version: str | None
    predictions_created: int
    ai_bets_placed: int = 0


def sync_results(db: Session, matches: pd.DataFrame) -> ResultsSyncReport:
    """Wpisuje rozegrane mecze z arkusza do bazy (idempotentnie).

    Mecz identyfikuje para (sezon, gospodarz, gość). Zaplanowany mecz z terminarza
    zmienia status na rozegrany, a zmieniony w arkuszu wynik jest nadpisywany.
    """
    duplicated = matches.duplicated([SEASON, HOME_TEAM, AWAY_TEAM], keep=False)
    if duplicated.any():
        raise DataValidationError(
            "Ta sama para gospodarz–gość występuje w sezonie więcej niż raz "
            f"(wiersze arkusza: {(matches.index[duplicated] + 2).tolist()})"
        )

    resolver = TeamResolver(db)
    existing = {(m.season, m.home_team_id, m.away_team_id): m for m in db.scalars(select(Match))}
    report = ResultsSyncReport()

    for sequence, (season, home_name, away_name, home_goals, away_goals) in enumerate(
        zip(
            matches[SEASON], matches[HOME_TEAM], matches[AWAY_TEAM],
            matches[HOME_GOALS], matches[AWAY_GOALS], strict=True,
        )
    ):
        home = resolver.get_or_create(home_name)
        away = resolver.get_or_create(away_name)
        score = (int(home_goals), int(away_goals))
        key = (season, home.id, away.id)
        match = existing.get(key)

        if match is None:
            match = Match(season=season, home_team=home, away_team=away)
            db.add(match)
            existing[key] = match
            report.matches_created += 1
        elif match.status != MatchStatus.FINISHED:
            report.matches_finished += 1
        elif (match.home_goals, match.away_goals) != score:
            report.scores_corrected += 1

        match.status = MatchStatus.FINISHED
        match.home_goals, match.away_goals = score
        match.sequence = sequence

    db.flush()
    report.teams_created = resolver.created
    return report


def run_sync(
    db: Session, matches: pd.DataFrame, settings: Settings, force: bool = False
) -> SyncReport:
    """Synchronizuje wyniki, rozlicza kupony i – jeśli coś się zmieniło – trenuje nowy model.

    Nie zatwierdza transakcji – robi to wywołujący.
    """
    results = sync_results(db, matches)
    settlement = settle_bets(db)

    retrained = force or results.changed or get_active_version(db) is None
    if retrained:
        version, artifact = train_new_version(
            db, load_training_matches(db), settings.model_name, settings.artifacts_dir
        )
        created = refresh_predictions(db, version, artifact)
    else:
        loaded = load_active_model(db)
        assert loaded is not None
        version, artifact = loaded
        created = refresh_predictions(db, version, artifact, only_missing=True)

    ai_bets = place_ai_bets(db) if settings.ai_player_enabled else 0
    return SyncReport(results, settlement, retrained=retrained, model_version=version.version,
                      predictions_created=created, ai_bets_placed=ai_bets)
