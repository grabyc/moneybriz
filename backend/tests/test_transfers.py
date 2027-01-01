"""Spec 002b: every example, and the edge cases the backend decides."""

import sqlite3
from contextlib import closing
from datetime import date, datetime
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import event
from sqlalchemy.engine import Engine

from moneybriz import app as app_module
from moneybriz import transfers
from moneybriz.app import create_app
from moneybriz.backup import back_up, copies, restore
from moneybriz.storage import AccountStore

MAIN, RESERVE, VISA, DOLLARS = 1, 2, 3, 4

BANK = {
    "nickname": "Main bank",
    "type": "savings",
    "currency": "ARS",
    "opening_balance": "100.000,00",
    "opening_date": "31/12/2026",
}
ACCOUNTS = [
    BANK,
    {**BANK, "nickname": "Reserve", "opening_balance": "20.000,00"},
    {**BANK, "nickname": "Visa", "type": "credit_card", "opening_balance": "80.000,00"},
    {**BANK, "nickname": "Dollars", "currency": "USD", "opening_balance": "500,00"},
]
PAYMENT = {
    "from_account": str(MAIN),
    "to_account": str(VISA),
    "date": "05/01/2027",
    "amount": "50.000,50",
    "note": "",
}
GROCERIES = {
    "direction": "money_out",
    "date": "05/01/2027",
    "amount": "10.000,00",
    "payee": "Corner shop",
    "category": "Groceries",
}

UNTICK_IN_MAIN = "Untick Reconciled in Main bank to change this."

# Exactly the tables that spec 002e's version of the app created, with two movements.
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
    reconciled BOOLEAN DEFAULT 0 NOT NULL,
    FOREIGN KEY(account_id) REFERENCES account (id)
);
CREATE INDEX ix_movement_account_id ON movement (account_id);
INSERT INTO account VALUES
    (1, 'Main bank', 'main bank', 'savings', 'ARS', 10000000, '2026-12-31');
INSERT INTO movement VALUES
    (1, 1, 'money_out', '2027-01-05', 2000050, 'Corner shop', 'Groceries', '', 1),
    (2, 1, 'money_in', '2027-01-10', 5000000, 'Employer', 'Salary', '', 0);
"""


class App:
    """The running app, with the accounts of the spec's examples."""

    def __init__(self, db_path: Path, accounts: list[dict] = ACCOUNTS):
        self.db_path = db_path
        app = create_app(db_path=db_path, today=lambda: date(2027, 1, 15))
        self.client = TestClient(
            app, base_url="http://127.0.0.1:8000", raise_server_exceptions=False
        )
        for account in accounts:
            assert self.client.post("/api/accounts", json=account).status_code == 201

    def send(self, page: int = MAIN, **changes: str):
        return self.client.post(f"/api/accounts/{page}/transfers", json={**PAYMENT, **changes})

    def transfer(self, page: int = MAIN, **changes: str) -> int:
        """Record a transfer. Returns the id of its half in the account of the page."""
        response = self.send(page, **changes)
        assert response.status_code == 201, response.text
        return response.json()["id"]

    def edit(self, half: int, **changes: str):
        return self.client.put(f"/api/movements/{half}/transfer", json={**PAYMENT, **changes})

    def record(self, form: dict, account: int = MAIN) -> int:
        """Record a normal movement. Returns its id."""
        response = self.client.post(f"/api/accounts/{account}/movements", json=form)
        assert response.status_code == 201, response.text
        return response.json()["id"]

    def to_transfer(self, movement: int, **changes: str):
        url = f"/api/movements/{movement}/transfer?convert=true"
        return self.client.put(url, json={**PAYMENT, **changes})

    def to_movement(self, half: int, **changes: str):
        url = f"/api/movements/{half}?convert=true"
        return self.client.put(url, json={**GROCERIES, "amount": "50.000,50", **changes})

    def delete(self, half: int):
        return self.client.delete(f"/api/movements/{half}")

    def mark(self, half: int, reconciled: bool = True):
        url = f"/api/movements/{half}/reconciled"
        return self.client.put(url, json={"reconciled": reconciled})

    def page(self, account: int) -> dict:
        return self.client.get(f"/api/accounts/{account}").json()

    def listed(self, account: int) -> list[dict]:
        page = self.page(account)
        return page["upcoming"] + page["movements"]

    def half(self, account: int) -> int:
        """The id of the only movement in an account."""
        [movement] = self.listed(account)
        return movement["id"]

    def balance(self, account: int) -> str:
        """Also checks that the halves agree, and that the net total is still the same."""
        check_halves(self.db_path)
        overview = self.client.get("/api/accounts").json()
        totals = {total["currency"]: total["total"]["amount"] for total in overview["totals"]}
        assert totals == {"ARS": "40.000,00", "USD": "500,00"}
        return self.page(account)["account"]["current_balance"]["amount"]


def check_halves(db_path: Path) -> None:
    """Every transfer has two halves that differ only in account and direction."""
    with closing(sqlite3.connect(db_path)) as database:
        rows = database.execute(
            "SELECT transfer_id, account_id, direction, date, amount_cents, note"
            " FROM movement WHERE transfer_id IS NOT NULL ORDER BY transfer_id, direction"
        ).fetchall()
    for into, out in zip(rows[::2], rows[1::2], strict=True):
        assert (into[0], into[3:]) == (out[0], out[3:])
        assert (into[2], out[2]) == ("money_in", "money_out")
        assert into[1] != out[1]


@pytest.fixture
def app(tmp_path: Path) -> App:
    return App(tmp_path / "test.db")


@pytest.fixture
def ticked(app: App) -> App:
    """Example 11: the payment of example 1, ticked in Main bank."""
    assert app.mark(app.transfer()).status_code == 200
    return app


def test_example_1_a_card_payment_lowers_both_balances(app: App):
    response = app.send()

    assert response.status_code == 201
    assert response.json()["payee"] == "To Visa"
    assert app.balance(MAIN) == "49.999,50"
    assert app.balance(VISA) == "-29.999,50"


def test_example_2_each_list_names_the_other_account(app: App):
    app.transfer(note="January")
    [out], [into] = app.listed(MAIN), app.listed(VISA)

    for half, direction, payee, other in (
        (out, "money_out", "To Visa", {"account_id": VISA, "nickname": "Visa"}),
        (into, "money_in", "From Main bank", {"account_id": MAIN, "nickname": "Main bank"}),
    ):
        assert half["direction"] == direction
        assert half["payee"] == payee
        assert half["category"] == "Transfer"
        assert half["date"] == "05/01/2027"
        assert half["amount"] == "50.000,50"
        assert half["note"] == "January"
        assert half["other_side"] == {**other, "reconciled": False}


def test_a_normal_movement_has_no_other_side(app: App):
    app.client.post(f"/api/accounts/{MAIN}/movements", json=GROCERIES)

    assert app.listed(MAIN)[0]["other_side"] is None


def test_examples_3_and_4_into_this_account_and_below_zero(app: App):
    app.transfer()
    app.transfer(
        from_account=str(RESERVE), to_account=str(MAIN), amount="5.000,00", date="06/01/2027"
    )
    assert app.balance(MAIN) == "54.999,50"
    assert app.balance(RESERVE) == "15.000,00"

    app.transfer(amount="60.000,00", date="07/01/2027")
    assert app.balance(MAIN) == "-5.000,50"
    assert app.balance(VISA) == "30.000,50"
    balances = [app.page(account)["account"]["current_balance"] for account in (MAIN, VISA)]
    assert [(b["is_debt"], b["meaning"]) for b in balances] == [
        (True, "overdrawn"),
        (False, "in your favor"),
    ]


@pytest.mark.parametrize(
    ("page", "sides", "errors"),
    [
        pytest.param(MAIN, (MAIN, MAIN), {"to_account": "Choose two different accounts."}, id="5"),
        pytest.param(
            MAIN,
            (MAIN, DOLLARS),
            {"to_account": "Both accounts must have the same currency."},
            id="6",
        ),
        pytest.param(
            MAIN,
            (DOLLARS, MAIN),
            {"from_account": "Both accounts must have the same currency."},
            id="6-other-way",
        ),
        pytest.param(
            MAIN, (RESERVE, VISA), {"from_account": "From or To must be Main bank."}, id="7"
        ),
        pytest.param(MAIN, ("", MAIN), {"from_account": "Choose an account."}, id="no-from"),
        pytest.param(MAIN, (MAIN, ""), {"to_account": "Choose an account."}, id="no-to"),
        pytest.param(MAIN, (MAIN, 99), {"to_account": "This account no longer exists."}, id="gone"),
        pytest.param(
            MAIN, (MAIN, "Visa"), {"to_account": "This account no longer exists."}, id="not-an-id"
        ),
    ],
)
def test_examples_5_to_7_wrong_accounts(app: App, page: int, sides: tuple, errors: dict):
    response = app.send(page, from_account=str(sides[0]), to_account=str(sides[1]))

    assert response.status_code == 400
    assert response.json() == {"errors": errors}
    assert app.listed(MAIN) == app.listed(RESERVE) == app.listed(VISA) == []


@pytest.mark.parametrize("page", [MAIN, VISA])
def test_example_8_after_both_opening_dates(tmp_path: Path, page: int):
    late_visa = {**ACCOUNTS[2], "opening_date": "10/01/2027"}
    app = App(tmp_path / "test.db", [BANK, ACCOUNTS[1], late_visa])

    for day in ("31/12/2026", "05/01/2027", "10/01/2027"):
        response = app.send(page, date=day)
        assert response.json() == {
            "errors": {"date": "Enter a date after the opening date of Visa, 10/01/2027."}
        }
    assert app.send(page, date="11/01/2027").status_code == 201


def test_the_other_fields_follow_the_rules_of_any_movement(app: App):
    response = app.send(date="16/01/2032", amount="-5", note="Card 1234 5678")

    assert response.json() == {
        "errors": {
            "date": "The date can't be more than 5 years ahead.",
            "amount": "Enter an amount more than zero, without a sign.",
            "note": "Leave out account and card numbers.",
        }
    }


def test_example_9_upcoming_in_both(app: App):
    app.transfer(date="20/01/2027")

    for account, balance in ((MAIN, "100.000,00"), (VISA, "-80.000,00")):
        assert app.balance(account) == balance
        page = app.page(account)
        assert len(page["upcoming"]) == 1
        assert page["movements"] == []


def test_example_10_edited_from_the_other_account(app: App):
    app.transfer()
    response = app.edit(app.half(VISA), amount="40.000,00")

    assert response.status_code == 200
    assert response.json()["payee"] == "From Main bank"
    assert app.balance(MAIN) == "60.000,00"
    assert app.balance(VISA) == "-40.000,00"


def test_the_way_and_the_other_account_can_change(app: App):
    payment = app.transfer()
    changes = {"from_account": str(RESERVE), "to_account": str(MAIN)}
    assert app.edit(payment, **changes).status_code == 200

    assert app.balance(MAIN) == "150.000,50"
    assert app.balance(RESERVE) == "-30.000,50"
    assert app.balance(VISA) == "-80.000,00"
    assert app.listed(VISA) == []


def test_editing_checks_the_same_rules(app: App):
    payment = app.transfer()
    response = app.edit(payment, from_account=str(RESERVE), amount="0")

    assert response.json() == {
        "errors": {
            "from_account": "From or To must be Main bank.",
            "amount": "Enter an amount more than zero, without a sign.",
        }
    }
    assert app.balance(MAIN) == "49.999,50"


def test_example_11_each_side_is_ticked_apart(ticked: App):
    [main], [visa] = ticked.listed(MAIN), ticked.listed(VISA)

    assert (main["reconciled"], main["other_side"]["reconciled"]) == (True, False)
    assert (visa["reconciled"], visa["other_side"]["reconciled"]) == (False, True)


@pytest.mark.parametrize("page", [MAIN, VISA])
@pytest.mark.parametrize(
    ("changes", "fields"),
    [
        ({"amount": "40.000,00"}, {"amount"}),
        ({"date": "06/01/2027"}, {"date"}),
        ({"from_account": str(VISA), "to_account": str(MAIN)}, {"from_account", "to_account"}),
    ],
)
def test_example_12_locked_from_either_page(ticked: App, page: int, changes: dict, fields: set):
    response = ticked.edit(ticked.half(page), **changes)

    assert response.status_code == 400
    assert response.json() == {"errors": dict.fromkeys(fields, UNTICK_IN_MAIN)}
    assert ticked.balance(MAIN) == "49.999,50"


def test_example_12_the_other_account_is_locked_too(ticked: App):
    response = ticked.edit(ticked.half(MAIN), to_account=str(RESERVE))

    assert response.json() == {"errors": {"to_account": UNTICK_IN_MAIN}}


@pytest.mark.parametrize("page", [MAIN, VISA])
def test_example_12_not_deleted_from_either_page(ticked: App, page: int):
    response = ticked.delete(ticked.half(page))

    assert response.status_code == 409
    assert response.json() == {
        "text": "This transfer is reconciled in Main bank. Untick Reconciled there first."
    }
    assert ticked.balance(VISA) == "-29.999,50"


def test_both_ticked_accounts_are_named(ticked: App):
    visa = ticked.half(VISA)
    ticked.mark(visa)

    assert ticked.edit(visa, amount="1,00").json() == {
        "errors": {"amount": "Untick Reconciled in Main bank and Visa to change this."}
    }
    assert ticked.delete(visa).json() == {
        "text": "This transfer is reconciled in Main bank and Visa. Untick Reconciled there first."
    }


@pytest.mark.parametrize("page", [MAIN, VISA])
def test_example_13_the_note_can_change(ticked: App, page: int):
    # The same amount typed in another way is not a change.
    response = ticked.edit(ticked.half(page), note="Paid at the branch", amount="50000,50")
    assert response.status_code == 200

    [main], [visa] = ticked.listed(MAIN), ticked.listed(VISA)
    assert main["note"] == visa["note"] == "Paid at the branch"
    assert (main["reconciled"], visa["reconciled"]) == (True, False)


def test_unticked_it_can_change_and_be_deleted(ticked: App):
    main = ticked.half(MAIN)
    ticked.mark(main, False)

    assert ticked.edit(main, amount="40.000,00").status_code == 200
    assert ticked.delete(main).status_code == 204


@pytest.mark.parametrize("page", [MAIN, VISA])
def test_example_14_deleted_from_both(app: App, page: int):
    app.transfer()
    other = app.transfer(amount="1,00")
    app.delete(other)
    assert app.delete(app.half(page)).status_code == 204

    assert app.balance(MAIN) == "100.000,00"
    assert app.balance(VISA) == "-80.000,00"
    assert app.listed(MAIN) == app.listed(VISA) == []


def test_example_15_renaming_an_account(app: App):
    app.transfer()
    renamed = {**ACCOUNTS[2], "nickname": "Visa Gold"}
    assert app.client.put(f"/api/accounts/{VISA}", json=renamed).status_code == 200

    assert app.listed(MAIN)[0]["payee"] == "To Visa Gold"


@pytest.mark.parametrize("account", [MAIN, VISA])
def test_example_18_the_locks_of_an_account_with_movements(app: App, account: int):
    app.transfer()
    url, form = f"/api/accounts/{account}", ACCOUNTS[account - 1]

    assert app.client.delete(url).json() == {
        "text": "This account has 1 movement. Delete it first."
    }
    errors = app.client.put(
        url, json={**form, "currency": "USD", "opening_date": "05/01/2027"}
    ).json()["errors"]
    assert set(errors) == {"currency", "opening_date"}


def test_example_19_a_data_file_from_before_this_slice(tmp_path: Path):
    old = tmp_path / "old.db"
    create_old_file(old)

    check_old_data(App(old, []))
    check_old_data(App(old, []))  # Updating happens only once.


def test_example_19_a_restored_copy_from_before_this_slice(tmp_path: Path):
    data_file = tmp_path / "moneybriz.db"
    create_old_file(data_file)
    back_up(tmp_path, date(2027, 1, 14))
    app = App(data_file, [ACCOUNTS[1]])
    app.transfer(to_account=str(RESERVE))
    [copy] = copies(tmp_path)
    restore(tmp_path, copy, datetime(2027, 1, 15, 10))

    check_old_data(App(data_file, []))


def create_old_file(path: Path) -> None:
    with closing(sqlite3.connect(path)) as database:
        database.executescript(OLD_DATA)


def check_old_data(app: App) -> None:
    page = app.page(MAIN)
    assert [(m["payee"], m["reconciled"], m["other_side"]) for m in page["movements"]] == [
        ("Employer", False, None),
        ("Corner shop", True, None),
    ]
    assert page["account"]["current_balance"]["amount"] == "129.999,50"


def test_an_updated_file_has_the_same_columns_as_a_new_one(tmp_path: Path):
    old, new = tmp_path / "old.db", tmp_path / "new.db"
    create_old_file(old)
    AccountStore(old)
    AccountStore(new)

    def columns(path: Path) -> list[tuple]:
        with closing(sqlite3.connect(path)) as database:
            return database.execute("PRAGMA table_info(movement)").fetchall()

    assert columns(old) == columns(new)
    assert "transfer_id" in [name for _, name, *_ in columns(new)]


def test_deleted_in_another_tab(app: App):
    payment = app.transfer()
    visa = app.half(VISA)
    app.delete(payment)

    for half in (payment, visa):
        response = app.edit(half)
        assert response.status_code == 404
        assert response.json() == {"text": "This movement no longer exists."}
        assert app.delete(half).status_code == 204


def test_the_account_of_the_page_was_deleted_in_another_tab(app: App):
    app.client.delete(f"/api/accounts/{MAIN}")
    response = app.send()

    assert response.status_code == 404
    assert response.json() == {"text": "This account no longer exists."}


def test_ticked_in_one_tab_while_edited_in_another(app: App):
    form_opened_before = app.transfer()
    app.mark(app.half(VISA))
    response = app.edit(form_opened_before, amount="40.000,00")

    assert response.json() == {"errors": {"amount": "Untick Reconciled in Visa to change this."}}


@pytest.mark.parametrize("action", ["add", "edit", "delete"])
def test_an_interrupted_save_keeps_neither_half(app: App, action: str):
    payment = None if action == "add" else app.transfer()
    before = app.listed(MAIN), app.listed(VISA)
    writes = []

    def crash(_connection, _cursor, statement, *_):
        if statement.startswith(("INSERT INTO movement", "UPDATE movement", "DELETE")):
            writes.append(statement)
            raise RuntimeError("the computer stopped")

    event.listen(Engine, "after_cursor_execute", crash)
    try:
        response = {
            "add": app.send,
            "edit": lambda: app.edit(payment, amount="40.000,00"),
            "delete": lambda: app.delete(payment),
        }[action]()
    finally:
        event.remove(Engine, "after_cursor_execute", crash)

    assert response.status_code == 500
    assert len(writes) == 1
    assert (app.listed(MAIN), app.listed(VISA)) == before
    check_halves(app.db_path)


def test_half_a_transfer_is_not_edited_as_a_normal_movement(app: App):
    response = app.client.put(f"/api/movements/{app.transfer()}", json=GROCERIES)

    assert response.status_code == 409
    assert response.json() == {"text": "This is a transfer now. Reload the page to edit it."}
    assert app.balance(MAIN) == "49.999,50"


def test_a_normal_movement_is_not_edited_as_a_transfer(app: App):
    url = f"/api/accounts/{MAIN}/movements"
    movement = app.client.post(url, json=GROCERIES).json()["id"]
    response = app.edit(movement)

    assert response.status_code == 409
    assert response.json() == {"text": "This is not a transfer now. Reload the page to edit it."}


def test_a_transfer_is_never_suggested_as_a_payee(app: App):
    app.transfer()
    app.client.post(f"/api/accounts/{MAIN}/movements", json=GROCERIES)
    options = app.client.get("/api/movement-options").json()

    assert options["payees"] == ["Corner shop"]
    assert "Transfer" not in options["categories"]["money_out"] + options["categories"]["money_in"]


def test_each_page_offers_the_accounts_in_its_currency(app: App):
    names = [account["nickname"] for account in app.page(VISA)["transfer_accounts"]]
    assert names == ["Main bank", "Reserve", "Visa"]
    assert app.page(DOLLARS)["transfer_accounts"] == [{"id": DOLLARS, "nickname": "Dollars"}]


def test_reading_a_transfer_needs_no_web_or_database():
    bank, visa = (
        SimpleNamespace(id=id, nickname=name, currency="ARS", opening_date=date(2026, 12, 31))
        for id, name in ((1, "Main bank"), (2, "Visa"))
    )
    form = {**PAYMENT, "to_account": "2"}

    assert transfers.read_transfer(
        form, date(2027, 1, 15), bank, [bank, visa]
    ) == transfers.NewTransfer(
        from_account=1, to_account=2, date=date(2027, 1, 5), amount_cents=5000050, note=""
    )


def test_nobody_else_can_write_between_the_check_and_the_save(app: App, monkeypatch):
    """Another tab could otherwise tick one side, or delete the other account, in between."""
    refused = []

    def check_while_another_writes(*args):
        with closing(sqlite3.connect(app.db_path, timeout=0)) as other:
            with pytest.raises(sqlite3.OperationalError, match="database is locked"):
                other.execute("BEGIN IMMEDIATE")
            refused.append(True)
        return original(*args)

    original = app_module.read_transfer
    monkeypatch.setattr(app_module, "read_transfer", check_while_another_writes)

    assert app.edit(app.transfer(), amount="40.000,00").status_code == 200
    assert refused == [True] * 2


# Converting. These changes move the net total, so they read balances without checking it.


def balances(app: App) -> tuple[str, str]:
    check_halves(app.db_path)
    main, visa = (app.page(id)["account"]["current_balance"]["amount"] for id in (MAIN, VISA))
    return main, visa


NOT_SPENDING = {
    **GROCERIES,
    "amount": "50.000,50",
    "payee": "Visa payment",
    "category": "Not spending",
    "note": "January",
}


def test_example_16_a_movement_becomes_a_transfer(app: App):
    movement = app.record(NOT_SPENDING)
    assert balances(app) == ("49.999,50", "-80.000,00")
    response = app.to_transfer(movement, note="January")

    assert response.status_code == 200
    assert response.json()["id"] == movement  # The same movement, so its place in the day stays.
    assert (app.balance(MAIN), app.balance(VISA)) == ("49.999,50", "-29.999,50")
    [out], [into] = app.listed(MAIN), app.listed(VISA)
    assert [(m["payee"], m["category"], m["note"]) for m in (out, into)] == [
        ("To Visa", "Transfer", "January"),
        ("From Main bank", "Transfer", "January"),
    ]
    assert into["reconciled"] is False
    assert app.client.get("/api/movement-options").json()["payees"] == []


def test_money_in_becomes_a_transfer_into_this_account(app: App):
    received = {**NOT_SPENDING, "direction": "money_in", "category": "Not income"}
    movement = app.record(received, VISA)
    assert app.to_transfer(movement).status_code == 200

    assert (app.balance(MAIN), app.balance(VISA)) == ("49.999,50", "-29.999,50")
    assert app.listed(VISA)[0]["payee"] == "From Main bank"


def test_a_transfer_recorded_in_both_accounts_counts_twice_until_one_is_deleted(app: App):
    movement = app.record(NOT_SPENDING)
    duplicate = app.record(
        {**NOT_SPENDING, "direction": "money_in", "category": "Not income"}, VISA
    )
    app.to_transfer(movement)
    assert balances(app) == ("49.999,50", "20.001,00")

    app.delete(duplicate)
    assert (app.balance(MAIN), app.balance(VISA)) == ("49.999,50", "-29.999,50")


@pytest.mark.parametrize(
    ("page", "expected"),
    [(MAIN, ("49.999,50", "-80.000,00")), (VISA, ("100.000,00", "-130.000,50"))],
)
def test_example_17_a_transfer_becomes_a_movement_of_the_open_page(
    app: App, page: int, expected: tuple
):
    app.transfer(note="January")
    half = app.half(page)
    response = app.to_movement(half, note="January")

    assert response.status_code == 200
    assert balances(app) == expected
    [movement] = app.listed(page)
    assert movement["id"] == half
    assert movement["payee"] == "Corner shop"
    assert movement["category"] == "Groceries"
    assert movement["note"] == "January"
    assert movement["other_side"] is None
    assert app.listed(VISA if page == MAIN else MAIN) == []


def test_converting_back_and_forth(app: App):
    movement = app.record(NOT_SPENDING)
    for _ in range(2):
        assert app.to_transfer(movement).status_code == 200
        assert (app.balance(MAIN), app.balance(VISA)) == ("49.999,50", "-29.999,50")
        assert app.to_movement(movement).status_code == 200
        assert balances(app) == ("49.999,50", "-80.000,00")
    # Also from the half that was added second.
    app.to_transfer(movement)
    visa = app.half(VISA)
    app.to_movement(visa)
    assert app.to_transfer(visa).status_code == 200
    assert (app.balance(MAIN), app.balance(VISA)) == ("49.999,50", "-29.999,50")


@pytest.mark.parametrize("page", [MAIN, VISA])
def test_example_12_a_reconciled_transfer_is_not_converted(ticked: App, page: int):
    response = ticked.to_movement(ticked.half(page))

    assert response.status_code == 409
    assert response.json() == {
        "text": "This transfer is reconciled in Main bank. Untick Reconciled there first."
    }
    assert ticked.balance(VISA) == "-29.999,50"


def test_example_12_a_reconciled_movement_is_not_converted(app: App):
    movement = app.record(NOT_SPENDING)
    app.mark(movement)
    response = app.to_transfer(movement)

    assert response.status_code == 409
    assert response.json() == {"text": "This movement is reconciled. Untick Reconciled first."}
    assert app.listed(VISA) == []


def test_converting_follows_the_same_rules(app: App):
    movement = app.record(NOT_SPENDING)
    assert app.to_transfer(movement, to_account=str(DOLLARS)).json() == {
        "errors": {"to_account": "Both accounts must have the same currency."}
    }
    payment = app.transfer()
    assert app.to_movement(payment, payee="", category="Transfer").json() == {
        "errors": {"payee": "Enter a payee.", "category": "Choose a category."}
    }
    assert len(app.listed(MAIN)) == 2
    assert len(app.listed(VISA)) == 1


def test_converted_already_in_another_tab(app: App):
    """A form opened before the change must not undo it."""
    movement = app.record(NOT_SPENDING)
    app.to_transfer(movement)
    for response in (
        app.to_transfer(movement),
        app.client.put(f"/api/movements/{movement}", json=NOT_SPENDING),
    ):
        assert response.status_code == 409
        assert response.json() == {"text": "This is a transfer now. Reload the page to edit it."}
    assert len(app.listed(VISA)) == 1

    app.to_movement(movement)
    for response in (app.to_movement(movement), app.edit(movement)):
        assert response.status_code == 409
        assert response.json() == {
            "text": "This is not a transfer now. Reload the page to edit it."
        }
    assert app.listed(VISA) == []


def test_converting_what_was_deleted_in_another_tab(app: App):
    payment = app.transfer()
    app.delete(payment)

    for response in (app.to_movement(payment), app.to_transfer(payment)):
        assert response.status_code == 404
        assert response.json() == {"text": "This movement no longer exists."}


@pytest.mark.parametrize("to_transfer", [True, False])
def test_an_interrupted_conversion_changes_nothing(app: App, to_transfer: bool):
    movement = app.record(NOT_SPENDING) if to_transfer else app.transfer()
    before = app.listed(MAIN), app.listed(VISA)
    written = []

    def crash_on_the_second(_connection, _cursor, statement, *_):
        if statement.startswith(("INSERT INTO movement", "UPDATE movement", "DELETE")):
            written.append(statement)
            if len(written) == 2:
                raise RuntimeError("the computer stopped")

    event.listen(Engine, "after_cursor_execute", crash_on_the_second)
    try:
        response = app.to_transfer(movement) if to_transfer else app.to_movement(movement)
    finally:
        event.remove(Engine, "after_cursor_execute", crash_on_the_second)

    assert response.status_code == 500
    assert len(written) == 2
    assert (app.listed(MAIN), app.listed(VISA)) == before
