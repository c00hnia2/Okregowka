from pydantic import BaseModel, ConfigDict

from app.schemas.types import PointsOut


class SettlementOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    legs_settled: int
    bets_settled: int
    bets_won: int
    bets_lost: int
    bets_refunded: int
    paid_out: PointsOut


class SyncReportOut(BaseModel):
    model_config = ConfigDict(protected_namespaces=())

    teams_created: list[str]
    matches_created: int
    matches_finished: int
    scores_corrected: int
    settlement: SettlementOut
    retrained: bool
    model_version: str | None
    predictions_created: int
    ai_bets_placed: int


class FixtureImportOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    created: int
    updated: int
    skipped_finished: int
    teams_created: list[str]
    predictions_created: int
    ai_bets_placed: int
