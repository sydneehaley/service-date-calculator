import json
from datetime import date
from sqlmodel import Session, select
from app.models import Employee, ServicePeriod, CalculationPolicy, ServiceDateReport
from app.calculator import CalculationResult


def create_employee(session: Session, employee: Employee) -> Employee:
    session.add(employee)
    session.commit()
    session.refresh(employee)
    return employee


def get_employee(session: Session, employee_id: int) -> Employee | None:
    return session.get(Employee, employee_id)


def get_employee_by_external_id(session: Session, employee_id: str) -> Employee | None:
    return session.exec(select(Employee).where(Employee.employee_id == employee_id)).first()


def list_employees(session: Session) -> list[Employee]:
    return list(session.exec(select(Employee)).all())


def create_service_period(session: Session, period: ServicePeriod) -> ServicePeriod:
    session.add(period)
    session.commit()
    session.refresh(period)
    return period


def list_service_periods(session: Session, employee_id: int) -> list[ServicePeriod]:
    return list(
        session.exec(select(ServicePeriod).where(ServicePeriod.employee_id == employee_id)).all()
    )


def create_policy(session: Session, policy: CalculationPolicy) -> CalculationPolicy:
    session.add(policy)
    session.commit()
    session.refresh(policy)
    return policy


def get_policy(session: Session, policy_id: int) -> CalculationPolicy | None:
    return session.get(CalculationPolicy, policy_id)


def get_policy_by_name(session: Session, name: str) -> CalculationPolicy | None:
    return session.exec(select(CalculationPolicy).where(CalculationPolicy.name == name)).first()


def list_policies(session: Session) -> list[CalculationPolicy]:
    return list(session.exec(select(CalculationPolicy)).all())


def save_report(
    session: Session,
    employee_id: int,
    policy_id: int,
    result: CalculationResult,
) -> ServiceDateReport:
    breakdown_json = json.dumps([
        {
            "start_date": p.start_date.isoformat(),
            "end_date": p.end_date.isoformat(),
            "period_type": p.period_type,
            "raw_days": p.raw_days,
            "creditable_days": p.creditable_days,
            "included": p.included,
            "reason": p.reason,
        }
        for p in result.breakdown
    ])

    report = ServiceDateReport(
        employee_id=employee_id,
        policy_id=policy_id,
        computed_service_date=result.computed_service_date,
        total_creditable_days=result.total_creditable_days,
        years=result.years,
        months=result.months,
        days=result.days,
        breakdown=breakdown_json,
    )
    session.add(report)
    session.commit()
    session.refresh(report)
    return report


def get_report(session: Session, report_id: int) -> ServiceDateReport | None:
    return session.get(ServiceDateReport, report_id)


def list_reports(session: Session, employee_id: int) -> list[ServiceDateReport]:
    return list(
        session.exec(
            select(ServiceDateReport).where(ServiceDateReport.employee_id == employee_id)
        ).all()
    )
