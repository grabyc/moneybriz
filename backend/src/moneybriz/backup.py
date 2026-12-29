"""Copies of the data file: one per day when the app starts, and one before each restore."""

import fcntl
import os
import shutil
import sqlite3
from collections.abc import Iterator
from contextlib import closing, contextmanager
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path

DATA_FILE = "moneybriz.db"
KEEP = 5
SAVED_AT = "%Y-%m-%dT%H-%M-%S-%f"


class AlreadyRunning(Exception):
    """The app is using this data."""


class BackupError(Exception):
    """A copy could not be made. The message is written for the user."""


@dataclass(frozen=True)
class Copy:
    path: Path
    label: str
    accounts: int | None  # None means the copy is damaged.


@contextmanager
def lock(folder: Path) -> Iterator[None]:
    """Reserve the data for one program. The system releases it even after a crash."""
    folder.mkdir(parents=True, exist_ok=True)
    with open(folder / "moneybriz.lock", "w") as file:
        try:
            fcntl.flock(file, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise AlreadyRunning from None
        yield


def back_up(folder: Path, today: date) -> None:
    """Make today's copy, unless there is one already or nothing changed since the newest."""
    data_file = folder / DATA_FILE
    if not data_file.exists():
        return
    if _count_accounts(data_file) is None:
        raise BackupError("The data file is damaged.")

    target = _daily(folder) / f"{today.isoformat()}.db"
    try:
        newest = _newest_first(_daily(folder))
        if target.exists() or (newest and _same_content(newest[0], data_file)):
            return
        _copy(data_file, target)
        _keep_newest(target.parent)
    except (OSError, sqlite3.Error) as error:
        raise BackupError(f"The daily copy could not be made: {error}.") from error


def copies(folder: Path) -> list[Copy]:
    """Every copy that can be listed, newest first."""
    paths = [*_newest_first(_daily(folder)), *_newest_first(_before_restore(folder))]
    paths.sort(key=_made_at, reverse=True)
    return [Copy(path, _label(path), _count_accounts(path)) for path in paths]


def restore(folder: Path, copy: Copy, now: datetime) -> None:
    """Save the current data, then replace it with the copy."""
    data_file = folder / DATA_FILE
    try:
        if data_file.exists():
            saved = _before_restore(folder) / f"{now.strftime(SAVED_AT)}.db"
            if _count_accounts(data_file) is None:
                saved.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(data_file, saved)
            else:
                _copy(data_file, saved)
        # Left over from a crash, it belongs to the old data and would damage the new.
        Path(f"{data_file}-journal").unlink(missing_ok=True)
        _copy(copy.path, data_file)
        _keep_newest(_before_restore(folder))
    except (OSError, sqlite3.Error) as error:
        raise BackupError(f"The copy could not be restored: {error}.") from error


def _daily(folder: Path) -> Path:
    return folder / "backups"


def _before_restore(folder: Path) -> Path:
    return folder / "backups" / "before-restore"


def _newest_first(folder: Path) -> list[Path]:
    return sorted(folder.glob("*.db"), reverse=True)


def _keep_newest(folder: Path) -> None:
    for old in _newest_first(folder)[KEEP:]:
        old.unlink()


def _made_at(path: Path) -> datetime:
    if path.parent.name == "before-restore":
        return datetime.strptime(path.stem, SAVED_AT)
    # A daily copy has only the day in its name. The time comes from the file itself.
    time = datetime.fromtimestamp(path.stat().st_mtime).time()
    return datetime.combine(date.fromisoformat(path.stem), time)


def _label(path: Path) -> str:
    reason = "before a restore" if path.parent.name == "before-restore" else "when the app started"
    return f"{_made_at(path):%d/%m/%Y %H:%M}, saved {reason}"


def _open(path: Path) -> sqlite3.Connection:
    # mode=rw: unlike the default, it never creates a missing file.
    return sqlite3.connect(f"{path.resolve().as_uri()}?mode=rw", uri=True)


def _count_accounts(path: Path) -> int | None:
    """The number of accounts, or None if the file is damaged or holds something else."""
    try:
        with closing(_open(path)) as database:
            if database.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
                return None
            return database.execute("SELECT count(*) FROM account").fetchone()[0]
    except sqlite3.DatabaseError:
        return None


def _same_content(one: Path, other: Path) -> bool:
    if _count_accounts(one) is None:
        return False
    with closing(_open(one)) as first, closing(_open(other)) as second:
        return list(first.iterdump()) == list(second.iterdump())


def _copy(source: Path, target: Path) -> None:
    """Copy under another name and rename at the end, so a half-made copy never counts."""
    target.parent.mkdir(parents=True, exist_ok=True)
    partial = Path(f"{target}.partial")
    partial.unlink(missing_ok=True)
    try:
        with closing(_open(source)) as original, closing(sqlite3.connect(partial)) as copy:
            original.backup(copy)
        if _count_accounts(partial) is None:
            raise OSError("the new copy is not readable")
        os.replace(partial, target)
    finally:
        partial.unlink(missing_ok=True)
