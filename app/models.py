from datetime import date, datetime
from typing import Optional
from sqlmodel import Field, Relationship, SQLModel


class Employee(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    employee_id: str = Field(index=True, unique=True)
    first_name: str
    last_name: str
    hire_date: date
    created_at: datetime = Field(default_factory=datetime.utcnow)

    service_periods: list["ServicePeriod"] = Relationship(back_populates="employee")
    reports: list["ServiceDateReport"] = Relationship(back_populates="employee")


class ServicePeriod(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    employee_id: int = Field(foreign_key="employee.id")
    start_date: date
    end_date: Optional[date] = None  # None = currently active
    period_type: str  # full_time, part_time, leave, military, break
    hours_per_week: Optional[float] = None  # for part-time proration
    notes: Optional[str] = None

    employee: Optional[Employee] = Relationship(back_populates="service_periods")


class CalculationPolicy(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str = Field(index=True, unique=True)
    description: Optional[str] = None
    # JSON-encoded rules dict
    rules: str

    reports: list["ServiceDateReport"] = Relationship(back_populates="policy")


class ServiceDateReport(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    employee_id: int = Field(foreign_key="employee.id")
    policy_id: int = Field(foreign_key="calculationpolicy.id")
    computed_service_date: date
    total_creditable_days: int
    years: int
    months: int
    days: int
    # JSON-encoded per-period breakdown
    breakdown: str
    created_at: datetime = Field(default_factory=datetime.utcnow)

    employee: Optional[Employee] = Relationship(back_populates="reports")
    policy: Optional[CalculationPolicy] = Relationship(back_populates="reports")
