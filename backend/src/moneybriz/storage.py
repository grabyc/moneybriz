"""Save and load accounts and their movements."""

from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import asdict
from datetime import date
from pathlib import Path

from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select

from moneybriz.accounts import NICKNAME_TAKEN, InUse, InvalidAccount, NewAccount, nickname_key
from moneybriz.database import Account, Movement, open_database
from moneybriz.movements import Direction, NewMovement
from moneybriz.transfers import TRANSFER, NewTransfer, OtherSide, SavedTransfer


class AccountGone(Exception):
    """The account was deleted, maybe in another tab."""


class MovementGone(Exception):
    """The movement was deleted, maybe in another tab."""


class MovementReconciled(Exception):
    """The movement can't be deleted until its mark is removed.

    For a transfer, it has the nicknames of the accounts where it is marked.
    """

    def __init__(self, reconciled_in: list[str]):
        super().__init__(reconciled_in)
        self.reconciled_in = reconciled_in


class WrongKind(Exception):
    """A transfer was edited as a normal movement, or the other way round."""


class AccountHasMovements(Exception):
    """The account can't be deleted until its movements are."""

    def __init__(self, count: int):
        super().__init__(count)
        self.count = count


class AccountStore:
    def __init__(self, db_path: Path | None = None):
        """Without a path, data lives in memory and is lost when the app stops."""
        self.engine = open_database(db_path)

    def all(self) -> list[Account]:
        with Session(self.engine) as session:
            return _accounts(session)

    def get(self, account_id: int) -> Account:
        with Session(self.engine) as session:
            return _get_account(session, account_id)

    def movements(self, account_id: int | None = None) -> list[Movement]:
        """The movements of one account, or of all of them, in the order they were added."""
        with Session(self.engine) as session:
            return _movements(session, account_id)

    def page(self, account_id: int) -> tuple[Account, list[Movement], dict[int, OtherSide]]:
        """One account, its movements, and the other side of each transfer, by transfer_id."""
        with Session(self.engine) as session:
            # All from the same moment, even if another tab saves in between.
            session.connection().exec_driver_sql("BEGIN")
            return (
                _get_account(session, account_id),
                _movements(session, account_id),
                _other_sides(session, account_id),
            )

    def other_side(self, movement: Movement) -> OtherSide | None:
        """The other side of a transfer, or None if the movement isn't one."""
        if movement.transfer_id is None:
            return None
        with Session(self.engine) as session:
            return _other_sides(session, movement.account_id).get(movement.transfer_id)

    def used_nicknames(self, except_id: int | None = None) -> set[str]:
        """The nicknames in use. An account being edited doesn't clash with itself."""
        return {account.nickname_key for account in self.all() if account.id != except_id}

    def add(self, new: NewAccount) -> Account:
        with Session(self.engine) as session:
            return self._save(session, Account(**_columns(new)))

    # The next methods receive the check as a function. They call it with the data reserved, so
    # nothing can change between the check and the save.

    def update(self, account_id: int, check: Callable[[InUse | None], NewAccount]) -> Account:
        with self._reserved() as session:
            account = _get_account(session, account_id)
            movements = _movements(session, account_id)
            in_use = None
            if movements:
                first = min(movement.date for movement in movements)
                in_use = InUse(account.type, account.currency, first)
            account.sqlmodel_update(_columns(check(in_use)))
            return self._save(session, account)

    def delete(self, account_id: int) -> None:
        """Deleting an account that is already gone is not an error."""
        with self._reserved() as session:
            account = session.get(Account, account_id)
            if account is None:
                return
            if movements := _movements(session, account_id):
                raise AccountHasMovements(len(movements))
            session.delete(account)
            session.commit()

    def add_movement(self, account_id: int, check: Callable[[date], NewMovement]) -> Movement:
        with self._reserved() as session:
            account = _get_account(session, account_id)
            new = check(account.opening_date)
            return _save_movement(session, Movement(account_id=account_id, **asdict(new)))

    def update_movement(
        self,
        movement_id: int,
        check: Callable[[date, Movement | None], NewMovement],
        convert: bool = False,
    ) -> Movement:
        """The check also receives the saved movement if it is reconciled.

        With convert, a transfer becomes a normal movement and its other half is deleted.
        """
        with self._reserved() as session:
            movement = _get_movement(session, movement_id)
            if (movement.transfer_id is not None) != convert:
                raise WrongKind
            if convert:
                _delete_other_half(session, movement)
                movement.transfer_id = None
            opening_date = _get_account(session, movement.account_id).opening_date
            new = check(opening_date, movement if movement.reconciled else None)
            movement.sqlmodel_update(asdict(new))
            return _save_movement(session, movement)

    def add_transfer(
        self, account_id: int, check: Callable[[Account, list[Account]], NewTransfer]
    ) -> Movement:
        """Save both halves. Returns the one in this account."""
        with self._reserved() as session:
            new = check(_get_account(session, account_id), _accounts(session))
            half, other = (Movement(payee="", category=TRANSFER) for _ in range(2))
            half.account_id = account_id
            _fill_in(half, other, new)
            return _save_both(session, half, other)

    def update_transfer(
        self,
        movement_id: int,
        check: Callable[[Account, list[Account], SavedTransfer | None], NewTransfer],
        convert: bool = False,
    ) -> Movement:
        """Change both halves, from either one. Its account stays, the other one can change.

        With convert, a normal movement becomes one half of a new transfer.
        """
        with self._reserved() as session:
            half = _get_movement(session, movement_id)
            if (half.transfer_id is None) != convert:
                raise WrongKind
            if convert:
                if half.reconciled:
                    raise MovementReconciled([])
                other, saved = Movement(category=TRANSFER, payee=""), None
                half.category, half.payee = TRANSFER, ""
            else:
                other = _other_half(session, half)
                saved = _saved(session, half, other)
            account = _get_account(session, half.account_id)
            _fill_in(half, other, check(account, _accounts(session), saved))
            return _save_both(session, half, other)

    def set_reconciled(
        self, movement_id: int, reconciled: bool, check: Callable[[date], None]
    ) -> Movement:
        with self._reserved() as session:
            movement = _get_movement(session, movement_id)
            check(movement.date)
            movement.reconciled = reconciled
            return _save_movement(session, movement)

    def delete_movement(self, movement_id: int) -> None:
        """Delete a movement, or both halves of a transfer. Already gone is not an error."""
        with self._reserved() as session:
            movement = session.get(Movement, movement_id)
            if movement is None:
                return
            if movement.transfer_id is not None:
                _delete_other_half(session, movement)
            elif movement.reconciled:
                raise MovementReconciled([])
            session.delete(movement)
            session.commit()

    @contextmanager
    def _reserved(self) -> Iterator[Session]:
        """Let nobody else write until this session is saved or closed."""
        with Session(self.engine) as session:
            session.connection().exec_driver_sql("BEGIN IMMEDIATE")
            yield session

    def _save(self, session: Session, account: Account) -> Account:
        session.add(account)
        try:
            session.commit()
        except IntegrityError:
            raise InvalidAccount({"nickname": NICKNAME_TAKEN}) from None
        session.refresh(account)
        return account


def _accounts(session: Session) -> list[Account]:
    return list(session.exec(select(Account).order_by(Account.id)))


def _get_account(session: Session, account_id: int) -> Account:
    account = session.get(Account, account_id)
    if account is None:
        raise AccountGone
    return account


def _get_movement(session: Session, movement_id: int) -> Movement:
    movement = session.get(Movement, movement_id)
    if movement is None:
        raise MovementGone
    return movement


def _movements(session: Session, account_id: int | None) -> list[Movement]:
    query = select(Movement).order_by(Movement.id)
    if account_id is not None:
        query = query.where(Movement.account_id == account_id)
    return list(session.exec(query))


def _other_half(session: Session, half: Movement) -> Movement:
    return session.exec(
        select(Movement).where(Movement.transfer_id == half.transfer_id, Movement.id != half.id)
    ).one()


def _other_sides(session: Session, account_id: int) -> dict[int, OtherSide]:
    """What to show about the other account of each transfer, by transfer_id."""
    transfers = select(Movement.transfer_id).where(Movement.account_id == account_id)
    rows = session.exec(
        select(Movement, Account.nickname)
        .join(Account)
        .where(Movement.transfer_id.in_(transfers), Movement.account_id != account_id)
    )
    return {
        half.transfer_id: OtherSide(half.account_id, nickname, half.reconciled)
        for half, nickname in rows
    }


def _out_and_in(half: Movement, other: Movement) -> tuple[Movement, Movement]:
    return (half, other) if half.direction == Direction.money_out else (other, half)


def _saved(session: Session, half: Movement, other: Movement) -> SavedTransfer:
    """Both halves as the one transfer they are."""
    out, into = _out_and_in(half, other)
    return SavedTransfer(
        NewTransfer(out.account_id, into.account_id, out.date, out.amount_cents, out.note),
        [_get_account(session, h.account_id).nickname for h in (out, into) if h.reconciled],
    )


def _fill_in(half: Movement, other: Movement, new: NewTransfer) -> None:
    """Write a transfer into its two halves, always together, so they can't disagree."""
    goes_out = new.from_account == half.account_id
    half.direction, other.direction = (
        (Direction.money_out, Direction.money_in)
        if goes_out
        else (Direction.money_in, Direction.money_out)
    )
    other.account_id = new.to_account if goes_out else new.from_account
    for each in (half, other):
        each.date, each.amount_cents, each.note = new.date, new.amount_cents, new.note


def _delete_other_half(session: Session, half: Movement) -> None:
    """Refused while either half is reconciled."""
    other = _other_half(session, half)
    if reconciled_in := _saved(session, half, other).reconciled_in:
        raise MovementReconciled(reconciled_in)
    session.delete(other)


def _save_both(session: Session, half: Movement, other: Movement) -> Movement:
    """Save both halves together. Returns the first one."""
    session.add(half)
    session.flush()  # Gives a new half its id, without finishing the save.
    if half.transfer_id is None:
        half.transfer_id = other.transfer_id = half.id
    session.add(other)
    return _save_movement(session, half)


def _save_movement(session: Session, movement: Movement) -> Movement:
    session.add(movement)
    session.commit()
    session.refresh(movement)
    return movement


def _columns(new: NewAccount) -> dict:
    return {**asdict(new), "nickname_key": nickname_key(new.nickname)}
