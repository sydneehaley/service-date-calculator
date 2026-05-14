# Service Date Calculator

A policy-agnostic REST API for computing adjusted service dates based on employee service history. Supports configurable calculation rules, making it suitable for both federal government (OPM/SCD) and private sector (vesting, PTO accrual, seniority) use cases.

## Tech Stack

- **Python 3.11+**
- **FastAPI** — REST API framework
- **SQLModel** — ORM (Pydantic + SQLAlchemy)
- **SQLite** — database
- **Pytest** — testing

## Project Structure

```
service-date-calculator/
├── app/
│   ├── main.py          # FastAPI app and routes
│   ├── calculator.py    # Core calculation engine
│   ├── models.py        # Database models
│   ├── schemas.py       # Request/response schemas
│   ├── crud.py          # Database operations
│   └── database.py      # SQLite connection and session
├── tests/
│   ├── test_calculator.py
│   └── test_api.py
└── pyproject.toml
```

## Getting Started

**Install dependencies:**

```bash
pip install -e ".[dev]"
```

**Run the server:**

```bash
uvicorn app.main:app --reload
```

API will be available at `http://127.0.0.1:8000`
Interactive docs at `http://127.0.0.1:8000/docs`

**Run tests:**

```bash
pytest tests/ -v
```

## API Overview

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/employees` | Create an employee |
| `GET` | `/employees` | List all employees |
| `GET` | `/employees/{id}` | Get an employee |
| `POST` | `/employees/{id}/service-periods` | Add a service period |
| `GET` | `/employees/{id}/service-periods` | List service periods |
| `POST` | `/policies` | Create a calculation policy |
| `GET` | `/policies` | List all policies |
| `POST` | `/employees/{id}/calculate` | Run calculation, save report |
| `GET` | `/employees/{id}/reports` | List reports for an employee |
| `GET` | `/reports/{id}` | Get a specific report |

## How It Works

### 1. Define a Calculation Policy

Policies are the rules engine — they control what counts as creditable service and how edge cases are handled.

```json
POST /policies
{
  "name": "standard",
  "description": "Standard full-time vesting policy",
  "rules": {
    "creditable_types": ["full_time", "military"],
    "prorate_part_time": true,
    "standard_hours_per_week": 40.0,
    "break_resets_clock": false
  }
}
```

**Policy rules:**

| Rule | Type | Description |
|------|------|-------------|
| `creditable_types` | `list[str]` | Period types that count toward service (`full_time`, `part_time`, `leave`, `military`, `break`) |
| `prorate_part_time` | `bool` | If true, part-time periods are weighted by `hours_per_week / standard_hours_per_week` |
| `standard_hours_per_week` | `float` | Baseline hours for part-time proration (default: 40) |
| `break_resets_clock` | `bool` | If true, all service before the last break is discarded |

### 2. Create an Employee and Service History

```json
POST /employees
{
  "employee_id": "EMP001",
  "first_name": "Jane",
  "last_name": "Doe",
  "hire_date": "2018-01-01"
}

POST /employees/1/service-periods
{
  "start_date": "2018-01-01",
  "end_date": "2022-12-31",
  "period_type": "full_time"
}
```

**Valid period types:** `full_time`, `part_time`, `leave`, `military`, `break`

### 3. Run the Calculation

```json
POST /employees/1/calculate
{
  "policy_id": 1,
  "anchor_date": "2023-01-01"
}
```

`anchor_date` is optional — defaults to today. The computed service date is `anchor_date` minus total creditable days.

### 4. View the Report

```json
{
  "id": 1,
  "employee_id": 1,
  "policy_id": 1,
  "computed_service_date": "2018-01-02",
  "total_creditable_days": 1826,
  "years": 5,
  "months": 0,
  "days": 1,
  "breakdown": [
    {
      "start_date": "2018-01-01",
      "end_date": "2022-12-31",
      "period_type": "full_time",
      "raw_days": 1826,
      "creditable_days": 1826,
      "included": true,
      "reason": "fully credited"
    }
  ],
  "created_at": "2026-05-13T00:00:00"
}
```

## Roadmap

- [ ] PDF report generation
- [ ] Policy presets (federal OPM, FERS/CSRS, standard vesting)
- [ ] Multi-employee batch calculation
