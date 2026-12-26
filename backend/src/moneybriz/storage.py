"""Save and load accounts in a SQLite file."""

from dataclasses import asdict
from datetime import date
from pathlib import Path

from sqlalchemy import BigInteger
from sqlalchemy.exc import IntegrityError
from sqlalchemy.pool import StaticPool
from sqlmodel import Field, Session, SQLModel, create_engine, select

from moneybriz.accounts import NICKNAME_TAKEN, InvalidAccount, NewAccount, nickname_key


class Account(SQLModel, table=True):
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

    def used_nicknames(self) -> set[str]:
        with Session(self.engine) as session:
            return set(session.exec(select(Account.nickname_key)))

    def add(self, new: NewAccount) -> Account:
        account = Account(**asdict(new), nickname_key=nickname_key(new.nickname))
        with Session(self.engine) as session:
            session.add(account)
            try:
                session.commit()
            except IntegrityError:
                raise InvalidAccount({"nickname": NICKNAME_TAKEN}) from None
            session.refresh(account)
            return account
