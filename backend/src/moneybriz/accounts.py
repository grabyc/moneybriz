"""Account rules. No web or database code here, so they can be tested and reused alone."""

import unicodedata
from collections import defaultdict
from collections.abc import Callable, Iterable, Set
from dataclasses import dataclass
from datetime import date, datetime
from enum import StrEnum

from moneybriz.money import format_amount, parse_amount

# Typed and shown the same way on every computer: 28/12/2026.
DATE_FORMAT = "%d/%m/%Y"

NICKNAME_TAKEN = "This nickname is already used."


class AccountType(StrEnum):
    savings = "savings"
    credit_card = "credit_card"


class Currency(StrEnum):
    ARS = "ARS"
    USD = "USD"


@dataclass(frozen=True)
class NewAccount:
    nickname: str
    type: AccountType
    currency: Currency
    opening_balance_cents: int
    opening_date: date


@dataclass(frozen=True)
class InUse:
    """What an account can no longer change, because it has movements."""

    type: str
    currency: str
    first_movement: date


class InvalidAccount(Exception):
    """Holds one message per wrong field."""

    def __init__(self, errors: dict[str, str]):
        super().__init__(errors)
        self.errors = errors


def nickname_key(nickname: str) -> str:
    """Two nicknames with the same key count as the same. Accents matter, capitals don't."""
    return unicodedata.normalize("NFC", nickname.strip().casefold())


def sort_key(nickname: str) -> str:
    """Order names as people expect: Álamo before banco. Neither capitals nor accents matter."""
    letters = unicodedata.normalize("NFD", nickname.casefold())
    return "".join(letter for letter in letters if not unicodedata.combining(letter))


def is_debt(type: str, cents: int) -> bool:
    """A card balance is money owed, so its sign means the opposite of a savings balance."""
    return cents > 0 if type == AccountType.credit_card else cents < 0


def display_balance(type: str, cents: int) -> str:
    """Money owed gets a minus sign, so it is clear without colour. A card's sign is reversed."""
    amount = format_amount(cents)
    return f"-{amount}" if is_debt(type, cents) else amount


def balance_meaning(type: str, cents: int) -> str:
    """The words screen readers announce. Zero needs none."""
    if cents == 0:
        return ""
    if type == AccountType.credit_card:
        return "owed" if is_debt(type, cents) else "in your favor"
    return "overdrawn" if is_debt(type, cents) else "available"


def net_total(balances: Iterable[tuple[str, int]]) -> int:
    """What is left after paying every card, from (type, cents) pairs of one currency.

    The result reads like a savings balance: below zero means money owed.
    """
    return sum(-cents if type == AccountType.credit_card else cents for type, cents in balances)


def net_totals(balances: Iterable[tuple[str, str, int]]) -> dict[str, int]:
    """One net total for each currency, from (currency, type, cents). Currencies never mix."""
    by_currency = defaultdict(list)
    for currency, type, cents in balances:
        by_currency[currency].append((type, cents))
    return {currency: net_total(by_currency[currency]) for currency in sorted(by_currency)}


def parse_date(text: str) -> date:
    """Read a date such as 28/12/2026, or raise ValueError with a message."""
    try:
        return datetime.strptime(text.strip(), DATE_FORMAT).date()
    except ValueError:
        raise ValueError("Enter a date such as 28/12/2026.") from None


def read_fields(
    form: dict[str, str], readers: dict[str, Callable[[str], object]]
) -> tuple[dict, dict[str, str]]:
    """Read every field. Returns the values, and one message for each field that is wrong."""
    values, errors = {}, {}
    for field, read in readers.items():
        try:
            values[field] = read(form[field])
        except ValueError as error:
            errors[field] = str(error)
    return values, errors


def _read_nickname(text: str, used_nicknames: Set[str]) -> str:
    nickname = text.strip()
    if not nickname:
        raise ValueError("Enter a nickname.")
    if len(nickname) > 40:
        raise ValueError("Use at most 40 characters.")
    if sum(character.isdigit() for character in nickname) >= 8:
        raise ValueError("Use a nickname, not an account or card number.")
    if nickname_key(nickname) in used_nicknames:
        raise ValueError(NICKNAME_TAKEN)
    return nickname


def _read_type(text: str, in_use: InUse | None) -> AccountType:
    if text not in list(AccountType):
        raise ValueError("Choose Savings or Credit card.")
    if in_use and text != in_use.type:
        raise ValueError("The type can't change once the account has movements.")
    return AccountType(text)


def _read_currency(text: str, in_use: InUse | None) -> Currency:
    if text not in list(Currency):
        raise ValueError("Choose ARS or USD.")
    if in_use and text != in_use.currency:
        raise ValueError("The currency can't change once the account has movements.")
    return Currency(text)


def _read_balance(text: str) -> int:
    if not text.strip():
        raise ValueError("Enter the opening balance.")
    return parse_amount(text)


def _read_opening_date(text: str, today: date, in_use: InUse | None) -> date:
    day = parse_date(text)
    if day > today:
        raise ValueError("The date can't be in the future.")
    if in_use and day >= in_use.first_movement:
        first = in_use.first_movement.strftime(DATE_FORMAT)
        raise ValueError(f"Enter a date before the first movement, {first}.")
    return day


def read_account(
    form: dict[str, str], today: date, used_nicknames: Set[str], in_use: InUse | None = None
) -> NewAccount:
    """Check every field and return the account, or raise InvalidAccount with all the errors."""
    values, errors = read_fields(
        form,
        {
            "nickname": lambda text: _read_nickname(text, used_nicknames),
            "type": lambda text: _read_type(text, in_use),
            "currency": lambda text: _read_currency(text, in_use),
            "opening_balance": _read_balance,
            "opening_date": lambda text: _read_opening_date(text, today, in_use),
        },
    )
    if errors:
        raise InvalidAccount(errors)

    values["opening_balance_cents"] = values.pop("opening_balance")
    return NewAccount(**values)
