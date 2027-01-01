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
from moneybriz.movements import NewMovement


class AccountGone(Exception):
    """The account was deleted, maybe in another tab."""


class MovementGone(Exception):
    """The movement was deleted, maybe in another tab."""


class MovementReconciled(Exception):
    """The movement can't be deleted until its mark is removed."""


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
            return list(session.exec(select(Account).order_by(Account.id)))

    def get(self, account_id: int) -> Account:
        with Session(self.engine) as session:
            return _get_account(session, account_id)

    def movements(self, account_id: int | None = None) -> list[Movement]:
        """The movements of one account, or of all of them, in the order they were added."""
        with Session(self.engine) as session:
            return _movements(session, account_id)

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
        self, movement_id: int, check: Callable[[date, Movement | None], NewMovement]
    ) -> Movement:
        """The check also receives the saved movement if it is reconciled."""
        with self._reserved() as session:
            movement = _get_movement(session, movement_id)
            opening_date = _get_account(session, movement.account_id).opening_date
            new = check(opening_date, movement if movement.reconciled else None)
            movement.sqlmodel_update(asdict(new))
            return _save_movement(session, movement)

    def set_reconciled(
        self, movement_id: int, reconciled: bool, check: Callable[[date], None]
    ) -> Movement:
        with self._reserved() as session:
            movement = _get_movement(session, movement_id)
            check(movement.date)
            movement.reconciled = reconciled
            return _save_movement(session, movement)

    def delete_movement(self, movement_id: int) -> None:
        """Deleting a movement that is already gone is not an error."""
        with self._reserved() as session:
            movement = session.get(Movement, movement_id)
            if movement is None:
                return
            if movement.reconciled:
                raise MovementReconciled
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


def _save_movement(session: Session, movement: Movement) -> Movement:
    session.add(movement)
    session.commit()
    session.refresh(movement)
    return movement


def _columns(new: NewAccount) -> dict:
    return {**asdict(new), "nickname_key": nickname_key(new.nickname)}
