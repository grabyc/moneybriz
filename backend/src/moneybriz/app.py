from collections import defaultdict
from collections.abc import Callable
from datetime import date
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from moneybriz.accounts import (
    DATE_FORMAT,
    AccountType,
    Currency,
    InvalidAccount,
    balance_meaning,
    display_balance,
    is_debt,
    net_total,
    read_account,
    sort_key,
)
from moneybriz.money import format_amount, typed_amount
from moneybriz.movements import (
    CATEGORIES,
    Direction,
    InvalidMovement,
    StillUpcoming,
    check_mark,
    current_balance,
    distinct_payees,
    is_upcoming,
    read_movement,
    running_balances,
)
from moneybriz.storage import (
    Account,
    AccountGone,
    AccountHasMovements,
    AccountStore,
    Movement,
    MovementGone,
    MovementReconciled,
)

ACCOUNT_GONE = "This account no longer exists."
MOVEMENT_GONE = "This movement no longer exists."


class Message(BaseModel):
    text: str


class AccountForm(BaseModel):
    """What the user typed, unchecked. An empty text means the field was left blank."""

    nickname: str = ""
    type: str = ""
    currency: str = ""
    opening_balance: str = ""
    opening_date: str = ""


class MovementForm(BaseModel):
    """What the user typed, unchecked. An empty text means the field was left blank."""

    direction: str = ""
    date: str = ""
    amount: str = ""
    payee: str = ""
    category: str = ""
    note: str = ""


class ReconciledMark(BaseModel):
    reconciled: bool


class FormErrors(BaseModel):
    """One message per wrong field."""

    errors: dict[str, str]


class BalanceView(BaseModel):
    """A balance, ready to display."""

    amount: str
    is_debt: bool
    meaning: str


class AccountView(BaseModel):
    """An account, ready to display."""

    id: int
    nickname: str
    type: AccountType
    currency: Currency
    opening_balance: str
    typed_balance: str  # As the user would type it, to fill in the edit form.
    is_debt: bool
    balance_meaning: str
    opening_date: str
    current_balance: BalanceView
    movement_count: int  # Upcoming ones too. Above zero, type and currency can't change.


class CurrencyTotal(BaseModel):
    """What is left in one currency after paying every card, ready to display."""

    currency: Currency
    total: BalanceView


class AccountsOverview(BaseModel):
    """Every account, and one total for each currency in use."""

    accounts: list[AccountView]
    totals: list[CurrencyTotal]


class MovementView(BaseModel):
    """A movement, ready to display and to fill in the edit form."""

    id: int
    direction: Direction
    date: str
    amount: str
    payee: str
    category: str
    note: str
    reconciled: bool


class ListedMovement(MovementView):
    """A movement in the list of its account."""

    balance: BalanceView  # The account's balance after this movement.


class AccountPage(BaseModel):
    """One account and its movements, in the order they are shown."""

    account: AccountView
    upcoming: list[ListedMovement]
    movements: list[ListedMovement]


class Categories(BaseModel):
    money_out: list[str]
    money_in: list[str]


class MovementOptions(BaseModel):
    """What the movement form offers to choose from."""

    categories: Categories
    payees: list[str]


def balance_view(type: str, cents: int) -> BalanceView:
    return BalanceView(
        amount=display_balance(type, cents),
        is_debt=is_debt(type, cents),
        meaning=balance_meaning(type, cents),
    )


def total_view(cents: int) -> BalanceView:
    """A total reads like a savings balance, but below zero it is owed, not overdrawn."""
    total = balance_view(AccountType.savings, cents)
    return total.model_copy(update={"meaning": "owed"}) if total.is_debt else total


def view(account: Account, movements: list[Movement], today: date) -> AccountView:
    cents = account.opening_balance_cents
    current = current_balance(account.type, cents, movements, today)
    return AccountView(
        id=account.id,
        nickname=account.nickname,
        type=account.type,
        currency=account.currency,
        opening_balance=display_balance(account.type, cents),
        typed_balance=typed_amount(cents),
        is_debt=is_debt(account.type, cents),
        balance_meaning=balance_meaning(account.type, cents),
        opening_date=account.opening_date.strftime(DATE_FORMAT),
        current_balance=balance_view(account.type, current),
        movement_count=len(movements),
    )


def accounts_overview(
    accounts: list[Account], movements: list[Movement], today: date
) -> AccountsOverview:
    by_account = defaultdict(list)
    for movement in movements:
        by_account[movement.account_id].append(movement)

    balances = defaultdict(list)
    for account in accounts:
        cents = current_balance(
            account.type, account.opening_balance_cents, by_account[account.id], today
        )
        balances[account.currency].append((account.type, cents))

    return AccountsOverview(
        accounts=[
            view(account, by_account[account.id], today)
            for account in sorted(accounts, key=lambda a: (a.currency, sort_key(a.nickname)))
        ],
        totals=[
            CurrencyTotal(currency=currency, total=total_view(net_total(balances[currency])))
            for currency in sorted(balances)
        ],
    )


def movement_view(movement: Movement) -> MovementView:
    return MovementView(
        id=movement.id,
        direction=movement.direction,
        date=movement.date.strftime(DATE_FORMAT),
        amount=format_amount(movement.amount_cents),
        payee=movement.payee,
        category=movement.category,
        note=movement.note,
        reconciled=movement.reconciled,
    )


def account_page(account: Account, movements: list[Movement], today: date) -> AccountPage:
    oldest_first = sorted(movements, key=lambda m: (m.date, m.id))
    balances = running_balances(account.type, account.opening_balance_cents, oldest_first)
    listed = [
        ListedMovement(
            **movement_view(movement).model_dump(), balance=balance_view(account.type, cents)
        )
        for movement, cents in zip(oldest_first, balances, strict=True)
    ]
    # Upcoming movements have the latest dates, so they are all at the end.
    counted = sum(not is_upcoming(movement.date, today) for movement in movements)
    return AccountPage(
        account=view(account, movements, today),
        upcoming=listed[counted:],
        movements=listed[:counted][::-1],
    )


def invalid_form(invalid: InvalidAccount | InvalidMovement) -> JSONResponse:
    return JSONResponse({"errors": invalid.errors}, status_code=400)


def message(text: str, status_code: int) -> JSONResponse:
    return JSONResponse({"text": text}, status_code=status_code)


def create_app(
    dist_dir: Path | None = None,
    db_path: Path | None = None,
    today: Callable[[], date] = date.today,
) -> FastAPI:
    """Build the app. With dist_dir, it also serves the built frontend."""
    app = FastAPI(title="MoneyBriz")
    store = AccountStore(db_path)

    # Refuse other host names, so a malicious web page can't reach the app through the browser.
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])

    # operation_id becomes the function name in the generated frontend client.
    @app.get("/api/message", operation_id="getMessage")
    def get_message() -> Message:
        return Message(text="MoneyBriz API is running")

    @app.get("/api/accounts", operation_id="listAccounts")
    def list_accounts() -> AccountsOverview:
        return accounts_overview(store.all(), store.movements(), today())

    @app.post(
        "/api/accounts",
        operation_id="createAccount",
        status_code=201,
        response_model=AccountView,
        responses={400: {"model": FormErrors}},
    )
    def create_account(form: AccountForm):
        try:
            new = read_account(form.model_dump(), today(), store.used_nicknames())
            return view(store.add(new), [], today())
        except InvalidAccount as invalid:
            return invalid_form(invalid)

    @app.get(
        "/api/accounts/{account_id}",
        operation_id="getAccount",
        response_model=AccountPage,
        responses={404: {"model": Message}},
    )
    def get_account(account_id: int):
        try:
            return account_page(store.get(account_id), store.movements(account_id), today())
        except AccountGone:
            return message(ACCOUNT_GONE, 404)

    @app.put(
        "/api/accounts/{account_id}",
        operation_id="updateAccount",
        response_model=AccountView,
        responses={400: {"model": FormErrors}, 404: {"model": Message}},
    )
    def update_account(account_id: int, form: AccountForm):
        used = store.used_nicknames(except_id=account_id)
        try:
            account = store.update(
                account_id,
                lambda in_use: read_account(form.model_dump(), today(), used, in_use),
            )
            return view(account, store.movements(account_id), today())
        except InvalidAccount as invalid:
            return invalid_form(invalid)
        except AccountGone:
            return message(ACCOUNT_GONE, 404)

    @app.delete(
        "/api/accounts/{account_id}",
        operation_id="deleteAccount",
        status_code=204,
        responses={409: {"model": Message}},
    )
    def delete_account(account_id: int):
        try:
            store.delete(account_id)
        except AccountHasMovements as error:
            what = (
                "1 movement. Delete it"
                if error.count == 1
                else f"{error.count} movements. Delete them"
            )
            return message(f"This account has {what} first.", 409)

    @app.get("/api/movement-options", operation_id="getMovementOptions")
    def get_movement_options() -> MovementOptions:
        return MovementOptions(
            categories=Categories(**CATEGORIES),
            payees=distinct_payees(movement.payee for movement in store.movements()),
        )

    @app.post(
        "/api/accounts/{account_id}/movements",
        operation_id="createMovement",
        status_code=201,
        response_model=MovementView,
        responses={400: {"model": FormErrors}, 404: {"model": Message}},
    )
    def create_movement(account_id: int, form: MovementForm):
        try:
            movement = store.add_movement(
                account_id,
                lambda opening_date: read_movement(form.model_dump(), today(), opening_date),
            )
            return movement_view(movement)
        except InvalidMovement as invalid:
            return invalid_form(invalid)
        except AccountGone:
            return message(ACCOUNT_GONE, 404)

    @app.put(
        "/api/movements/{movement_id}",
        operation_id="updateMovement",
        response_model=MovementView,
        responses={400: {"model": FormErrors}, 404: {"model": Message}},
    )
    def update_movement(movement_id: int, form: MovementForm):
        try:
            movement = store.update_movement(
                movement_id,
                lambda opening_date, reconciled: read_movement(
                    form.model_dump(), today(), opening_date, reconciled
                ),
            )
            return movement_view(movement)
        except InvalidMovement as invalid:
            return invalid_form(invalid)
        except MovementGone:
            return message(MOVEMENT_GONE, 404)

    @app.put(
        "/api/movements/{movement_id}/reconciled",
        operation_id="setReconciled",
        response_model=MovementView,
        responses={404: {"model": Message}, 409: {"model": Message}},
    )
    def set_reconciled(movement_id: int, mark: ReconciledMark):
        try:
            movement = store.set_reconciled(
                movement_id, mark.reconciled, lambda day: check_mark(mark.reconciled, day, today())
            )
            return movement_view(movement)
        except StillUpcoming:
            return message("An upcoming movement can't be reconciled yet.", 409)
        except MovementGone:
            return message(MOVEMENT_GONE, 404)

    @app.delete(
        "/api/movements/{movement_id}",
        operation_id="deleteMovement",
        status_code=204,
        responses={409: {"model": Message}},
    )
    def delete_movement(movement_id: int):
        try:
            store.delete_movement(movement_id)
        except MovementReconciled:
            return message("This movement is reconciled. Untick Reconciled first.", 409)

    # Mounted last: "/" matches every path, so API routes must come first.
    if dist_dir is not None:
        app.mount("/", StaticFiles(directory=dist_dir, html=True))

    return app
