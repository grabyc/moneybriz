"""Spec 002d: every example. Each one also checks the top row against the current balance."""

from datetime import date
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from moneybriz import movements
from moneybriz.app import create_app

BANK = {
    "nickname": "Main bank",
    "type": "savings",
    "currency": "ARS",
    "opening_balance": "100.000,00",
    "opening_date": "31/12/2026",
}
VISA = {**BANK, "nickname": "Visa", "type": "credit_card", "opening_balance": "80.000,00"}


def out(day: str, amount: str) -> dict:
    return {
        "direction": "money_out",
        "date": f"{day}/2027",
        "amount": amount,
        "payee": "Corner shop",
        "category": "Other",
    }


def into(day: str, amount: str) -> dict:
    return {**out(day, amount), "direction": "money_in", "category": "Other income"}


EXAMPLE_1 = [out("05/01", "20.000,50"), into("10/01", "50.000,00"), out("11/01", "30.000,00")]
EXAMPLE_2 = [out("05/01", "10.000,00"), into("08/01", "4.000,00")]


class Page:
    """One account's page in the running app."""

    def __init__(self, db_path: Path, account: dict):
        app = create_app(db_path=db_path, today=lambda: date(2027, 1, 15))
        self.client = TestClient(app, base_url="http://127.0.0.1:8000")
        self.id = self.client.post("/api/accounts", json=account).json()["id"]

    def record(self, *forms: dict) -> list[int]:
        """Add movements that must be accepted, and return their ids."""
        responses = [
            self.client.post(f"/api/accounts/{self.id}/movements", json=form) for form in forms
        ]
        assert [response.status_code for response in responses] == [201] * len(forms)
        return [response.json()["id"] for response in responses]

    def column(self) -> list[str]:
        """The Balance column of Movements by date, so upside down compared to the page."""
        page = self.load()
        shown = [movement["balance"] for movement in page["movements"]]
        assert shown[0] == page["account"]["current_balance"]  # AC2, in every example.
        return [describe(balance) for balance in reversed(shown)]

    def upcoming(self) -> list[str]:
        return [describe(movement["balance"]) for movement in self.load()["upcoming"]]

    def load(self) -> dict:
        return self.client.get(f"/api/accounts/{self.id}").json()


def describe(balance: dict) -> str:
    """Such as "-90.000,00 red owed"."""
    red = "red" if balance["is_debt"] else ""
    return " ".join(filter(None, [balance["amount"], red, balance["meaning"]]))


def available(*amounts: str) -> list[str]:
    return [f"{amount} available" for amount in amounts]


@pytest.fixture
def bank(tmp_path: Path) -> Page:
    return Page(tmp_path / "test.db", BANK)


@pytest.fixture
def visa(tmp_path: Path) -> Page:
    return Page(tmp_path / "test.db", VISA)


def test_example_1_savings(bank: Page):
    bank.record(*EXAMPLE_1)

    assert bank.column() == available("79.999,50", "129.999,50", "99.999,50")


def test_examples_2_and_3_credit_card_and_upcoming(visa: Page):
    visa.record(*EXAMPLE_2)
    assert visa.column() == ["-90.000,00 red owed", "-86.000,00 red owed"]
    assert visa.upcoming() == []

    # The furthest one is added first: the date decides, not the order of adding.
    visa.record(out("20/02", "10.000,00"), out("20/01", "10.000,00"))
    assert visa.upcoming() == ["-96.000,00 red owed", "-106.000,00 red owed"]
    assert visa.column() == ["-90.000,00 red owed", "-86.000,00 red owed"]
    assert visa.load()["account"]["current_balance"]["amount"] == "-86.000,00"


def test_example_4_a_movement_added_later_with_an_earlier_date(bank: Page):
    bank.record(*EXAMPLE_1)
    bank.record(out("07/01", "10.000,00"))

    assert bank.column() == available("79.999,50", "69.999,50", "119.999,50", "89.999,50")


def test_example_5_edited(bank: Page):
    [first, *_] = bank.record(*EXAMPLE_1)
    bank.client.put(f"/api/movements/{first}", json=out("05/01", "25.000,50"))

    assert bank.column() == available("74.999,50", "124.999,50", "94.999,50")


def test_example_6_deleted(bank: Page):
    [_, income, _] = bank.record(*EXAMPLE_1)
    bank.client.delete(f"/api/movements/{income}")

    assert bank.column() == available("79.999,50", "49.999,50")


def test_example_7_same_day_in_the_order_added(bank: Page):
    bank.record(out("05/01", "60.000,00"), into("05/01", "5.000,00"))

    assert bank.column() == available("40.000,00", "45.000,00")


def test_example_8_zero_and_overdrawn(bank: Page):
    bank.record(out("05/01", "100.000,00"), out("06/01", "5.000,50"))

    assert bank.column() == ["0,00", "-5.000,50 red overdrawn"]


def test_only_upcoming_movements_start_from_the_opening_balance(bank: Page):
    bank.record(out("20/01", "10.000,00"))

    assert bank.upcoming() == available("90.000,00")


def test_running_balances_are_calculated_without_web_or_database():
    rows = [
        SimpleNamespace(direction="money_out", amount_cents=30),
        SimpleNamespace(direction="money_in", amount_cents=10),
    ]

    assert movements.running_balances("savings", 100, rows) == [70, 80]
    assert movements.running_balances("credit_card", 100, rows) == [130, 120]
    assert movements.running_balances("savings", 100, []) == []


def test_past_and_upcoming_are_apart_and_oldest_first():
    today = date(2027, 1, 15)
    tomorrow = SimpleNamespace(id=1, date=date(2027, 1, 16))
    second_today = SimpleNamespace(id=4, date=today)
    first_today = SimpleNamespace(id=2, date=today)
    yesterday = SimpleNamespace(id=3, date=date(2027, 1, 14))

    past, upcoming = movements.past_and_upcoming(
        [tomorrow, second_today, first_today, yesterday], today
    )

    assert past == [yesterday, first_today, second_today]
    assert upcoming == [tomorrow]
    assert movements.past_and_upcoming([], today) == ([], [])
