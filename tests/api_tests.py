import os
import uuid
from decimal import Decimal

# Point the app at a test database BEFORE importing it.
# load_dotenv() does not override variables that are already set.
if os.getenv("TEST_DATABASE_URL"):
    os.environ["DATABASE_URL"] = os.environ["TEST_DATABASE_URL"]

import psycopg
import pytest
from fastapi.testclient import TestClient
from psycopg.rows import dict_row

from app.db import database_url
from app.main import app

client = TestClient(app)


# ---------- fixtures and helpers ----------

@pytest.fixture
def db():
    """Direct autocommit connection used to set up and clean up test data."""
    with psycopg.connect(database_url(), row_factory=dict_row, autocommit=True) as conn:
        yield conn


@pytest.fixture
def data(db):
    """Two customers, each with one recipient. Removed after the test."""
    tag = uuid.uuid4().hex[:8]

    def customer(name):
        return db.execute(
            "INSERT INTO customers (full_name, email) VALUES (%s, %s) RETURNING id",
            (name, f"{name.lower().replace(' ', '.')}.{tag}@test.example"),
        ).fetchone()["id"]

    def recipient(customer_id, name):
        return db.execute(
            "INSERT INTO recipients (customer_id, full_name) VALUES (%s, %s) RETURNING id",
            (customer_id, name),
        ).fetchone()["id"]

    c1 = customer("Test Customer One")
    c2 = customer("Test Customer Two")
    r1 = recipient(c1, "Recipient One")
    r2 = recipient(c2, "Recipient Two")

    yield {"c1": c1, "c2": c2, "r1": r1, "r2": r2}

    ids = [c1, c2]
    db.execute("DELETE FROM transfers WHERE customer_id = ANY(%s)", (ids,))
    db.execute("DELETE FROM recipients WHERE customer_id = ANY(%s)", (ids,))
    db.execute("DELETE FROM customers WHERE id = ANY(%s)", (ids,))


def insert_transfer(db, customer_id, recipient_id, status="PENDING", amount="100.00"):
    amount = Decimal(amount)
    fee = max((amount * Decimal("0.03")).quantize(Decimal("0.01")), Decimal("2.00"))
    return db.execute(
        """
        INSERT INTO transfers (customer_id, recipient_id, amount, fee, total, status)
        VALUES (%s, %s, %s, %s, %s, %s) RETURNING id
        """,
        (customer_id, recipient_id, amount, fee, amount + fee, status),
    ).fetchone()["id"]


def post_transfer(customer_id, recipient_id, amount):
    return client.post(
        "/transfers",
        json={"customerId": customer_id, "recipientId": recipient_id, "amount": amount},
    )


# ---------- POST /transfers ----------

def test_create_transfer_success(data):
    r = post_transfer(data["c1"], data["r1"], 100)

    assert r.status_code == 201
    body = r.json()
    assert body["customerId"] == data["c1"]
    assert body["recipientId"] == data["r1"]
    assert body["amount"] == pytest.approx(100.0)
    assert body["fee"] == pytest.approx(3.0)
    assert body["total"] == pytest.approx(103.0)
    assert body["status"] == "PENDING"
    assert "createdAt" in body


def test_create_transfer_applies_minimum_fee(data):
    r = post_transfer(data["c1"], data["r1"], 10)

    assert r.status_code == 201
    assert r.json()["fee"] == pytest.approx(2.0)
    assert r.json()["total"] == pytest.approx(12.0)


@pytest.mark.parametrize("amount", [10, 1000, 10.5])
def test_create_transfer_accepts_boundary_amounts(data, amount):
    assert post_transfer(data["c1"], data["r1"], amount).status_code == 201


@pytest.mark.parametrize(
    "amount, expected_in_message",
    [
        (9.99, "between"),        # below minimum
        (5, "between"),
        (1000.01, "between"),     # above maximum
        (0, "between"),
        (-50, "between"),
        (10.555, "decimal"),      # too many decimal places
    ],
)
def test_create_transfer_rejects_invalid_amount(data, amount, expected_in_message):
    r = post_transfer(data["c1"], data["r1"], amount)

    assert r.status_code == 400
    assert "amount" in r.json()["error"]
    assert expected_in_message in r.json()["error"]


def test_create_transfer_rejects_missing_field(data):
    r = client.post("/transfers", json={"customerId": data["c1"], "amount": 100})

    assert r.status_code == 400
    assert "recipientId" in r.json()["error"]


def test_create_transfer_rejects_non_numeric_amount(data):
    r = post_transfer(data["c1"], data["r1"], "abc")

    assert r.status_code == 400
    assert "amount" in r.json()["error"]


def test_create_transfer_unknown_customer(data):
    r = post_transfer(999999999, data["r1"], 100)

    assert r.status_code == 400
    assert "does not exist" in r.json()["error"]


def test_create_transfer_recipient_belongs_to_other_customer(data):
    # r2 belongs to customer 2, not customer 1
    r = post_transfer(data["c1"], data["r2"], 100)

    assert r.status_code == 400
    assert "does not belong" in r.json()["error"]


def test_invalid_transfer_is_not_saved(data, db):
    post_transfer(data["c1"], data["r1"], 5)

    count = db.execute(
        "SELECT count(*) AS n FROM transfers WHERE customer_id = %s", (data["c1"],)
    ).fetchone()["n"]
    assert count == 0


# ---------- GET /transfers/{id} ----------

def test_get_transfer_returns_it(data, db):
    tid = insert_transfer(db, data["c1"], data["r1"], amount="250.00")

    r = client.get(f"/transfers/{tid}")

    assert r.status_code == 200
    assert r.json()["id"] == tid
    assert r.json()["amount"] == pytest.approx(250.0)
    assert r.json()["status"] == "PENDING"


def test_get_transfer_not_found():
    r = client.get("/transfers/999999999")

    assert r.status_code == 404
    assert "not found" in r.json()["error"]


# ---------- PATCH /transfers/{id}/cancel ----------

def test_cancel_pending_transfer(data, db):
    tid = insert_transfer(db, data["c1"], data["r1"], status="PENDING")

    r = client.patch(f"/transfers/{tid}/cancel")

    assert r.status_code == 200
    assert r.json()["status"] == "CANCELLED"
    stored = db.execute("SELECT status FROM transfers WHERE id = %s", (tid,)).fetchone()
    assert stored["status"] == "CANCELLED"


@pytest.mark.parametrize("status", ["PAID", "FAILED", "CANCELLED"])
def test_cancel_non_pending_transfer_returns_409(data, db, status):
    tid = insert_transfer(db, data["c1"], data["r1"], status=status)

    r = client.patch(f"/transfers/{tid}/cancel")

    assert r.status_code == 409
    assert status in r.json()["error"]


def test_cancel_twice_returns_409_second_time(data, db):
    tid = insert_transfer(db, data["c1"], data["r1"], status="PENDING")

    assert client.patch(f"/transfers/{tid}/cancel").status_code == 200
    assert client.patch(f"/transfers/{tid}/cancel").status_code == 409


def test_cancel_unknown_transfer_returns_404():
    assert client.patch("/transfers/999999999/cancel").status_code == 404


# ---------- GET /customers/{id}/transfers ----------

def test_list_customer_transfers_newest_first(data, db):
    first = insert_transfer(db, data["c1"], data["r1"])
    second = insert_transfer(db, data["c1"], data["r1"])
    third = insert_transfer(db, data["c1"], data["r1"])
    insert_transfer(db, data["c2"], data["r2"])  # another customer's, must not appear

    r = client.get(f"/customers/{data['c1']}/transfers")

    assert r.status_code == 200
    assert [t["id"] for t in r.json()] == [third, second, first]


@pytest.mark.parametrize("status", ["PENDING", "PAID", "FAILED", "CANCELLED"])
def test_list_customer_transfers_status_filter(data, db, status):
    matching = insert_transfer(db, data["c1"], data["r1"], status=status)

    for other_status in ("PENDING", "PAID", "FAILED", "CANCELLED"):
        if other_status != status:
            insert_transfer(db, data["c1"], data["r1"], status=other_status)

    r = client.get(
        f"/customers/{data['c1']}/transfers",
        params={"status": status},
    )

    assert r.status_code == 200
    assert [t["id"] for t in r.json()] == [matching]


def test_list_customer_transfers_empty_for_customer_without_transfers(data):
    r = client.get(f"/customers/{data['c1']}/transfers")

    assert r.status_code == 200
    assert r.json() == []


def test_list_customer_transfers_invalid_status_returns_400(data):
    r = client.get(f"/customers/{data['c1']}/transfers", params={"status": "BOGUS"})

    assert r.status_code == 400
    assert "status" in r.json()["error"]


def test_list_customer_transfers_unknown_customer_returns_404():
    assert client.get("/customers/999999999/transfers").status_code == 404