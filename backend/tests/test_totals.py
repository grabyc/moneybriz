"""Spec 002c: every example, and the total after each kind of change."""

from datetime import date
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from moneybriz import accounts
from moneybriz.app import create_app

BANK = {
    "nickname": "Main bank",
    "type": "savings",
    "currency": "ARS",
    "opening_balance": "100.000,00",
    "opening_date": "31/12/2026",
}
VISA = {**BANK, "nickname": "Visa", "type": "credit_card", "opening_balance": "86.000,00"}
DOLLARS = {**BANK, "nickname": "Dollars", "currency": "USD", "opening_balance": "500,00"}
PURCHASE = {
    "direction": "money_out",
    "date": "05/01/2027",
    "amount": "10.000,00",
    "payee": "Shoe shop",
    "category": "Clothing",
}


class App:
    """The running app, starting without accounts."""

    def __init__(self, db_path: Path):
        app = create_app(db_path=db_path, today=lambda: date(2027, 1, 15))
        self.client = TestClient(app, base_url="http://127.0.0.1:8000")

    def create(self, form: dict, **changes: str) -> int:
        response = self.client.post("/api/accounts", json={**form, **changes})
        assert response.status_code == 201
        return response.json()["id"]

    def buy(self, account_id: int, **changes: str) -> int:
        url = f"/api/accounts/{account_id}/movements"
        response = self.client.post(url, json={**PURCHASE, **changes})
        assert response.status_code == 201
        return response.json()["id"]

    def totals(self) -> dict[str, tuple]:
        """Each currency's total as shown: the amount, if it is red, and the spoken word."""
        totals = self.client.get("/api/accounts").json()["totals"]
        shown = {
            t["currency"]: (t["total"]["amount"], t["total"]["is_debt"], t["total"]["meaning"])
            for t in totals
        }
        assert len(shown) == len(totals)  # Never two totals for one currency.
        return shown


@pytest.fixture
def app(tmp_path: Path) -> App:
    return App(tmp_path / "test.db")


@pytest.mark.parametrize(
    ("forms", "totals"),
    [
        pytest.param([BANK, VISA], {"ARS": ("14.000,00", False, "available")}, id="1"),
        pytest.param(
            [BANK, VISA, DOLLARS],
            {"ARS": ("14.000,00", False, "available"), "USD": ("500,00", False, "available")},
            id="2",
        ),
        pytest.param(
            [BANK, {**VISA, "opening_balance": "120.000,00"}],
            {"ARS": ("-20.000,00", True, "owed")},
            id="3",
        ),
        pytest.param(
            [{**BANK, "opening_balance": "-5.000,50"}, VISA],
            {"ARS": ("-91.000,50", True, "owed")},
            id="4",
        ),
        pytest.param(
            [BANK, {**VISA, "opening_balance": "-5.000,00"}],
            {"ARS": ("105.000,00", False, "available")},
            id="5",
        ),
        pytest.param(
            [BANK, {**VISA, "opening_balance": "100.000,00"}],
            {"ARS": ("0,00", False, "")},
            id="6",
        ),
        pytest.param([VISA], {"ARS": ("-86.000,00", True, "owed")}, id="7"),
    ],
)
def test_examples(app: App, forms: list[dict], totals: dict):
    for form in forms:
        app.create(form)

    assert app.totals() == totals


def test_example_8_upcoming_movements_do_not_count(app: App):
    app.create(BANK)
    visa = app.create(VISA)
    app.buy(visa, date="20/01/2027")

    assert app.totals() == {"ARS": ("14.000,00", False, "available")}


def test_no_accounts_no_totals(app: App):
    assert app.totals() == {}


def test_debt_in_one_currency_leaves_the_other_alone(app: App):
    app.create(BANK)
    app.create(VISA, currency="USD", opening_balance="300,00")

    assert app.totals() == {
        "ARS": ("100.000,00", False, "available"),
        "USD": ("-300,00", True, "owed"),
    }


def test_total_follows_every_change(app: App):
    def ars() -> str:
        return app.totals()["ARS"][0]

    bank = app.create(BANK)
    assert ars() == "100.000,00"
    visa = app.create(VISA)
    assert ars() == "14.000,00"

    # Movements: add, edit, delete.
    purchase = app.buy(visa)
    assert ars() == "4.000,00"
    app.client.put(f"/api/movements/{purchase}", json={**PURCHASE, "amount": "12.000,00"})
    assert ars() == "2.000,00"
    app.client.delete(f"/api/movements/{purchase}")
    assert ars() == "14.000,00"

    # Accounts: edit, delete.
    app.client.put(f"/api/accounts/{bank}", json={**BANK, "opening_balance": "90.000,00"})
    assert ars() == "4.000,00"
    app.client.delete(f"/api/accounts/{visa}")
    assert ars() == "90.000,00"


def test_net_total_is_calculated_without_web_or_database():
    assert accounts.net_total([]) == 0
    assert accounts.net_total([("savings", 100), ("savings", -30), ("credit_card", 50)]) == 20


def test_each_currency_is_totalled_apart():
    balances = [("USD", "savings", 7), ("ARS", "savings", 100), ("ARS", "credit_card", 30)]

    assert list(accounts.net_totals(balances).items()) == [("ARS", 70), ("USD", 7)]
    assert accounts.net_totals([]) == {}
