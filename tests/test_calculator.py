from datetime import date
from app.calculator import PeriodInput, PolicyRules, calculate_service_date

STANDARD_POLICY = PolicyRules(
    creditable_types=["full_time", "part_time", "military"],
    prorate_part_time=True,
    standard_hours_per_week=40.0,
    break_resets_clock=False,
)


def test_single_full_time_period():
    periods = [PeriodInput(date(2020, 1, 1), date(2021, 12, 31), "full_time")]
    result = calculate_service_date(date(2022, 1, 1), periods, STANDARD_POLICY)
    assert result.total_creditable_days == 731
    assert result.years == 2


def test_non_creditable_period_excluded():
    periods = [
        PeriodInput(date(2020, 1, 1), date(2020, 12, 31), "full_time"),
        PeriodInput(date(2021, 1, 1), date(2021, 12, 31), "leave"),
    ]
    result = calculate_service_date(date(2022, 1, 1), periods, STANDARD_POLICY)
    assert result.total_creditable_days == 366
    assert len([b for b in result.breakdown if not b.included]) == 1


def test_part_time_prorated():
    periods = [PeriodInput(date(2020, 1, 1), date(2020, 12, 31), "part_time", hours_per_week=20.0)]
    result = calculate_service_date(date(2021, 1, 1), periods, STANDARD_POLICY)
    raw_days = 366
    expected = round(raw_days * 0.5)
    assert result.total_creditable_days == expected


def test_break_resets_clock():
    policy = PolicyRules(
        creditable_types=["full_time"],
        break_resets_clock=True,
    )
    periods = [
        PeriodInput(date(2015, 1, 1), date(2018, 12, 31), "full_time"),
        PeriodInput(date(2019, 1, 1), date(2019, 6, 30), "break"),
        PeriodInput(date(2019, 7, 1), date(2021, 12, 31), "full_time"),
    ]
    result = calculate_service_date(date(2022, 1, 1), periods, policy)
    # Only periods after the break should count
    post_break_days = (date(2021, 12, 31) - date(2019, 7, 1)).days + 1
    assert result.total_creditable_days == post_break_days


def test_computed_service_date_is_anchor_minus_creditable():
    periods = [PeriodInput(date(2020, 1, 1), date(2020, 12, 31), "full_time")]
    anchor = date(2022, 1, 1)
    result = calculate_service_date(anchor, periods, STANDARD_POLICY)
    from datetime import timedelta
    assert result.computed_service_date == anchor - timedelta(days=result.total_creditable_days)


def test_multiple_creditable_periods_sum():
    periods = [
        PeriodInput(date(2018, 1, 1), date(2018, 12, 31), "full_time"),
        PeriodInput(date(2019, 1, 1), date(2019, 6, 30), "military"),
        PeriodInput(date(2019, 7, 1), date(2021, 12, 31), "full_time"),
    ]
    result = calculate_service_date(date(2022, 1, 1), periods, STANDARD_POLICY)
    assert all(b.included for b in result.breakdown)
    assert result.total_creditable_days > 0
