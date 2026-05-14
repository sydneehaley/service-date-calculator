from datetime import date, datetime
from typing import Optional
from pydantic import BaseModel, field_validator


# --- Employee ---

class EmployeeCreate(BaseModel):
    employee_id: str
    first_name: str
    last_name: str
    hire_date: date


class EmployeeRead(BaseModel):
    id: int
    employee_id: str
    first_name: str
    last_name: str
    hire_date: date
    created_at: datetime

    model_config = {"from_attributes": True}


# --- Service Period ---

VALID_PERIOD_TYPES = {"full_time", "part_time", "leave", "military", "break"}


class ServicePeriodCreate(BaseModel):
    start_date: date
    end_date: Optional[date] = None
    period_type: str
    hours_per_week: Optional[float] = None
    notes: Optional[str] = None

    @field_validator("period_type")
    @classmethod
    def validate_period_type(cls, v: str) -> str:
        if v not in VALID_PERIOD_TYPES:
            raise ValueError(f"period_type must be one of {VALID_PERIOD_TYPES}")
        return v

    @field_validator("end_date")
    @classmethod
    def end_after_start(cls, v: Optional[date], info) -> Optional[date]:
        start = info.data.get("start_date")
        if v and start and v < start:
            raise ValueError("end_date must be on or after start_date")
        return v


class ServicePeriodRead(BaseModel):
    id: int
    employee_id: int
    start_date: date
    end_date: Optional[date]
    period_type: str
    hours_per_week: Optional[float]
    notes: Optional[str]

    model_config = {"from_attributes": True}


# --- Policy ---

class PolicyCreate(BaseModel):
    name: str
    description: Optional[str] = None
    rules: dict


class PolicyRead(BaseModel):
    id: int
    name: str
    description: Optional[str]
    rules: dict

    model_config = {"from_attributes": True}

    @field_validator("rules", mode="before")
    @classmethod
    def parse_rules(cls, v):
        import json
        if isinstance(v, str):
            return json.loads(v)
        return v


# --- Calculation ---

class CalculateRequest(BaseModel):
    policy_id: int
    anchor_date: Optional[date] = None  # defaults to today


# --- Report ---

class PeriodBreakdown(BaseModel):
    start_date: date
    end_date: date
    period_type: str
    raw_days: int
    creditable_days: int
    included: bool
    reason: str


class ReportRead(BaseModel):
    id: int
    employee_id: int
    policy_id: int
    computed_service_date: date
    total_creditable_days: int
    years: int
    months: int
    days: int
    breakdown: list[PeriodBreakdown]
    created_at: datetime

    model_config = {"from_attributes": True}

    @field_validator("breakdown", mode="before")
    @classmethod
    def parse_breakdown(cls, v):
        import json
        if isinstance(v, str):
            return json.loads(v)
        return v
