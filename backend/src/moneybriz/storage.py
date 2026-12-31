"""Save and load accounts and their movements in a SQLite file."""

from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import asdict
from datetime import date
from pathlib import Path

from sqlalchemy import BigInteger, event
from sqlalchemy.exc import IntegrityError
from sqlalchemy.pool import StaticPool
from sqlmodel import Field, Session, SQLModel, create_engine, select

from moneybriz.accounts import NICKNAME_TAKEN, InUse, InvalidAccount, NewAccount, nickname_key
from moneybriz.movements import NewMovement


class AccountGone(Exception):
    """The account was deleted, maybe in another tab."""


class MovementGone(Exception):
    """The movement was deleted, maybe in another tab."""


class AccountHasMovements(Exception):
    """The account can't be deleted until its movements are."""

    def __init__(self, count: int):
        super().__init__(count)
        self.count = count


class Account(SQLModel, table=True):
    # Never give a deleted account's id to a new one, so an old tab can't change the wrong account.
    __table_args__ = {"sqlite_autoincrement": True}

    id: int | None = Field(default=None, primary_key=True)
    nickname: str
    # Lets the database refuse duplicates, even if two arrive at the same moment.
    nickname_key: str = Field(unique=True)
    type: str
    currency: str
    opening_balance_cents: int = Field(sa_type=BigInteger)
    opening_date: date


class Movement(SQLModel, table=True):
    # Ids are never reused, for the same reason. A higher id also means it was added later.
    __table_args__ = {"sqlite_autoincrement": True}

    id: int | None = Field(default=None, primary_key=True)
    # With foreign keys on, the database refuses to delete an account that has movements.
    account_id: int = Field(foreign_key="account.id", index=True)
    direction: str
    date: date
    amount_cents: int = Field(sa_type=BigInteger)
    payee: str
    category: str
    note: str


class AccountStore:
    def __init__(self, db_path: Path | None = None):
        """Without a path, data lives in memory and is lost when the app stops."""
        if db_path is None:
            self.engine = create_engine(
                "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
            )
        else:
            db_path.parent.mkdir(parents=True, exist_ok=True)
            self.engine = create_engine(f"sqlite:///{db_path}")
        event.listen(self.engine, "connect", _turn_on_foreign_keys)
        # Adds the tables that are missing and leaves the others as they are.
        SQLModel.metadata.create_all(self.engine)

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

    def update_movement(self, movement_id: int, check: Callable[[date], NewMovement]) -> Movement:
        with self._reserved() as session:
            movement = session.get(Movement, movement_id)
            if movement is None:
                raise MovementGone
            new = check(_get_account(session, movement.account_id).opening_date)
            movement.sqlmodel_update(asdict(new))
            return _save_movement(session, movement)

    def delete_movement(self, movement_id: int) -> None:
        """Deleting a movement that is already gone is not an error."""
        with Session(self.engine) as session:
            movement = session.get(Movement, movement_id)
            if movement is not None:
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


def _turn_on_foreign_keys(connection, _record) -> None:
    """SQLite ignores foreign keys unless each connection asks for them."""
    connection.execute("PRAGMA foreign_keys = ON")


def _get_account(session: Session, account_id: int) -> Account:
    account = session.get(Account, account_id)
    if account is None:
        raise AccountGone
    return account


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
