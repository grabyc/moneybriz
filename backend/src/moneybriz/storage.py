"""Save and load accounts in a SQLite file."""

from dataclasses import asdict
from datetime import date
from pathlib import Path

from sqlalchemy import BigInteger
from sqlalchemy.exc import IntegrityError
from sqlalchemy.pool import StaticPool
from sqlmodel import Field, Session, SQLModel, create_engine, select

from moneybriz.accounts import NICKNAME_TAKEN, InvalidAccount, NewAccount, nickname_key


class AccountGone(Exception):
    """The account was deleted, maybe in another tab."""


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
        SQLModel.metadata.create_all(self.engine)

    def all(self) -> list[Account]:
        with Session(self.engine) as session:
            return list(session.exec(select(Account).order_by(Account.id)))

    def used_nicknames(self, except_id: int | None = None) -> set[str]:
        """The nicknames in use. An account being edited doesn't clash with itself."""
        return {account.nickname_key for account in self.all() if account.id != except_id}

    def check_exists(self, account_id: int) -> None:
        with Session(self.engine) as session:
            self._get(session, account_id)

    def add(self, new: NewAccount) -> Account:
        with Session(self.engine) as session:
            return self._save(session, Account(**_columns(new)))

    def update(self, account_id: int, new: NewAccount) -> Account:
        with Session(self.engine) as session:
            account = self._get(session, account_id)
            account.sqlmodel_update(_columns(new))
            return self._save(session, account)

    def delete(self, account_id: int) -> None:
        """Deleting an account that is already gone is not an error."""
        with Session(self.engine) as session:
            account = session.get(Account, account_id)
            if account is not None:
                session.delete(account)
                session.commit()

    def _get(self, session: Session, account_id: int) -> Account:
        account = session.get(Account, account_id)
        if account is None:
            raise AccountGone
        return account

    def _save(self, session: Session, account: Account) -> Account:
        session.add(account)
        try:
            session.commit()
        except IntegrityError:
            raise InvalidAccount({"nickname": NICKNAME_TAKEN}) from None
        session.refresh(account)
        return account


def _columns(new: NewAccount) -> dict:
    return {**asdict(new), "nickname_key": nickname_key(new.nickname)}
