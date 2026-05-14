import json
import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, SQLModel, create_engine
from sqlmodel.pool import StaticPool

from app.main import app
from app.database import get_session

TEST_ENGINE = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)


def override_get_session():
    with Session(TEST_ENGINE) as session:
        yield session


@pytest.fixture(autouse=True)
def setup_db():
    SQLModel.metadata.create_all(TEST_ENGINE)
    yield
    SQLModel.metadata.drop_all(TEST_ENGINE)


@pytest.fixture
def client():
    app.dependency_overrides[get_session] = override_get_session
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


POLICY_RULES = {
    "creditable_types": ["full_time", "part_time", "military"],
    "prorate_part_time": True,
    "standard_hours_per_week": 40.0,
    "break_resets_clock": False,
}


def create_standard_policy(client):
    res = client.post("/policies", json={"name": "standard", "rules": POLICY_RULES})
    assert res.status_code == 201
    return res.json()


def create_employee(client):
    res = client.post("/employees", json={
        "employee_id": "EMP001",
        "first_name": "Jane",
        "last_name": "Doe",
        "hire_date": "2018-01-01",
    })
    assert res.status_code == 201
    return res.json()


def test_create_and_get_employee(client):
    emp = create_employee(client)
    assert emp["employee_id"] == "EMP001"

    res = client.get(f"/employees/{emp['id']}")
    assert res.status_code == 200
    assert res.json()["last_name"] == "Doe"


def test_add_service_period(client):
    emp = create_employee(client)
    res = client.post(f"/employees/{emp['id']}/service-periods", json={
        "start_date": "2018-01-01",
        "end_date": "2022-12-31",
        "period_type": "full_time",
    })
    assert res.status_code == 201
    assert res.json()["period_type"] == "full_time"


def test_calculate_and_save_report(client):
    emp = create_employee(client)
    policy = create_standard_policy(client)

    client.post(f"/employees/{emp['id']}/service-periods", json={
        "start_date": "2018-01-01",
        "end_date": "2022-12-31",
        "period_type": "full_time",
    })

    res = client.post(f"/employees/{emp['id']}/calculate", json={
        "policy_id": policy["id"],
        "anchor_date": "2023-01-01",
    })
    assert res.status_code == 201
    data = res.json()
    assert data["total_creditable_days"] > 0
    assert data["computed_service_date"] is not None
    assert len(data["breakdown"]) == 1


def test_list_reports(client):
    emp = create_employee(client)
    policy = create_standard_policy(client)

    client.post(f"/employees/{emp['id']}/service-periods", json={
        "start_date": "2020-01-01",
        "end_date": "2022-12-31",
        "period_type": "full_time",
    })
    client.post(f"/employees/{emp['id']}/calculate", json={
        "policy_id": policy["id"],
        "anchor_date": "2023-01-01",
    })

    res = client.get(f"/employees/{emp['id']}/reports")
    assert res.status_code == 200
    assert len(res.json()) == 1


def test_calculate_no_service_periods_returns_422(client):
    emp = create_employee(client)
    policy = create_standard_policy(client)
    res = client.post(f"/employees/{emp['id']}/calculate", json={"policy_id": policy["id"]})
    assert res.status_code == 422


def test_invalid_period_type_rejected(client):
    emp = create_employee(client)
    res = client.post(f"/employees/{emp['id']}/service-periods", json={
        "start_date": "2020-01-01",
        "end_date": "2022-12-31",
        "period_type": "vacation",
    })
    assert res.status_code == 422
