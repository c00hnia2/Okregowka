from pydantic import BaseModel, ConfigDict


class SyncReportOut(BaseModel):
    model_config = ConfigDict(protected_namespaces=())

    teams_created: list[str]
    matches_created: int
    matches_finished: int
    scores_corrected: int
    retrained: bool
    model_version: str | None
    predictions_created: int


class FixtureImportOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    created: int
    updated: int
    skipped_finished: int
    teams_created: list[str]
    predictions_created: int
