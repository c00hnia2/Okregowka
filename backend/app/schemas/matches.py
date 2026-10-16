from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.models import GoalLinePrediction, Match, MatchStatus, Prediction
from app.services.bets import betting_closed_reason
from ml.odds import fair_odds


class TeamOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str


class OddsOut(BaseModel):
    home: float | None
    draw: float | None
    away: float | None


class GoalLineOut(BaseModel):
    line: float
    p_over: float
    p_under: float
    odds_over: float | None
    odds_under: float | None

    @classmethod
    def from_model(cls, gl: GoalLinePrediction) -> "GoalLineOut":
        p_under = 1 - gl.p_over
        return cls(
            line=gl.line,
            p_over=gl.p_over,
            p_under=p_under,
            odds_over=fair_odds(gl.p_over),
            odds_under=fair_odds(p_under),
        )


class PredictionOut(BaseModel):
    model_config = ConfigDict(protected_namespaces=())

    model_version: str
    created_at: datetime
    p_home: float
    p_draw: float
    p_away: float
    odds: OddsOut
    home_xg: float | None
    away_xg: float | None
    total_xg: float | None
    goal_lines: list[GoalLineOut]

    @classmethod
    def from_model(cls, p: Prediction) -> "PredictionOut":
        has_xg = p.home_xg is not None and p.away_xg is not None
        return cls(
            model_version=p.model_version.version,
            created_at=p.created_at,
            p_home=p.p_home,
            p_draw=p.p_draw,
            p_away=p.p_away,
            odds=OddsOut(
                home=fair_odds(p.p_home), draw=fair_odds(p.p_draw), away=fair_odds(p.p_away)
            ),
            home_xg=p.home_xg,
            away_xg=p.away_xg,
            total_xg=p.home_xg + p.away_xg if has_xg else None,
            goal_lines=[GoalLineOut.from_model(gl) for gl in p.goal_lines],
        )


class MatchOut(BaseModel):
    id: int
    season: str
    round: int | None
    kickoff_at: datetime | None
    status: MatchStatus
    home_team: TeamOut
    away_team: TeamOut
    home_goals: int | None
    away_goals: int | None
    prediction: PredictionOut | None
    betting_open: bool

    @classmethod
    def from_model(cls, m: Match) -> "MatchOut":
        return cls(
            betting_open=betting_closed_reason(m) is None,
            id=m.id,
            season=m.season,
            round=m.round,
            kickoff_at=m.kickoff_at,
            status=m.status,
            home_team=TeamOut.model_validate(m.home_team),
            away_team=TeamOut.model_validate(m.away_team),
            home_goals=m.home_goals,
            away_goals=m.away_goals,
            prediction=(
                PredictionOut.from_model(m.current_prediction) if m.current_prediction else None
            ),
        )
