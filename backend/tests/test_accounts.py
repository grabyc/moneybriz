"""Spec 001: every example, and the edge cases the backend decides."""

import subprocess
from datetime import date, datetime
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from moneybriz.app import create_app
from moneybriz.storage import AccountStore

TODAY = date(2026, 12, 22)
REPO = Path(__file__).parents[2]
ENTER_A_DATE = "Enter a date such as 28/12/2026."
TAKEN = "This nickname is already used."
DOTS_AND_COMMAS = "Use a dot for thousands and a comma for decimals, such as 150.000,50."


class App:
    """The running app plus a direct look at what it stored."""

    def __init__(self, db_path: Path):
        self.db_path = db_path
        app = create_app(db_path=db_path, today=lambda: TODAY)
        self.client = TestClient(app, base_url="http://127.0.0.1:8000")

    def create(self, nickname="Reserve", type="savings", currency="ARS", balance="0", day=None):
        form = {
            "nickname": nickname,
            "type": type,
            "currency": currency,
            "opening_balance": balance,
            "opening_date": day or "22/12/2026",
        }
        return self.client.post("/api/accounts", json=form)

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


def errors(response) -> dict:
    assert response.status_code == 400
    return response.json()["errors"]


@pytest.mark.parametrize(
    ("nickname", "type", "currency", "balance", "day", "cents"),
    [
        pytest.param("Main bank", "savings", "ARS", "150000,50", "01/12/2026", 15000050, id="1"),
        pytest.param("Overdraft", "savings", "ARS", "-500,25", "22/12/2026", -50025, id="4"),
        pytest.param("Visa ARS", "credit_card", "ARS", "80000", "22/12/2026", 8000000, id="5"),
        pytest.param("Reserve", "savings", "ARS", "150.000,50", "22/12/2026", 15000050, id="11"),
        pytest.param("Reserve", "savings", "ARS", "1.234", "22/12/2026", 123400, id="12"),
        pytest.param("Visa USD", "credit_card", "USD", "-5.000", "22/12/2026", -500000, id="16"),
    ],
)
def test_examples_created(app: App, nickname, type, currency, balance, day, cents):
    assert app.create(nickname, type, currency, balance, day).status_code == 201
    assert app.stored() == [
        (nickname, type, currency, cents, datetime.strptime(day, "%d/%m/%Y").date())
    ]


@pytest.mark.parametrize(
    ("change", "expected"),
    [
        pytest.param({"balance": "1.23"}, {"opening_balance": DOTS_AND_COMMAS}, id="7"),
        pytest.param(
            {"nickname": "1234-5678"},
            {"nickname": "Use a nickname, not an account or card number."},
            id="8",
        ),
        pytest.param({"currency": "EUR"}, {"currency": "Choose ARS or USD."}, id="9"),
        pytest.param(
            {"day": "23/12/2026"}, {"opening_date": "The date can't be in the future."}, id="10"
        ),
        pytest.param({"balance": "-500.25"}, {"opening_balance": DOTS_AND_COMMAS}, id="13"),
        pytest.param(
            {"balance": "10,505"}, {"opening_balance": "Use at most 2 decimals."}, id="14"
        ),
        pytest.param(
            {"balance": "1.000.000.000.000"},
            {"opening_balance": "The amount is too large."},
            id="15",
        ),
    ],
)
def test_examples_rejected(app: App, change: dict, expected: dict):
    assert errors(app.create(**change)) == expected
    assert app.stored() == []


def test_examples_2_3_and_6_nickname_is_unique(app: App):
    app.create("Main bank", "savings", "ARS", "150000,50", "01/12/2026")
    before = app.stored()

    assert errors(app.create("Main bank", "savings", "USD", "200")) == {"nickname": TAKEN}
    assert errors(app.create(" main BANK ", "credit_card")) == {"nickname": TAKEN}
    assert app.stored() == before

    assert app.create("Main bank USD", "savings", "USD", "200", "01/12/2026").status_code == 201
    assert app.stored()[-1][3] == 20000


def test_accents_are_kept_and_compared(app: App):
    assert app.create("ñandú").status_code == 201
    assert errors(app.create("ÑANDÚ")) == {"nickname": TAKEN}
    # The same letters, written as base letter plus separate accent.
    assert errors(app.create("n\u0303andu\u0301")) == {"nickname": TAKEN}
    assert app.create("nandu").status_code == 201
    assert app.stored()[0][0] == "ñandú"


@pytest.mark.parametrize(
    ("nickname", "message"),
    [
        ("   ", "Enter a nickname."),
        ("x" * 41, "Use at most 40 characters."),
        ("1a2b3c4d5e6f7g8", "Use a nickname, not an account or card number."),
    ],
)
def test_nickname_limits(app: App, nickname: str, message: str):
    assert errors(app.create(nickname)) == {"nickname": message}


def test_nickname_at_the_limits_is_accepted(app: App):
    assert app.create("  " + "x" * 40 + "  ").status_code == 201
    assert app.create("Bank 1234567").status_code == 201
    assert app.stored()[0][0] == "x" * 40


def test_all_errors_are_returned_together(app: App):
    assert errors(app.client.post("/api/accounts", json={})) == {
        "nickname": "Enter a nickname.",
        "type": "Choose Savings or Credit card.",
        "currency": "Choose ARS or USD.",
        "opening_balance": "Enter the opening balance.",
        "opening_date": ENTER_A_DATE,
    }


def test_a_used_nickname_is_reported_with_the_other_errors(app: App):
    app.create("Main bank")
    assert set(errors(app.create("Main bank", balance="abc"))) == {"nickname", "opening_balance"}


@pytest.mark.parametrize(
    "day", ["12/28/2026", "28/12/26", "2026-12-28", "30/02/2026", "22-12-2026", "today", " "]
)
def test_unreadable_date_is_rejected(app: App, day: str):
    assert errors(app.create(day=day)) == {"opening_date": ENTER_A_DATE}


@pytest.mark.parametrize("day", ["1/12/2026", "01/12/2026", " 01/12/2026 "])
def test_date_is_read_day_first(app: App, day: str):
    assert app.create(day=day).status_code == 201
    assert app.stored()[0][-1] == date(2026, 12, 1)


def test_submitting_twice_creates_one_account(app: App):
    assert app.create("Main bank").status_code == 201
    assert app.create("Main bank").status_code == 400
    assert len(app.stored()) == 1


def test_the_database_itself_refuses_a_duplicate(app: App, monkeypatch: pytest.MonkeyPatch):
    """Two submissions at the same moment can both pass the first check."""
    app.create("Main bank")
    monkeypatch.setattr(AccountStore, "used_nicknames", lambda self: set())

    assert errors(app.create("MAIN BANK")) == {"nickname": TAKEN}
    assert len(app.stored()) == 1


@pytest.mark.parametrize(
    ("type", "balance", "shown", "typed", "is_debt", "meaning"),
    [
        ("savings", "150.000,50", "150.000,50", "150.000,50", False, "available"),
        ("savings", "-500,25", "-500,25", "-500,25", True, "overdrawn"),
        ("credit_card", "80.000", "-80.000,00", "80.000,00", True, "owed"),
        ("credit_card", "-5.000", "5.000,00", "-5.000,00", False, "in your favor"),
        ("savings", "0", "0,00", "0,00", False, ""),
        ("credit_card", "0", "0,00", "0,00", False, ""),
    ],
)
def test_list_says_what_the_balance_means(app: App, type, balance, shown, typed, is_debt, meaning):
    app.create("Reserve", type, "ARS", balance, "01/12/2026")

    [account] = app.listed()
    account.pop("id")
    assert account == {
        "nickname": "Reserve",
        "type": type,
        "currency": "ARS",
        "opening_balance": shown,
        "typed_balance": typed,
        "is_debt": is_debt,
        "balance_meaning": meaning,
        "opening_date": "01/12/2026",
        "current_balance": {"amount": shown, "is_debt": is_debt, "meaning": meaning},
        "movement_count": 0,
    }


def test_list_is_sorted_by_currency_then_nickname(app: App):
    for nickname, currency in [
        ("beta", "USD"),
        ("Zeta", "ARS"),
        ("Álamo", "ARS"),
        ("banco", "ARS"),
        ("Alfa", "USD"),
    ]:
        app.create(nickname, currency=currency)

    assert [(a["currency"], a["nickname"]) for a in app.listed()] == [
        ("ARS", "Álamo"),
        ("ARS", "banco"),
        ("ARS", "Zeta"),
        ("USD", "Alfa"),
        ("USD", "beta"),
    ]


def test_accounts_survive_a_restart(app: App):
    app.create("Main bank")
    before = app.listed()

    assert [account["nickname"] for account in before] == ["Main bank"]
    assert App(app.db_path).listed() == before


def test_data_file_is_ignored_by_git():
    command = ["git", "check-ignore", "--no-index", "-q", "data/moneybriz.db"]
    assert subprocess.run(command, cwd=REPO).returncode == 0
