"""The data file: its tables, and how a file from an older version is brought up to date."""

from datetime import date
from pathlib import Path

from sqlalchemy import BigInteger, Engine, event, text
from sqlalchemy.pool import StaticPool
from sqlmodel import Field, SQLModel, create_engine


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
    # The default is in the database too, as in _update_old_tables, so both ways give equal tables.
    reconciled: bool = Field(default=False, sa_column_kwargs={"server_default": text("0")})
    # Both halves of a transfer have the same number here: the id of the half added first.
    transfer_id: int | None = None


def open_database(db_path: Path | None) -> Engine:
    """Without a path, data lives in memory and is lost when the app stops."""
    if db_path is None:
        engine = create_engine(
            "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
        )
    else:
        db_path.parent.mkdir(parents=True, exist_ok=True)
        engine = create_engine(f"sqlite:///{db_path}")
    event.listen(engine, "connect", _turn_on_foreign_keys)
    # Adds the tables that are missing and leaves the others as they are.
    SQLModel.metadata.create_all(engine)
    _update_old_tables(engine)
    return engine


# What each version added to the movement table, oldest first.
ADDED_COLUMNS = {
    "reconciled": "BOOLEAN DEFAULT 0 NOT NULL",
    "transfer_id": "INTEGER",
}


def _turn_on_foreign_keys(connection, _record) -> None:
    """SQLite ignores foreign keys unless each connection asks for them."""
    connection.execute("PRAGMA foreign_keys = ON")


def _update_old_tables(engine: Engine) -> None:
    """Add what a data file from an older version lacks. Any crash leaves the file as it was."""
    with engine.connect() as connection:
        connection.exec_driver_sql("BEGIN IMMEDIATE")
        columns = connection.exec_driver_sql("PRAGMA table_info(movement)").all()
        existing = {column.name for column in columns}
        for name, definition in ADDED_COLUMNS.items():
            if name not in existing:
                connection.exec_driver_sql(f"ALTER TABLE movement ADD COLUMN {name} {definition}")
        connection.commit()
