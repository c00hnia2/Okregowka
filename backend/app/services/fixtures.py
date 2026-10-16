"""Import terminarza (meczów zaplanowanych) z pliku JSON lub żądania API."""

from dataclasses import dataclass, field

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Match, MatchStatus
from app.schemas.fixtures import FixtureFileIn
from app.services.ai_player import place_ai_bets
from app.services.predictions import load_active_model, refresh_predictions
from app.services.teams import TeamResolver


@dataclass
class FixtureImportReport:
    created: int = 0
    updated: int = 0
    skipped_finished: int = 0
    teams_created: list[str] = field(default_factory=list)
    predictions_created: int = 0
    ai_bets_placed: int = 0


def import_fixtures(
    db: Session, data: FixtureFileIn, ai_player_enabled: bool = False
) -> FixtureImportReport:
    """Dodaje lub aktualizuje mecze zaplanowane; rozegranych nie rusza.

    Jeśli istnieje aktywny model, nowe mecze od razu dostają predykcje (i zakłady gracza-AI).
    Nie zatwierdza transakcji – robi to wywołujący.
    """
    resolver = TeamResolver(db)
    report = FixtureImportReport()

    for fixture in data.matches:
        home = resolver.get_or_create(fixture.home)
        away = resolver.get_or_create(fixture.away)
        match = db.scalar(
            select(Match).where(
                Match.season == data.season,
                Match.home_team_id == home.id,
                Match.away_team_id == away.id,
            )
        )

        if match is None:
            db.add(
                Match(
                    season=data.season,
                    round=data.round,
                    home_team=home,
                    away_team=away,
                    kickoff_at=fixture.kickoff,
                    status=MatchStatus.SCHEDULED,
                )
            )
            report.created += 1
        elif match.status == MatchStatus.FINISHED:
            report.skipped_finished += 1
        else:
            match.round = data.round if data.round is not None else match.round
            match.kickoff_at = fixture.kickoff or match.kickoff_at
            report.updated += 1

    db.flush()
    report.teams_created = resolver.created

    active = load_active_model(db)
    if active is not None:
        report.predictions_created = refresh_predictions(db, *active, only_missing=True)
        if ai_player_enabled:
            report.ai_bets_placed = place_ai_bets(db)
    return report
