"""Spec 001a: every example, and the edge cases the backend decides."""

from datetime import date
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from moneybriz.app import create_app
from moneybriz.storage import AccountStore

BANK = {
    "nickname": "Main bank",
    "type": "savings",
    "currency": "ARS",
    "opening_balance": "150.000,50",
    "opening_date": "01/12/2026",
}
VISA = {**BANK, "nickname": "Visa", "type": "credit_card", "opening_balance": "80.000"}
DAY = date(2026, 12, 1)
STORED_BANK = ("Main bank", "savings", "ARS", 15000050, DAY)
STORED_VISA = ("Visa", "credit_card", "ARS", 8000000, DAY)
GONE = {"text": "This account no longer exists."}


class App:
    """The running app with the two accounts every example starts with."""

    def __init__(self, db_path: Path):
        self.db_path = db_path
        app = create_app(db_path=db_path, today=lambda: date(2026, 12, 29))
        self.client = TestClient(app, base_url="http://127.0.0.1:8000")
        if not self.listed():
            self.create(BANK)
            self.create(VISA)
        self.ids = {account["nickname"]: account["id"] for account in self.listed()}

    def create(self, form: dict):
        return self.client.post("/api/accounts", json=form)

    def edit(self, form: dict, **changes: str):
        """Send the whole form with some fields changed, as the page does."""
        url = f"/api/accounts/{self.ids[form['nickname']]}"
        return self.client.put(url, json={**form, **changes})

    def delete(self, nickname: str):
        return self.client.delete(f"/api/accounts/{self.ids[nickname]}")

    def listed(self) -> list[dict]:
        return self.client.get("/api/accounts").json()["accounts"]

    def stored(self) -> list[tuple]:
        return [
            (a.nickname, a.type, a.currency, a.opening_balance_cents, a.opening_date)
            for a in AccountStore(self.db_path).all()
        ]


@pytest.fixture
def app(tmp_path: Path) -> App:
    return App(tmp_path / "test.db")


@pytest.mark.parametrize(
    ("form", "changes", "stored", "shown"),
    [
        pytest.param(
            VISA,
            {"opening_balance": "90.000"},
            [STORED_BANK, ("Visa", "credit_card", "ARS", 9000000, DAY)],
            ("ARS", "-90.000,00", True),
            id="1",
        ),
        pytest.param(
            BANK,
            {"nickname": "Bank"},
            [("Bank", "savings", "ARS", 15000050, DAY), STORED_VISA],
            ("ARS", "150.000,50", False),
            id="2",
        ),
        pytest.param(
            BANK,
            {"nickname": "main BANK"},
            [("main BANK", "savings", "ARS", 15000050, DAY), STORED_VISA],
            ("ARS", "150.000,50", False),
            id="3",
        ),
        pytest.param(
            BANK,
            {"type": "credit_card"},
            [("Main bank", "credit_card", "ARS", 15000050, DAY), STORED_VISA],
            ("ARS", "-150.000,50", True),
            id="5",
        ),
        pytest.param(
            BANK,
            {"currency": "USD"},
            [("Main bank", "savings", "USD", 15000050, DAY), STORED_VISA],
            ("USD", "150.000,50", False),
            id="6",
        ),
    ],
)
def test_examples_saved(app: App, form, changes, stored, shown):
    response = app.edit(form, **changes)

    assert response.status_code == 200
    assert app.stored() == stored
    [listed] = [a for a in app.listed() if a["id"] == app.ids[form["nickname"]]]
    assert (listed["currency"], listed["opening_balance"], listed["is_debt"]) == shown
    assert response.json() == listed


@pytest.mark.parametrize(
    ("changes", "fields"),
    [
        pytest.param({"nickname": " MAIN bank "}, {"nickname"}, id="4"),
        pytest.param({"opening_date": "30/12/2026"}, {"opening_date"}, id="7"),
        pytest.param(
            {"nickname": "", "opening_balance": "1.23"}, {"nickname", "opening_balance"}, id="8"
        ),
    ],
)
def test_examples_rejected(app: App, changes, fields):
    response = app.edit(VISA, **changes)

    assert response.status_code == 400
    assert set(response.json()["errors"]) == fields
    assert app.stored() == [STORED_BANK, STORED_VISA]


def test_example_9_deleted_also_after_a_restart(app: App):
    assert app.delete("Main bank").status_code == 204
    assert app.stored() == [STORED_VISA]
    assert [a["nickname"] for a in App(app.db_path).listed()] == ["Visa"]


def test_example_11_a_deleted_nickname_is_free(app: App):
    app.delete("Main bank")
    assert app.create(BANK).status_code == 201


def test_the_date_can_be_changed(app: App):
    assert app.edit(VISA, opening_date="29/12/2026").status_code == 200
    assert app.stored()[1][-1] == date(2026, 12, 29)


def test_saving_without_changes_changes_nothing(app: App):
    assert app.edit(BANK).status_code == 200
    assert app.stored() == [STORED_BANK, STORED_VISA]


def test_the_last_save_wins(app: App):
    app.edit(VISA, opening_balance="1")
    app.edit(VISA, opening_balance="2")
    assert app.stored()[1][3] == 200


@pytest.mark.parametrize("changes", [{}, {"nickname": ""}])
def test_a_deleted_account_cannot_be_saved(app: App, changes: dict):
    app.delete("Visa")
    response = app.edit(VISA, **changes)

    assert (response.status_code, response.json()) == (404, GONE)
    assert app.stored() == [STORED_BANK]


def test_an_old_tab_cannot_change_an_account_created_later(app: App):
    app.delete("Visa")
    app.create({**VISA, "nickname": "New card"})
    before = app.stored()

    assert app.edit(VISA).status_code == 404
    assert app.delete("Visa").status_code == 204
    assert app.stored() == before


def test_deleting_twice_is_not_an_error(app: App):
    assert app.delete("Visa").status_code == 204
    assert app.delete("Visa").status_code == 204
    assert app.stored() == [STORED_BANK]


def test_the_database_itself_refuses_a_duplicate(app: App, monkeypatch: pytest.MonkeyPatch):
    """Two submissions at the same moment can both pass the first check."""
    monkeypatch.setattr(AccountStore, "used_nicknames", lambda self, except_id=None: set())

    response = app.edit(VISA, nickname="Main bank")
    assert response.json() == {"errors": {"nickname": "This nickname is already used."}}
    assert app.stored() == [STORED_BANK, STORED_VISA]


@pytest.mark.parametrize("type", ["savings", "credit_card"])
@pytest.mark.parametrize(
    ("balance", "typed"),
    [("80.000", "80.000,00"), ("-500,25", "-500,25"), ("0", "0,00"), ("1234", "1.234,00")],
)
def test_the_balance_is_given_as_it_would_be_typed(app: App, type, balance, typed):
    app.edit(VISA, type=type, opening_balance=balance)
    before = app.stored()

    [visa] = [a for a in app.listed() if a["nickname"] == "Visa"]
    assert visa["typed_balance"] == typed
    # Saving the form as it was filled in must not change the amount.
    app.edit(VISA, type=type, opening_balance=visa["typed_balance"])
    assert app.stored() == before
