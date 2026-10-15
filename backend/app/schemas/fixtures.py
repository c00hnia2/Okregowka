from pydantic import AwareDatetime, BaseModel, Field, model_validator


class FixtureIn(BaseModel):
    home: str = Field(min_length=1, max_length=100)
    away: str = Field(min_length=1, max_length=100)
    kickoff: AwareDatetime | None = None

    @model_validator(mode="after")
    def _different_teams(self) -> "FixtureIn":
        if self.home.strip().casefold() == self.away.strip().casefold():
            raise ValueError("Gospodarz i gość muszą być różnymi drużynami")
        return self


class FixtureFileIn(BaseModel):
    season: str = Field(min_length=1, max_length=9, examples=["26/27"])
    round: int | None = Field(default=None, ge=1)
    matches: list[FixtureIn] = Field(min_length=1)
