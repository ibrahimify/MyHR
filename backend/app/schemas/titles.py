"""Job title API schemas."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


DegreeRequirement = Literal["any", "BSc", "MSc", "PhD"]
IncrementType = Literal["percentage", "fixed"]


class StrictRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class PromotionTrack(StrictRequest):
    target_title_id: int | None = Field(ge=1, strict=True)
    base_months: int = Field(ge=1, le=240, strict=True)
    target_salary_increase_pct: float = Field(ge=0, le=100)


class PromotionTrackDetail(BaseModel):
    id: int
    target_title_id: int
    base_months: int
    is_active: bool
    target_salary_increase_pct: float


class TitleFields(StrictRequest):
    name: str = Field(min_length=1, max_length=50)
    label: str = Field(min_length=1, max_length=100)
    degree_requirement: DegreeRequirement
    base_salary_min: float = Field(ge=0)
    base_salary_max: float = Field(gt=0)
    currency: str = Field(min_length=3, max_length=10)
    annual_increment_type: IncrementType
    annual_increment_value: float = Field(ge=0)
    promotion_salary_increase_pct: float = Field(ge=0, le=1000)


class TitleCreate(TitleFields):
    promotion_track: PromotionTrack | None = None

    @model_validator(mode="after")
    def require_track_object(self):
        if "promotion_track" in self.model_fields_set and self.promotion_track is None:
            raise ValueError("promotion_track cannot be null; use a null target_title_id.")
        return self


class TitleUpdate(StrictRequest):
    promotion_track: PromotionTrack | None = None
    name: str | None = Field(default=None, min_length=1, max_length=50)
    label: str | None = Field(default=None, min_length=1, max_length=100)
    degree_requirement: DegreeRequirement | None = None
    base_salary_min: float | None = Field(default=None, ge=0)
    base_salary_max: float | None = Field(default=None, gt=0)
    currency: str | None = Field(default=None, min_length=3, max_length=10)
    annual_increment_type: IncrementType | None = None
    annual_increment_value: float | None = Field(default=None, ge=0)
    promotion_salary_increase_pct: float | None = Field(default=None, ge=0, le=1000)

    @model_validator(mode="after")
    def require_change(self):
        if not self.model_fields_set:
            raise ValueError("At least one title field is required.")
        for name in self.model_fields_set:
            if getattr(self, name) is None:
                raise ValueError(f"{name} cannot be null.")
        return self


class TitleDetail(BaseModel):
    promotion_tracks: list[PromotionTrackDetail]
    id: int
    name: str
    label: str
    degree_requirement: DegreeRequirement
    base_salary_min: float
    base_salary_max: float
    currency: str
    annual_increment_type: IncrementType
    annual_increment_value: float
    promotion_salary_increase_pct: float
    employee_count: int
    incoming_rule_count: int
    outgoing_rule_count: int
    promotion_history_count: int
    can_delete: bool
    created_at: datetime | None
    updated_at: datetime | None


class TitleList(BaseModel):
    items: list[TitleDetail]
    total: int
