"""Movement rules. No web or database code here, so they can be tested and reused alone."""

import re
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date
from enum import StrEnum
from itertools import accumulate
from typing import Protocol

from moneybriz.accounts import (
    DATE_FORMAT,
    AccountType,
    nickname_key,
    parse_date,
    read_fields,
    sort_key,
)
from moneybriz.money import parse_amount

YEARS_AHEAD = 5

UNTICK_FIRST = "Untick Reconciled to change this."

# Eight or more digits, even with spaces or any kind of dash between them.
LONG_NUMBER = re.compile(r"\d(?:[\s\-\u2010-\u2015\u2212]*\d){7}")


class Direction(StrEnum):
    money_out = "money_out"
    money_in = "money_in"


# "Not spending" and "Not income" change the balance, but reports will leave them out.
CATEGORIES = {
    Direction.money_out: [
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
    Direction.money_in: ["Salary", "Refund", "Other income", "Not income"],
}


@dataclass(frozen=True)
class NewMovement:
    direction: Direction
    date: date
    amount_cents: int  # Always more than zero. The direction says which way it goes.
    payee: str
    category: str
    note: str


class Counted(Protocol):
    """What the balance needs to know about a movement."""

    direction: str
    date: date
    amount_cents: int


class Dated(Protocol):
    """What the order of the list needs to know about a movement."""

    id: int
    date: date


class StillUpcoming(Exception):
    """The bank hasn't recorded this movement yet, so it can't be reconciled."""


class InvalidMovement(Exception):
    """Holds one message per wrong field."""

    def __init__(self, errors: dict[str, str]):
        super().__init__(errors)
        self.errors = errors


def is_upcoming(day: date, today: date) -> bool:
    """A movement counts from its own date on."""
    return day > today


def check_mark(reconciled: bool, day: date, today: date) -> None:
    """Refuse to mark an upcoming movement. Removing a mark is always allowed."""
    if reconciled and is_upcoming(day, today):
        raise StillUpcoming


def _change(type: str, movement: Counted) -> int:
    """How much a movement adds to the balance. Below zero, it lowers it."""
    # A card balance is money owed, so spending raises it and a refund lowers it.
    raises = Direction.money_out if type == AccountType.credit_card else Direction.money_in
    return movement.amount_cents if movement.direction == raises else -movement.amount_cents


def current_balance(
    type: str, opening_cents: int, movements: Iterable[Counted], today: date
) -> int:
    """The opening balance plus every movement dated up to today."""
    return opening_cents + sum(
        _change(type, movement) for movement in movements if not is_upcoming(movement.date, today)
    )


def running_balances(type: str, opening_cents: int, movements: Iterable[Counted]) -> list[int]:
    """The balance after each movement, which must come oldest first."""
    changes = (_change(type, movement) for movement in movements)
    _, *balances = accumulate(changes, initial=opening_cents)
    return balances


def past_and_upcoming[M: Dated](movements: Iterable[M], today: date) -> tuple[list[M], list[M]]:
    """The movements that count already, and those that don't yet. Each list is oldest first."""
    past, upcoming = [], []
    for movement in sorted(movements, key=lambda m: (m.date, m.id)):
        (upcoming if is_upcoming(movement.date, today) else past).append(movement)
    return past, upcoming


def distinct_payees(payees: Iterable[str]) -> list[str]:
    """Each payee once, in alphabetical order. The last spelling given wins. Transfers have none."""
    last_spelling = {nickname_key(payee): payee for payee in payees if payee}
    return sorted(last_spelling.values(), key=sort_key)


def _read_direction(text: str) -> Direction:
    if text not in list(Direction):
        raise ValueError("Choose Money out or Money in.")
    return Direction(text)


def _latest_date(today: date) -> date:
    try:
        return today.replace(year=today.year + YEARS_AHEAD)
    except ValueError:  # 29 February, and that year has none.
        return today.replace(year=today.year + YEARS_AHEAD, day=28)


def read_date(text: str, today: date, opening_date: date, whose: str = "") -> date:
    """Whose opening date it is matters only if there are two accounts: " of Visa"."""
    day = parse_date(text)
    if day <= opening_date:
        opened = f"{opening_date:{DATE_FORMAT}}"
        raise ValueError(f"Enter a date after the opening date{whose}, {opened}.")
    if day > _latest_date(today):
        raise ValueError(f"The date can't be more than {YEARS_AHEAD} years ahead.")
    return day


def read_amount(text: str) -> int:
    if not text.strip():
        raise ValueError("Enter the amount.")
    cents = parse_amount(text)
    if cents <= 0:
        raise ValueError("Enter an amount more than zero, without a sign.")
    return cents


def read_text(text: str, longest: int) -> str:
    text = text.strip()
    if len(text) > longest:
        raise ValueError(f"Use at most {longest} characters.")
    if LONG_NUMBER.search(text):
        raise ValueError("Leave out account and card numbers.")
    return text


def _read_payee(text: str) -> str:
    if not text.strip():
        raise ValueError("Enter a payee.")
    return read_text(text, 60)


def _read_category(text: str, direction: str) -> str:
    # Without a valid direction, only a missing category can be told apart as wrong.
    known = CATEGORIES.get(direction)
    if not text or (known is not None and text not in known):
        raise ValueError("Choose a category.")
    return text


def read_movement(
    form: dict[str, str], today: date, opening_date: date, reconciled: Counted | None = None
) -> NewMovement:
    """Check every field and return the movement, or raise InvalidMovement with all the errors.

    When editing a reconciled movement, pass it as reconciled: what the bank confirmed can't change.
    """
    values, errors = read_fields(
        form,
        {
            "direction": _read_direction,
            "date": lambda text: read_date(text, today, opening_date),
            "amount": read_amount,
            "payee": _read_payee,
            "category": lambda text: _read_category(text, form["direction"]),
            "note": lambda text: read_text(text, 200),
        },
    )
    if reconciled:
        confirmed = {
            "direction": reconciled.direction,
            "date": reconciled.date,
            "amount": reconciled.amount_cents,
        }
        for field, saved in confirmed.items():
            if field in values and values[field] != saved:
                errors[field] = UNTICK_FIRST
    if errors:
        raise InvalidMovement(errors)

    values["amount_cents"] = values.pop("amount")
    return NewMovement(**values)
