import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.service import service

client = TestClient(app)


@pytest.fixture(autouse=True)
def clear_state():
    service.reset()


def test_healthcheck():
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_create_group_and_equal_split():
    group = client.post(
        "/api/groups",
        json={"name": "Поездка", "members": ["Иван", "Анна", "Пётр"]},
    )
    assert group.status_code == 201
    gid = group.json()["id"]

    res = client.post(
        f"/api/groups/{gid}/expenses",
        json={"payer": "Иван", "amount": 3000, "description": "Бензин"},
    )
    assert res.status_code == 201
    data = res.json()

    assert data["total_spent"] == 3000.0
    assert data["balances"] == {"Иван": 2000.0, "Анна": -1000.0, "Пётр": -1000.0}
    assert len(data["transfers"]) == 2
    assert {"from_member": "Анна", "to_member": "Иван", "amount": 1000.0} in data["transfers"]
    assert {"from_member": "Пётр", "to_member": "Иван", "amount": 1000.0} in data["transfers"]


def test_partial_participants_and_settlement():
    gid = client.post(
        "/api/groups",
        json={"name": "Обед", "members": ["Алиса", "Боб", "Чарли"]},
    ).json()["id"]

    res = client.post(
        f"/api/groups/{gid}/expenses",
        json={
            "payer": "Алиса",
            "amount": 1000,
            "description": "Кофе",
            "participants": ["Алиса", "Боб"],
        },
    )
    assert res.status_code == 201
    assert res.json()["balances"] == {"Алиса": 500.0, "Боб": -500.0, "Чарли": 0.0}
    assert res.json()["transfers"] == [
        {"from_member": "Боб", "to_member": "Алиса", "amount": 500.0}
    ]

    settled = client.post(
        f"/api/groups/{gid}/settlements",
        json={"from_member": "Боб", "to_member": "Алиса", "amount": 500},
    )
    assert settled.status_code == 201
    assert settled.json()["balances"] == {"Алиса": 0.0, "Боб": 0.0, "Чарли": 0.0}
    assert settled.json()["transfers"] == []


def test_debt_minimization_chain():
    gid = client.post(
        "/api/groups",
        json={"name": "Пикник", "members": ["A", "B", "C"]},
    ).json()["id"]

    client.post(f"/api/groups/{gid}/expenses", json={"payer": "A", "amount": 300, "description": "Мясо"})
    res = client.post(f"/api/groups/{gid}/expenses", json={"payer": "B", "amount": 300, "description": "Уголь"})
    data = res.json()

    assert data["balances"] == {"A": 100.0, "B": 100.0, "C": -200.0}
    assert data["transfers"] == [
        {"from_member": "C", "to_member": "A", "amount": 100.0},
        {"from_member": "C", "to_member": "B", "amount": 100.0},
    ]


def test_validation_errors():
    r1 = client.post("/api/groups", json={"name": "Один", "members": ["Иван"]})
    assert r1.status_code == 422

    gid = client.post("/api/groups", json={"name": "Тест", "members": ["А", "Б"]}).json()["id"]

    r2 = client.post(
        f"/api/groups/{gid}/expenses",
        json={"payer": "Неизвестный", "amount": 100, "description": "Тест"},
    )
    assert r2.status_code == 400

    r3 = client.get("/api/groups/999")
    assert r3.status_code == 404
