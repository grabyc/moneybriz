"""Spec 002a: every example, and the edge cases the backend decides."""

import sqlite3
from contextlib import closing
from datetime import date
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session

from moneybriz import app as app_module
from moneybriz.app import create_app
from moneybriz.storage import Account, AccountStore

BANK = {
    "nickname": "Main bank",
    "type": "savings",
    "currency": "ARS",
    "opening_balance": "100.000,00",
    "opening_date": "31/12/2026",
}
VISA = {**BANK, "nickname": "Visa", "type": "credit_card", "opening_balance": "80.000,00"}

GROCERIES = {
    "direction": "money_out",
    "date": "05/01/2027",
    "amount": "20.000,50",
    "payee": "Corner shop",
    "category": "Groceries",
    "note": "",
}
SALARY = {
    **GROCERIES,
    "direction": "money_in",
    "date": "10/01/2027",
    "amount": "50.000,00",
    "payee": "Employer",
    "category": "Salary",
}
DOLLARS = {
    **GROCERIES,
    "date": "11/01/2027",
    "amount": "30.000,00",
    "payee": "Exchange house",
    "category": "Not spending",
}
CLOTHING = {**GROCERIES, "amount": "10.000,00", "payee": "Shoe shop", "category": "Clothing"}
REFUND = {
    **CLOTHING,
    "direction": "money_in",
    "date": "08/01/2027",
    "amount": "4.000,00",
    "category": "Refund",
}
INSTALLMENT = {**CLOTHING, "date": "20/01/2027"}
RENT = {
    **GROCERIES,
    "date": "12/01/2027",
    "amount": "50.000,00",
    "payee": "Landlord",
    "category": "Housing",
}

ACCOUNT_GONE = {"text": "This account no longer exists."}
MOVEMENT_GONE = {"text": "This movement no longer exists."}
NOT_AFTER_OPENING = "Enter a date after the opening date, 31/12/2026."
NOT_POSITIVE = "Enter an amount more than zero, without a sign."
NUMBER_IN_TEXT = "Leave out account and card numbers."


class App:
    """The running app with the two accounts the examples start with."""

    def __init__(self, db_path: Path):
        self.db_path = db_path
        self.today = date(2027, 1, 15)
        app = create_app(db_path=db_path, today=lambda: self.today)
        self.client = TestClient(app, base_url="http://127.0.0.1:8000")
        if not self.listed():
            for form in (BANK, VISA):
                self.client.post("/api/accounts", json=form)
        self.ids = {account["nickname"]: account["id"] for account in self.listed()}

    def listed(self) -> list[dict]:
        return self.client.get("/api/accounts").json()["accounts"]

    def account(self, nickname: str) -> dict:
        [account] = [a for a in self.listed() if a["nickname"] == nickname]
        return account

    def balance(self, nickname: str) -> tuple[str, bool]:
        """What the list shows: the current balance, and if it is red."""
        balance = self.account(nickname)["current_balance"]
        return balance["amount"], balance["is_debt"]

    def add(self, nickname: str, form: dict, **changes: str):
        url = f"/api/accounts/{self.ids[nickname]}/movements"
        return self.client.post(url, json={**form, **changes})

    def record(self, nickname: str, *forms: dict) -> list[int]:
        """Add movements that must be accepted, and return their ids."""
        responses = [self.add(nickname, form) for form in forms]
        assert [response.status_code for response in responses] == [201] * len(forms)
        return [response.json()["id"] for response in responses]

    def edit(self, movement_id: int, form: dict, **changes: str):
        return self.client.put(f"/api/movements/{movement_id}", json={**form, **changes})

    def delete(self, movement_id: int):
        return self.client.delete(f"/api/movements/{movement_id}")

    def page(self, nickname: str) -> dict:
        response = self.client.get(f"/api/accounts/{self.ids[nickname]}")
        assert response.status_code == 200
        return response.json()

    def edit_account(self, form: dict, **changes: str):
        url = f"/api/accounts/{self.ids[form['nickname']]}"
        return self.client.put(url, json={**form, **changes})

    def delete_account(self, nickname: str):
        return self.client.delete(f"/api/accounts/{self.ids[nickname]}")


@pytest.fixture
def app(tmp_path: Path) -> App:
    return App(tmp_path / "test.db")


def errors(response) -> dict:
    assert response.status_code == 400
    return response.json()["errors"]


# The examples


def test_examples_1_2_and_3_savings(app: App):
    app.record("Main bank", GROCERIES)
    assert app.balance("Main bank") == ("79.999,50", False)
    app.record("Main bank", SALARY)
    assert app.balance("Main bank") == ("129.999,50", False)
    app.record("Main bank", DOLLARS)
    assert app.balance("Main bank") == ("99.999,50", False)


def test_examples_4_to_7_credit_card(app: App):
    app.record("Visa", CLOTHING)
    assert app.balance("Visa") == ("-90.000,00", True)
    app.record("Visa", REFUND)
    assert app.balance("Visa") == ("-86.000,00", True)

    [installment] = app.record("Visa", INSTALLMENT)
    assert app.balance("Visa") == ("-86.000,00", True)
    assert [m["id"] for m in app.page("Visa")["upcoming"]] == [installment]
    assert installment not in [m["id"] for m in app.page("Visa")["movements"]]

    app.today = date(2027, 1, 20)
    assert app.balance("Visa") == ("-96.000,00", True)
    assert app.page("Visa")["upcoming"] == []
    assert app.page("Visa")["movements"][0]["id"] == installment


def test_examples_8_9_and_10_edit_and_delete(app: App):
    groceries, salary, _ = app.record("Main bank", GROCERIES, SALARY, DOLLARS)

    assert app.edit(groceries, GROCERIES, amount="25.000,50").status_code == 200
    assert app.balance("Main bank") == ("94.999,50", False)
    assert app.delete(salary).status_code == 204
    assert app.balance("Main bank") == ("44.999,50", False)
    app.record("Main bank", RENT)
    assert app.balance("Main bank") == ("-5.000,50", True)


@pytest.mark.parametrize(
    ("changes", "expected"),
    [
        pytest.param({"date": "31/12/2026"}, {"date": NOT_AFTER_OPENING}, id="11"),
        pytest.param({"amount": "0"}, {"amount": NOT_POSITIVE}, id="12-zero"),
        pytest.param({"amount": "-500"}, {"amount": NOT_POSITIVE}, id="12-negative"),
        pytest.param(
            {"payee": "", "category": ""},
            {"payee": "Enter a payee.", "category": "Choose a category."},
            id="13",
        ),
    ],
)
def test_examples_11_12_and_13_refused(app: App, changes: dict, expected: dict):
    assert errors(app.add("Main bank", GROCERIES, **changes)) == expected
    assert app.page("Main bank")["movements"] == []

    # Editing follows the same rules.
    [movement] = app.record("Main bank", GROCERIES)
    before = app.page("Main bank")
    assert errors(app.edit(movement, GROCERIES, **changes)) == expected
    assert app.page("Main bank") == before


@pytest.mark.parametrize(
    ("changes", "expected"),
    [
        pytest.param(
            {"type": "credit_card"},
            {"type": "The type can't change once the account has movements."},
            id="14-type",
        ),
        pytest.param(
            {"currency": "USD"},
            {"currency": "The currency can't change once the account has movements."},
            id="14-currency",
        ),
        pytest.param(
            {"opening_date": "05/01/2027"},
            {"opening_date": "Enter a date before the first movement, 05/01/2027."},
            id="16",
        ),
    ],
)
def test_examples_14_and_16_account_changes_refused(app: App, changes: dict, expected: dict):
    app.record("Main bank", GROCERIES, SALARY, DOLLARS)
    before = app.listed()

    assert errors(app.edit_account(BANK, **changes)) == expected
    assert app.listed() == before


def test_example_15_an_account_with_movements_is_not_deleted(app: App):
    app.record("Main bank", GROCERIES, SALARY, DOLLARS)
    response = app.delete_account("Main bank")

    assert response.status_code == 409
    assert response.json() == {"text": "This account has 3 movements. Delete them first."}
    assert app.balance("Main bank") == ("99.999,50", False)


def test_example_17_a_data_file_from_before_this_slice(tmp_path: Path):
    old = tmp_path / "old.db"
    with closing(sqlite3.connect(old)) as database, database:
        # Exactly the table that spec 001b's version of the app created.
        database.execute(
            """CREATE TABLE account (
                id INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
                nickname VARCHAR NOT NULL,
                nickname_key VARCHAR NOT NULL,
                type VARCHAR NOT NULL,
                currency VARCHAR NOT NULL,
                opening_balance_cents BIGINT NOT NULL,
                opening_date DATE NOT NULL,
                UNIQUE (nickname_key)
            )"""
        )
        database.executemany(
            "INSERT INTO account VALUES (?, ?, ?, ?, 'ARS', ?, '2026-12-31')",
            [
                (1, "Main bank", "main bank", "savings", 10000000),
                (2, "Visa", "visa", "credit_card", 8000000),
            ],
        )
    app = App(old)

    assert app.ids == {"Main bank": 1, "Visa": 2}
    assert app.balance("Main bank") == ("100.000,00", False)
    assert app.balance("Visa") == ("-80.000,00", True)
    assert [app.page(n)["movements"] for n in app.ids] == [[], []]
    app.record("Main bank", GROCERIES)
    assert app.balance("Main bank") == ("79.999,50", False)


# The fields


def test_categories_are_the_ones_in_the_spec(app: App):
    assert app.client.get("/api/movement-options").json()["categories"] == {
        "money_out": [
            "Groceries",
            "Eating out",
            "Housing",
            "Utilities and phone",
            "Transport",
            "Health",
            "Education",
            "Clothing",
            "Leisure and travel",
            "Gifts",
            "Other",
            "Not spending",
        ],
        "money_in": ["Salary", "Refund", "Other income", "Not income"],
    }


def test_all_errors_are_returned_together(app: App):
    url = f"/api/accounts/{app.ids['Main bank']}/movements"
    assert errors(app.client.post(url, json={})) == {
        "direction": "Choose Money out or Money in.",
        "date": "Enter a date such as 28/12/2026.",
        "amount": "Enter the amount.",
        "payee": "Enter a payee.",
        "category": "Choose a category.",
    }


@pytest.mark.parametrize(
    ("form", "category"), [(GROCERIES, "Salary"), (SALARY, "Groceries"), (GROCERIES, "Pets")]
)
def test_the_category_must_belong_to_the_direction(app: App, form: dict, category: str):
    response = app.add("Main bank", form, category=category)
    assert errors(response) == {"category": "Choose a category."}


@pytest.mark.parametrize(
    ("changes", "expected"),
    [
        ({"amount": "1.23"}, "Use a dot for thousands and a comma for decimals, such as "),
        ({"amount": "10,505"}, "Use at most 2 decimals."),
        ({"amount": "1.000.000.000.000"}, "The amount is too large."),
        ({"amount": "-0"}, NOT_POSITIVE),
        ({"payee": "x" * 61}, "Use at most 60 characters."),
        ({"note": "x" * 201}, "Use at most 200 characters."),
        ({"payee": "Transfer 12345678"}, NUMBER_IN_TEXT),
        ({"payee": "4500 1234-5678 9010"}, NUMBER_IN_TEXT),
        ({"note": "card 1234 - 5678"}, NUMBER_IN_TEXT),
        ({"note": "card 1234\u20135678"}, NUMBER_IN_TEXT),
        ({"date": "2027-01-05"}, "Enter a date such as 28/12/2026."),
        ({"date": "16/01/2032"}, "The date can't be more than 5 years ahead."),
    ],
)
def test_field_limits(app: App, changes: dict, expected: str):
    [field] = changes
    found = errors(app.add("Main bank", GROCERIES, **changes))
    assert list(found) == [field]
    assert found[field].startswith(expected)


@pytest.mark.parametrize(
    "changes",
    [
        {"date": "01/01/2027"},
        {"date": "15/01/2032"},
        {"amount": "0,01"},
        {"amount": "999.999.999.999,99"},
        {"payee": " " + "x" * 60 + " "},
        {"note": "x" * 200},
        {"payee": "Kiosk 1234567"},
        {"note": "2 items of 1500, order 12345, table 678"},
    ],
)
def test_values_at_the_limits_are_accepted(app: App, changes: dict):
    assert app.add("Main bank", GROCERIES, **changes).status_code == 201


def test_five_years_after_29_february_is_28_february(app: App):
    app.today = date(2028, 2, 29)
    assert app.add("Main bank", GROCERIES, date="28/02/2033").status_code == 201
    assert app.add("Main bank", GROCERIES, date="01/03/2033").status_code == 400


# The account page


def test_the_page_shows_the_account_and_each_movement(app: App):
    [movement] = app.record("Main bank", {**GROCERIES, "payee": " Ñandú ", "note": " Weekly "})
    page = app.page("Main bank")

    assert page["account"] == app.account("Main bank")
    assert page["account"]["opening_balance"] == "100.000,00"
    assert page["account"]["opening_date"] == "31/12/2026"
    assert page["account"]["movement_count"] == 1
    assert page["movements"] == [
        {
            **GROCERIES,
            "id": movement,
            "payee": "Ñandú",
            "note": "Weekly",
            "reconciled": False,
            "other_side": None,
            "balance": {"amount": "79.999,50", "is_debt": False, "meaning": "available"},
        },
    ]


def test_the_order_of_movements(app: App):
    dates = ["05/01/2027", "10/01/2027", "05/01/2027", "15/01/2027"]
    first, second, third, today = app.record(
        "Main bank", *({**GROCERIES, "date": d} for d in dates)
    )
    far, near = app.record(
        "Main bank", {**GROCERIES, "date": "20/02/2027"}, {**GROCERIES, "date": "16/01/2027"}
    )
    page = app.page("Main bank")

    assert [m["id"] for m in page["movements"]] == [today, second, third, first]
    assert [m["id"] for m in page["upcoming"]] == [near, far]


def test_a_movement_changes_only_its_own_account(app: App):
    """AC3: with both currencies, each balance uses only its own movements."""
    app.client.post("/api/accounts", json={**BANK, "nickname": "Dollars", "currency": "USD"})
    app = App(app.db_path)
    app.record("Main bank", GROCERIES)
    app.record("Dollars", {**GROCERIES, "amount": "10,00"})

    assert app.balance("Main bank") == ("79.999,50", False)
    assert app.balance("Dollars") == ("99.990,00", False)
    assert app.balance("Visa") == ("-80.000,00", True)
    assert len(app.page("Dollars")["movements"]) == 1


def test_payees_are_suggested_once_from_every_account(app: App):
    app.record("Main bank", {**GROCERIES, "payee": "corner SHOP"}, SALARY)
    app.record("Visa", GROCERIES)

    # The latest spelling wins.
    assert app.client.get("/api/movement-options").json()["payees"] == ["Corner shop", "Employer"]


def test_movements_survive_a_restart(app: App):
    app.record("Main bank", GROCERIES)
    before = app.page("Main bank")
    assert App(app.db_path).page("Main bank") == before


# Deleted in another tab


def test_a_deleted_movement_cannot_be_saved(app: App):
    [movement] = app.record("Main bank", GROCERIES)
    assert app.delete(movement).status_code == 204

    for changes in ({}, {"payee": ""}):
        response = app.edit(movement, GROCERIES, **changes)
        assert (response.status_code, response.json()) == (404, MOVEMENT_GONE)
    assert app.delete(movement).status_code == 204
    assert app.page("Main bank")["movements"] == []


def test_an_old_tab_cannot_change_a_movement_created_later(app: App):
    [old] = app.record("Main bank", GROCERIES)
    app.delete(old)
    [new] = app.record("Main bank", SALARY)

    assert new != old
    assert app.edit(old, GROCERIES).status_code == 404


def test_a_deleted_account_has_no_page_and_takes_no_movements(app: App):
    assert app.delete_account("Visa").status_code == 204

    for response in (
        app.client.get(f"/api/accounts/{app.ids['Visa']}"),
        app.add("Visa", CLOTHING),
        app.add("Visa", CLOTHING, payee=""),
    ):
        assert (response.status_code, response.json()) == (404, ACCOUNT_GONE)


# Accounts with movements


def test_the_other_account_fields_can_still_change(app: App):
    app.record("Main bank", GROCERIES)
    response = app.edit_account(
        BANK, nickname="Bank", opening_balance="200.000", opening_date="04/01/2027"
    )

    assert response.status_code == 200
    assert response.json()["current_balance"]["amount"] == "179.999,50"
    assert app.account("Bank") == response.json()


def test_an_upcoming_movement_also_locks_the_account(app: App):
    [movement] = app.record("Visa", INSTALLMENT)

    assert set(errors(app.edit_account(VISA, type="savings", currency="USD"))) == {
        "type",
        "currency",
    }
    response = app.delete_account("Visa")
    assert response.status_code == 409
    assert response.json() == {"text": "This account has 1 movement. Delete it first."}

    app.delete(movement)
    assert app.edit_account(VISA, type="savings", currency="USD").status_code == 200
    assert app.delete_account("Visa").status_code == 204


def test_the_database_itself_refuses_to_orphan_movements(app: App):
    app.record("Main bank", GROCERIES)
    with Session(AccountStore(app.db_path).engine) as session:
        session.delete(session.get(Account, app.ids["Main bank"]))
        with pytest.raises(IntegrityError):
            session.commit()


@pytest.mark.parametrize("check", ["read_movement", "read_account"])
def test_nobody_else_can_write_between_the_check_and_the_save(app: App, monkeypatch, check: str):
    """Another tab could otherwise add a movement while an account's type is changing."""
    [movement] = app.record("Main bank", GROCERIES)
    refused = []

    def check_while_another_writes(*args):
        with closing(sqlite3.connect(app.db_path, timeout=0)) as other:
            try:
                other.execute("BEGIN IMMEDIATE")
            except sqlite3.OperationalError as error:
                refused.append(str(error))
        return original(*args)

    original = getattr(app_module, check)
    monkeypatch.setattr(app_module, check, check_while_another_writes)
    if check == "read_movement":
        assert app.add("Main bank", SALARY).status_code == 201
        assert app.edit(movement, GROCERIES).status_code == 200
        assert refused == ["database is locked"] * 2
    else:
        assert app.edit_account(BANK).status_code == 200
        assert refused == ["database is locked"]
