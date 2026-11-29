"""Organization unit API schemas."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


OrgUnitType = Literal["organization", "division", "department", "unit", "team", "position"]


class StrictRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")


class OrgUnitCreate(StrictRequest):
    name: str = Field(min_length=1, max_length=255)
    unit_type: OrgUnitType
    parent_id: int | None = Field(default=None, gt=0)
    head_employee_id: int | None = Field(default=None, gt=0)


class OrgUnitUpdate(StrictRequest):
    name: str | None = Field(default=None, min_length=1, max_length=255)
    unit_type: OrgUnitType | None = None
    parent_id: int | None = Field(default=None, gt=0)
    head_employee_id: int | None = Field(default=None, gt=0)

    @model_validator(mode="after")
    def require_change(self):
        if not self.model_fields_set:
            raise ValueError("At least one organization unit field is required.")
        if "name" in self.model_fields_set and self.name is None:
            raise ValueError("Organization unit name cannot be null.")
        if "unit_type" in self.model_fields_set and self.unit_type is None:
            raise ValueError("Organization unit type cannot be null.")
        return self


class OrgUnitDetail(BaseModel):
    id: int
    name: str
    unit_type: OrgUnitType
    parent_id: int | None
    parent_name: str | None
    head_employee_id: int | None
    head_name: str | None
    employee_count: int
    child_count: int
    created_at: datetime | None
    updated_at: datetime | None


class OrgUnitOption(BaseModel):
    id: int
    name: str
    unit_type: OrgUnitType


class EmployeeOption(BaseModel):
    id: int
    label: str


class OrgUnitOptions(BaseModel):
    units: list[OrgUnitOption]
    employees: list[EmployeeOption]


class OrgUnitList(BaseModel):
    items: list[OrgUnitDetail]
    total: int
