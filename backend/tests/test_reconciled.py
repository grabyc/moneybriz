"""Spec 002e: every example, and the edge cases the backend decides."""

import sqlite3
from contextlib import closing
from datetime import date, datetime
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import event
from sqlalchemy.engine import Engine

from moneybriz.app import create_app
from moneybriz.backup import back_up, copies, restore
from moneybriz.storage import AccountStore

BANK = {
    "nickname": "Main bank",
    "type": "savings",
    "currency": "ARS",
    "opening_balance": "100.000,00",
    "opening_date": "31/12/2026",
}
GROCERIES = {
    "direction": "money_out",
    "date": "05/01/2027",
    "amount": "20.000,50",
    "payee": "Corner shop",
    "category": "Groceries",
    "note": "",
}
RENT = {
    **GROCERIES,
    "date": "20/01/2027",
    "amount": "30.000,00",
    "payee": "Landlord",
    "category": "Housing",
}

UNTICK_FIRST = "Untick Reconciled to change this."

# Exactly the tables that spec 002d's version of the app created, with two movements.
OLD_DATA = """
CREATE TABLE account (
    id INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
    nickname VARCHAR NOT NULL,
    nickname_key VARCHAR NOT NULL,
    type VARCHAR NOT NULL,
    currency VARCHAR NOT NULL,
    opening_balance_cents BIGINT NOT NULL,
    opening_date DATE NOT NULL,
    UNIQUE (nickname_key)
);
CREATE TABLE movement (
    id INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
    account_id INTEGER NOT NULL,
    direction VARCHAR NOT NULL,
    date DATE NOT NULL,
    amount_cents BIGINT NOT NULL,
    payee VARCHAR NOT NULL,
    category VARCHAR NOT NULL,
    note VARCHAR NOT NULL,
    FOREIGN KEY(account_id) REFERENCES account (id)
);
CREATE INDEX ix_movement_account_id ON movement (account_id);
INSERT INTO account VALUES
    (1, 'Main bank', 'main bank', 'savings', 'ARS', 10000000, '2026-12-31');
INSERT INTO movement VALUES
    (1, 1, 'money_out', '2027-01-05', 2000050, 'Corner shop', 'Groceries', ''),
    (2, 1, 'money_in', '2027-01-10', 5000000, 'Employer', 'Salary', '');
"""


class App:
    """The running app with one account."""

    def __init__(self, db_path: Path):
        app = create_app(db_path=db_path, today=lambda: date(2027, 1, 15))
        self.client = TestClient(app, base_url="http://127.0.0.1:8000")
        if not self.client.get("/api/accounts").json()["accounts"]:
            self.client.post("/api/accounts", json=BANK)

    def add(self, form: dict) -> int:
        response = self.client.post("/api/accounts/1/movements", json=form)
        assert response.status_code == 201
        return response.json()["id"]

    def mark(self, movement_id: int, reconciled: bool = True):
        url = f"/api/movements/{movement_id}/reconciled"
        return self.client.put(url, json={"reconciled": reconciled})

    def edit(self, movement_id: int, **changes: str):
        return self.client.put(f"/api/movements/{movement_id}", json={**GROCERIES, **changes})

    def delete(self, movement_id: int):
        return self.client.delete(f"/api/movements/{movement_id}")

    def page(self) -> dict:
        return self.client.get("/api/accounts/1").json()

    def marks(self) -> dict[int, bool]:
        page = self.page()
        return {m["id"]: m["reconciled"] for m in page["upcoming"] + page["movements"]}

    def balance(self) -> str:
        return self.page()["account"]["current_balance"]["amount"]


@pytest.fixture
def app(tmp_path: Path) -> App:
    return App(tmp_path / "test.db")


@pytest.fixture
def groceries(app: App) -> int:
    """Example 2: the groceries, already reconciled."""
    movement = app.add(GROCERIES)
    assert app.mark(movement).status_code == 200
    return movement


def create_old_file(path: Path) -> None:
    with closing(sqlite3.connect(path)) as database:
        database.executescript(OLD_DATA)


def columns(path: Path) -> list[tuple]:
    with closing(sqlite3.connect(path)) as database:
        return database.execute("PRAGMA table_info(movement)").fetchall()


def test_example_1_new_movements_are_not_reconciled(app: App):
    movement = app.add(GROCERIES)

    assert app.marks() == {movement: False}


def test_example_2_ticked_also_after_a_restart(app: App, tmp_path: Path):
    movement = app.add(GROCERIES)
    response = app.mark(movement)

    assert response.status_code == 200
    assert response.json()["reconciled"] is True
    for running in (app, App(tmp_path / "test.db")):
        assert running.marks() == {movement: True}
        assert running.balance() == "79.999,50"


@pytest.mark.parametrize(
    ("changes", "field"),
    [
        pytest.param({"amount": "25.000,50"}, "amount", id="3"),
        pytest.param({"date": "06/01/2027"}, "date", id="4-date"),
        pytest.param(
            {"direction": "money_in", "category": "Refund"}, "direction", id="4-direction"
        ),
    ],
)
def test_examples_3_and_4_locked_fields(app: App, groceries: int, changes: dict, field: str):
    before = app.page()
    response = app.edit(groceries, **changes)

    assert response.status_code == 400
    assert response.json()["errors"] == {field: UNTICK_FIRST}
    assert app.page() == before


def test_example_4_a_message_for_each_field(app: App, groceries: int):
    response = app.edit(groceries, direction="money_in", category="Refund", date="06/01/2027")

    assert response.json()["errors"] == {"direction": UNTICK_FIRST, "date": UNTICK_FIRST}


def test_example_5_the_other_fields_can_change(app: App, groceries: int):
    # The same amount typed in another way is not a change.
    changes = {"payee": "Market", "category": "Health", "note": "Weekly", "amount": "20000,50"}
    assert app.edit(groceries, **changes).status_code == 200

    [movement] = app.page()["movements"]
    assert [movement[field] for field in ("payee", "category", "note")] == [
        "Market",
        "Health",
        "Weekly",
    ]
    assert movement["reconciled"] is True


def test_example_6_not_deleted(app: App, groceries: int):
    response = app.delete(groceries)

    assert response.status_code == 409
    assert response.json() == {"text": "This movement is reconciled. Untick Reconciled first."}
    assert app.marks() == {groceries: True}


def test_examples_7_and_8_unticked(app: App, groceries: int):
    assert app.mark(groceries, False).json()["reconciled"] is False
    assert app.edit(groceries, amount="25.000,50").status_code == 200
    assert app.balance() == "74.999,50"

    assert app.delete(groceries).status_code == 204
    assert app.marks() == {}


def test_example_9_upcoming_movements_are_refused(app: App):
    rent = app.add(RENT)
    response = app.mark(rent)

    assert response.status_code == 409
    assert response.json() == {"text": "An upcoming movement can't be reconciled yet."}
    assert app.marks() == {rent: False}


def test_example_10_a_data_file_from_before_this_change(tmp_path: Path):
    old = tmp_path / "old.db"
    create_old_file(old)
    app = App(old)

    assert app.marks() == {1: False, 2: False}
    assert app.balance() == "129.999,50"
    assert app.mark(1).status_code == 200
    assert App(old).marks() == {1: True, 2: False}  # Updating happens only once.


def test_example_11_a_restored_copy_from_before_this_change(tmp_path: Path):
    data_file = tmp_path / "moneybriz.db"
    create_old_file(data_file)
    back_up(tmp_path, date(2027, 1, 14))
    App(data_file).mark(1)
    [copy] = copies(tmp_path)
    restore(tmp_path, copy, datetime(2027, 1, 15, 10))
    app = App(data_file)

    assert app.marks() == {1: False, 2: False}
    assert app.balance() == "129.999,50"


def test_an_updated_file_has_the_same_columns_as_a_new_one(tmp_path: Path):
    old, new = tmp_path / "old.db", tmp_path / "new.db"
    create_old_file(old)
    AccountStore(old)
    AccountStore(new)

    assert columns(old) == columns(new)


def test_an_interrupted_update_is_tried_again(tmp_path: Path):
    old = tmp_path / "old.db"
    create_old_file(old)
    before = columns(old)

    def crash(_connection, _cursor, statement, *_):
        if "ADD COLUMN" in statement:
            raise RuntimeError("the computer stopped")

    event.listen(Engine, "after_cursor_execute", crash)
    try:
        with pytest.raises(RuntimeError, match="the computer stopped"):
            AccountStore(old)
    finally:
        event.remove(Engine, "after_cursor_execute", crash)
    assert columns(old) == before

    app = App(old)
    assert app.marks() == {1: False, 2: False}
    assert app.balance() == "129.999,50"


def test_ticked_in_one_tab_while_edited_in_another(app: App):
    movement = app.add(GROCERIES)
    form_opened_before = {**GROCERIES, "amount": "25.000,50"}
    app.mark(movement)
    response = app.edit(movement, **form_opened_before)

    assert response.json()["errors"] == {"amount": UNTICK_FIRST}
    assert app.balance() == "79.999,50"


@pytest.mark.parametrize("reconciled", [True, False])
def test_a_deleted_movement_cannot_be_marked(app: App, reconciled: bool):
    movement = app.add(GROCERIES)
    app.delete(movement)
    response = app.mark(movement, reconciled)

    assert response.status_code == 404
    assert response.json() == {"text": "This movement no longer exists."}
