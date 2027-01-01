"""What the API sends back: each answer, ready to display. No web code or database library here."""

from collections import defaultdict
from datetime import date

from pydantic import BaseModel

from moneybriz.accounts import (
    DATE_FORMAT,
    AccountType,
    Currency,
    balance_meaning,
    display_balance,
    is_debt,
    net_totals,
    sort_key,
)
from moneybriz.database import Account, Movement
from moneybriz.money import format_amount, typed_amount
from moneybriz.movements import (
    Direction,
    current_balance,
    past_and_upcoming,
    running_balances,
)
from moneybriz.transfers import OtherSide, describe, same_currency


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
    other_side: OtherSide | None = None  # Only for transfers.


class ListedMovement(MovementView):
    """A movement in the list of its account."""

    balance: BalanceView  # The account's balance after this movement.


class TransferAccount(BaseModel):
    """An account to choose in From and To."""

    id: int
    nickname: str


class AccountPage(BaseModel):
    """One account and its movements, in the order they are shown."""

    account: AccountView
    upcoming: list[ListedMovement]
    movements: list[ListedMovement]
    transfer_accounts: list[TransferAccount]  # In the same currency, this one included.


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

    balances = []
    for account in accounts:
        cents = current_balance(
            account.type, account.opening_balance_cents, by_account[account.id], today
        )
        balances.append((account.currency, account.type, cents))

    return AccountsOverview(
        accounts=[
            view(account, by_account[account.id], today)
            for account in sorted(accounts, key=lambda a: (a.currency, sort_key(a.nickname)))
        ],
        totals=[
            CurrencyTotal(currency=currency, total=total_view(cents))
            for currency, cents in net_totals(balances).items()
        ],
    )


def movement_view(movement: Movement, other: OtherSide | None) -> MovementView:
    return MovementView(
        id=movement.id,
        direction=movement.direction,
        date=movement.date.strftime(DATE_FORMAT),
        amount=format_amount(movement.amount_cents),
        payee=describe(movement.direction, other) if other else movement.payee,
        category=movement.category,
        note=movement.note,
        reconciled=movement.reconciled,
        other_side=other,
    )


def account_page(
    account: Account,
    movements: list[Movement],
    other_sides: dict[int, OtherSide],
    accounts: list[Account],
    today: date,
) -> AccountPage:
    past, upcoming = past_and_upcoming(movements, today)
    # Upcoming movements have the latest dates, so they continue from the past ones.
    oldest_first = past + upcoming
    balances = running_balances(account.type, account.opening_balance_cents, oldest_first)
    listed = [
        ListedMovement(
            **dict(movement_view(movement, other_sides.get(movement.transfer_id))),
            balance=balance_view(account.type, cents),
        )
        for movement, cents in zip(oldest_first, balances, strict=True)
    ]
    return AccountPage(
        account=view(account, movements, today),
        upcoming=listed[len(past) :],
        movements=listed[: len(past)][::-1],
        transfer_accounts=[
            TransferAccount(id=other.id, nickname=other.nickname)
            for other in same_currency(account, accounts)
        ],
    )
