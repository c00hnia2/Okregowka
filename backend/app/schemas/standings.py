from pydantic import BaseModel

from app.schemas.matches import TeamOut
from app.services.standings import StandingRow


class StandingOut(BaseModel):
    position: int
    team: TeamOut
    played: int
    wins: int
    draws: int
    losses: int
    goals_for: int
    goals_against: int
    goal_difference: int
    points: int

    @classmethod
    def from_row(cls, position: int, row: StandingRow) -> "StandingOut":
        return cls(
            position=position,
            team=TeamOut.model_validate(row.team),
            played=row.played,
            wins=row.wins,
            draws=row.draws,
            losses=row.losses,
            goals_for=row.goals_for,
            goals_against=row.goals_against,
            goal_difference=row.goal_difference,
            points=row.points,
        )
