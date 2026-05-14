import json
from datetime import date
from typing import Annotated

from contextlib import asynccontextmanager
from fastapi import Depends, FastAPI, HTTPException
from sqlmodel import Session

from app.calculator import PeriodInput, PolicyRules, calculate_service_date
from app.crud import (
    create_employee,
    create_policy,
    create_service_period,
    get_employee,
    get_policy,
    get_report,
    list_employees,
    list_policies,
    list_reports,
    list_service_periods,
    save_report,
)
from app.database import create_db_and_tables, get_session
from app.models import CalculationPolicy, Employee, ServicePeriod
from app.schemas import (
    CalculateRequest,
    EmployeeCreate,
    EmployeeRead,
    PolicyCreate,
    PolicyRead,
    ReportRead,
    ServicePeriodCreate,
    ServicePeriodRead,
)

@asynccontextmanager
async def lifespan(app: FastAPI):
    create_db_and_tables()
    yield


app = FastAPI(title="HRIS Service Date Calculator", version="0.1.0", lifespan=lifespan)

SessionDep = Annotated[Session, Depends(get_session)]


# --- Employees ---

@app.post("/employees", response_model=EmployeeRead, status_code=201)
def add_employee(payload: EmployeeCreate, session: SessionDep):
    employee = Employee(**payload.model_dump())
    return create_employee(session, employee)


@app.get("/employees", response_model=list[EmployeeRead])
def get_employees(session: SessionDep):
    return list_employees(session)


@app.get("/employees/{employee_id}", response_model=EmployeeRead)
def get_employee_by_id(employee_id: int, session: SessionDep):
    employee = get_employee(session, employee_id)
    if not employee:
        raise HTTPException(status_code=404, detail="Employee not found")
    return employee


# --- Service Periods ---

@app.post("/employees/{employee_id}/service-periods", response_model=ServicePeriodRead, status_code=201)
def add_service_period(employee_id: int, payload: ServicePeriodCreate, session: SessionDep):
    employee = get_employee(session, employee_id)
    if not employee:
        raise HTTPException(status_code=404, detail="Employee not found")
    period = ServicePeriod(employee_id=employee_id, **payload.model_dump())
    return create_service_period(session, period)


@app.get("/employees/{employee_id}/service-periods", response_model=list[ServicePeriodRead])
def get_service_periods(employee_id: int, session: SessionDep):
    employee = get_employee(session, employee_id)
    if not employee:
        raise HTTPException(status_code=404, detail="Employee not found")
    return list_service_periods(session, employee_id)


# --- Policies ---

@app.post("/policies", response_model=PolicyRead, status_code=201)
def add_policy(payload: PolicyCreate, session: SessionDep):
    policy = CalculationPolicy(
        name=payload.name,
        description=payload.description,
        rules=json.dumps(payload.rules),
    )
    return create_policy(session, policy)


@app.get("/policies", response_model=list[PolicyRead])
def get_policies(session: SessionDep):
    return list_policies(session)


@app.get("/policies/{policy_id}", response_model=PolicyRead)
def get_policy_by_id(policy_id: int, session: SessionDep):
    policy = get_policy(session, policy_id)
    if not policy:
        raise HTTPException(status_code=404, detail="Policy not found")
    return policy


# --- Calculate ---

@app.post("/employees/{employee_id}/calculate", response_model=ReportRead, status_code=201)
def calculate(employee_id: int, payload: CalculateRequest, session: SessionDep):
    employee = get_employee(session, employee_id)
    if not employee:
        raise HTTPException(status_code=404, detail="Employee not found")

    policy = get_policy(session, payload.policy_id)
    if not policy:
        raise HTTPException(status_code=404, detail="Policy not found")

    raw_periods = list_service_periods(session, employee_id)
    if not raw_periods:
        raise HTTPException(status_code=422, detail="Employee has no service periods")

    anchor = payload.anchor_date or date.today()

    period_inputs = [
        PeriodInput(
            start_date=p.start_date,
            end_date=p.end_date or anchor,
            period_type=p.period_type,
            hours_per_week=p.hours_per_week,
        )
        for p in raw_periods
    ]

    rules = PolicyRules.from_dict(json.loads(policy.rules))
    result = calculate_service_date(anchor, period_inputs, rules)
    report = save_report(session, employee_id, policy.id, result)
    return report


# --- Reports ---

@app.get("/employees/{employee_id}/reports", response_model=list[ReportRead])
def get_reports(employee_id: int, session: SessionDep):
    employee = get_employee(session, employee_id)
    if not employee:
        raise HTTPException(status_code=404, detail="Employee not found")
    return list_reports(session, employee_id)


@app.get("/reports/{report_id}", response_model=ReportRead)
def get_report_by_id(report_id: int, session: SessionDep):
    report = get_report(session, report_id)
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    return report
