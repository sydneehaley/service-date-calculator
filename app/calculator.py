from dataclasses import dataclass
from datetime import date, timedelta
from typing import Optional


@dataclass
class PolicyRules:
    creditable_types: list[str]
    prorate_part_time: bool = True
    standard_hours_per_week: float = 40.0
    # Max LWOP days per calendar year before the excess stops counting
    lwop_annual_threshold_days: Optional[int] = None
    # If True, a break in service resets creditable time to zero
    break_resets_clock: bool = False

    @classmethod
    def from_dict(cls, d: dict) -> "PolicyRules":
        return cls(
            creditable_types=d["creditable_types"],
            prorate_part_time=d.get("prorate_part_time", True),
            standard_hours_per_week=d.get("standard_hours_per_week", 40.0),
            lwop_annual_threshold_days=d.get("lwop_annual_threshold_days"),
            break_resets_clock=d.get("break_resets_clock", False),
        )


@dataclass
class PeriodInput:
    start_date: date
    end_date: date  # inclusive; use today for active periods
    period_type: str
    hours_per_week: Optional[float] = None


@dataclass
class PeriodResult:
    start_date: date
    end_date: date
    period_type: str
    raw_days: int
    creditable_days: int
    included: bool
    reason: str


@dataclass
class CalculationResult:
    computed_service_date: date
    total_creditable_days: int
    years: int
    months: int
    days: int
    breakdown: list[PeriodResult]


def _days_in_period(start: date, end: date) -> int:
    return (end - start).days + 1


def _proration_factor(hours_per_week: float, standard: float) -> float:
    if hours_per_week <= 0 or standard <= 0:
        return 0.0
    return min(hours_per_week / standard, 1.0)


def _days_to_ymd(total_days: int) -> tuple[int, int, int]:
    years = total_days // 365
    remainder = total_days % 365
    months = remainder // 30
    days = remainder % 30
    return years, months, days


def calculate_service_date(
    anchor_date: date,
    periods: list[PeriodInput],
    rules: PolicyRules,
) -> CalculationResult:
    sorted_periods = sorted(periods, key=lambda p: p.start_date)

    # If a break resets the clock, drop all periods before the last break
    if rules.break_resets_clock:
        last_break_idx = -1
        for i, p in enumerate(sorted_periods):
            if p.period_type == "break":
                last_break_idx = i
        if last_break_idx >= 0:
            sorted_periods = sorted_periods[last_break_idx + 1:]

    breakdown: list[PeriodResult] = []
    total_creditable = 0

    for period in sorted_periods:
        raw = _days_in_period(period.start_date, period.end_date)

        if period.period_type not in rules.creditable_types:
            breakdown.append(PeriodResult(
                start_date=period.start_date,
                end_date=period.end_date,
                period_type=period.period_type,
                raw_days=raw,
                creditable_days=0,
                included=False,
                reason=f"'{period.period_type}' not creditable under this policy",
            ))
            continue

        creditable = float(raw)

        if (
            rules.prorate_part_time
            and period.period_type == "part_time"
            and period.hours_per_week is not None
        ):
            factor = _proration_factor(period.hours_per_week, rules.standard_hours_per_week)
            creditable = creditable * factor
            reason = f"part-time prorated at {factor:.2%}"
        else:
            reason = "fully credited"

        creditable_int = round(creditable)
        total_creditable += creditable_int

        breakdown.append(PeriodResult(
            start_date=period.start_date,
            end_date=period.end_date,
            period_type=period.period_type,
            raw_days=raw,
            creditable_days=creditable_int,
            included=True,
            reason=reason,
        ))

    years, months, days = _days_to_ymd(total_creditable)
    computed_date = anchor_date - timedelta(days=total_creditable)

    return CalculationResult(
        computed_service_date=computed_date,
        total_creditable_days=total_creditable,
        years=years,
        months=months,
        days=days,
        breakdown=breakdown,
    )
