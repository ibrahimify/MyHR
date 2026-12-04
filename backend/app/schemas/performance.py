"""Validated performance review input and explicit output boundary."""
from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, computed_field, model_validator
from src.database.connection import performance_score_band


class PerformanceInput(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False, str_strip_whitespace=True)
    score: float = Field(ge=0)
    max_score: float = Field(default=100, gt=0, le=1000000)
    evaluation_date: date
    review_type: Literal["annual", "mid_year", "probation", "promotion", "corrective"] = "annual"
    review_period: str = Field(min_length=1, max_length=100)
    goal_score: float | None = Field(default=None, ge=0)
    competency_score: float | None = Field(default=None, ge=0)
    conduct_score: float | None = Field(default=None, ge=0)
    teamwork_score: float | None = Field(default=None, ge=0)
    notes: str = Field(default="", max_length=10000)

    @model_validator(mode="after")
    def valid_scores(self):
        dimensions = [self.goal_score, self.competency_score, self.conduct_score, self.teamwork_score]
        if any(value is not None for value in dimensions) and not all(value is not None for value in dimensions):
            raise ValueError("Provide all four rubric scores or leave all four blank.")
        if any(value is not None and value > self.max_score for value in [self.score, *dimensions]):
            raise ValueError("Scores cannot exceed the maximum score.")
        return self


class PerformanceOutput(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    employee_id: int
    score: float
    max_score: float
    review_type: str
    review_period: str | None
    goal_score: float | None
    competency_score: float | None
    conduct_score: float | None
    teamwork_score: float | None
    evaluation_date: datetime
    notes: str | None = None
    percentage: float

    @computed_field
    @property
    def band(self) -> str:
        return performance_score_band(self.score, self.max_score)


class PerformancePage(BaseModel):
    total: int
    items: list[PerformanceOutput]


class PerformanceTrendPoint(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    evaluation_date: datetime
    review_type: str
    review_period: str
    percentage: float
