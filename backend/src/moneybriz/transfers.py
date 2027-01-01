"""Transfer rules. No web or database code here, so they can be tested and reused alone."""

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import date
from typing import Protocol

from moneybriz.accounts import read_fields, sort_key
from moneybriz.movements import Direction, InvalidMovement, read_amount, read_date, read_text

TRANSFER = "Transfer"  # Shown as the category. It isn't in the list, so nobody can choose it.


class Party(Protocol):
    """What a transfer needs to know about an account."""

    id: int
    nickname: str
    currency: str
    opening_date: date


@dataclass(frozen=True)
class NewTransfer:
    from_account: int
    to_account: int
    date: date
    amount_cents: int  # Always more than zero.
    note: str


@dataclass(frozen=True)
class SavedTransfer:
    """A transfer being edited, and the nicknames of the accounts where it is reconciled."""

    details: NewTransfer
    reconciled_in: list[str]


@dataclass(frozen=True)
class OtherSide:
    """What the list of one account shows about the other account of a transfer."""

    account_id: int
    nickname: str
    reconciled: bool


def describe(direction: str, other: OtherSide) -> str:
    """Shown in place of a payee."""
    return f"{'To' if direction == Direction.money_out else 'From'} {other.nickname}"


def same_currency[P: Party](account: Party, accounts: Iterable[P]) -> list[P]:
    """The accounts that can share a transfer with this one, itself included, in name order."""
    same = [other for other in accounts if other.currency == account.currency]
    return sorted(same, key=lambda other: sort_key(other.nickname))


def _read_account(text: str, accounts: Mapping[str, Party]) -> Party:
    if not text:
        raise ValueError("Choose an account.")
    if text not in accounts:
        raise ValueError("This account no longer exists.")
    return accounts[text]


def _check_pair(page_account: Party, from_account: Party, to_account: Party) -> dict[str, str]:
    """One message if these two accounts can't share a transfer recorded in this page."""
    if from_account.id == to_account.id:
        return {"to_account": "Choose two different accounts."}
    if page_account.id not in (from_account.id, to_account.id):
        return {"from_account": f"From or To must be {page_account.nickname}."}
    if from_account.currency != to_account.currency:
        other = "to_account" if from_account.id == page_account.id else "from_account"
        return {other: "Both accounts must have the same currency."}
    return {}


def read_transfer(
    form: dict[str, str],
    today: date,
    page_account: Party,
    accounts: Iterable[Party],
    saved: SavedTransfer | None = None,
) -> NewTransfer:
    """Check every field and return the transfer, or raise InvalidMovement with all the errors.

    When editing, pass the saved transfer: what a bank confirmed can't change.
    """
    by_id = {str(account.id): account for account in accounts}
    # The account that opened last decides the first date allowed.
    chosen = [by_id[form[side]] for side in ("from_account", "to_account") if form[side] in by_id]
    last_opened = max([page_account, *chosen], key=lambda account: account.opening_date)
    values, errors = read_fields(
        form,
        {
            "from_account": lambda text: _read_account(text, by_id),
            "to_account": lambda text: _read_account(text, by_id),
            "date": lambda text: read_date(
                text, today, last_opened.opening_date, f" of {last_opened.nickname}"
            ),
            "amount": read_amount,
            "note": lambda text: read_text(text, 200),
        },
    )
    if "from_account" in values and "to_account" in values:
        errors |= _check_pair(page_account, values["from_account"], values["to_account"])
        values |= {side: values[side].id for side in ("from_account", "to_account")}
    if saved and saved.reconciled_in:
        confirmed = {
            "from_account": saved.details.from_account,
            "to_account": saved.details.to_account,
            "date": saved.details.date,
            "amount": saved.details.amount_cents,
        }
        untick = f"Untick Reconciled in {' and '.join(saved.reconciled_in)} to change this."
        for field, before in confirmed.items():
            if field in values and values[field] != before:
                errors[field] = untick
    if errors:
        raise InvalidMovement(errors)

    values["amount_cents"] = values.pop("amount")
    return NewTransfer(**values)
