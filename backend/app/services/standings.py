from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models import Match, MatchStatus, Team
from ml.outcomes import Outcome


@dataclass
class StandingRow:
    team: Team
    played: int = 0
    wins: int = 0
    draws: int = 0
    losses: int = 0
    goals_for: int = 0
    goals_against: int = 0
    points: int = 0

    @property
    def goal_difference(self) -> int:
        return self.goals_for - self.goals_against

    def record(self, scored: int, conceded: int, points: int) -> None:
        self.played += 1
        self.goals_for += scored
        self.goals_against += conceded
        self.points += points
        if scored > conceded:
            self.wins += 1
        elif scored == conceded:
            self.draws += 1
        else:
            self.losses += 1


def list_seasons(db: Session) -> list[str]:
    """Od najnowszego; sezony w formacie „RR/RR” sortują się poprawnie jako tekst."""
    return list(db.scalars(select(Match.season).distinct().order_by(Match.season.desc())))


def compute_standings(db: Session, season: str) -> list[StandingRow]:
    """Tabela sezonu: punkty, potem różnica bramek, potem bramki strzelone, potem nazwa."""
    matches = db.scalars(
        select(Match)
        .where(Match.season == season, Match.status == MatchStatus.FINISHED)
        .options(joinedload(Match.home_team), joinedload(Match.away_team))
    )
    rows: dict[int, StandingRow] = {}
    for m in matches:
        home = rows.setdefault(m.home_team_id, StandingRow(m.home_team))
        away = rows.setdefault(m.away_team_id, StandingRow(m.away_team))
        home_points, away_points = Outcome.from_score(m.home_goals, m.away_goals).points
        home.record(m.home_goals, m.away_goals, home_points)
        away.record(m.away_goals, m.home_goals, away_points)

    return sorted(
        rows.values(),
        key=lambda r: (-r.points, -r.goal_difference, -r.goals_for, r.team.name.casefold()),
    )
