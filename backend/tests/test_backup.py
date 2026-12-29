"""Spec 001b: copies made when the app starts."""

import os
import sqlite3
import subprocess
from datetime import date
from pathlib import Path

import pytest
import uvicorn

from moneybriz import __main__ as entry
from moneybriz.accounts import AccountType, Currency, NewAccount
from moneybriz.backup import AlreadyRunning, BackupError, back_up, lock
from moneybriz.storage import AccountStore

REPO = Path(__file__).parents[2]


def december(day: int) -> date:
    return date(2026, 12, day)


def add(folder: Path, nickname: str) -> None:
    new = NewAccount(nickname, AccountType.savings, Currency.ARS, 15000050, december(1))
    AccountStore(folder / "moneybriz.db").add(new)


def nicknames(path: Path) -> list[str]:
    return [account.nickname for account in AccountStore(path).all()]


def saved(folder: Path) -> dict[str, list[str]]:
    """Every file in the backup folder, with the accounts it holds."""
    return {path.name: nicknames(path) for path in sorted((folder / "backups").glob("*"))}


@pytest.fixture
def folder(temporary_data_folder: Path) -> Path:
    temporary_data_folder.mkdir()
    return temporary_data_folder


@pytest.fixture
def started(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> list:
    """Holds one item per time the web server was started."""
    starts = []
    monkeypatch.setattr(uvicorn, "run", lambda app, **options: starts.append(app))
    monkeypatch.setattr(entry, "DIST_DIR", tmp_path)
    return starts


def test_example_1_first_start_makes_no_copy(folder: Path, started: list):
    entry.main()

    assert len(started) == 1
    assert not (folder / "backups").exists()


def test_the_app_makes_a_copy_when_it_starts(folder: Path, started: list):
    add(folder, "Main bank")
    entry.main()

    assert len(started) == 1
    assert list(saved(folder).values()) == [["Main bank"]]


def test_examples_2_to_5_one_copy_per_day_with_changes(folder: Path):
    add(folder, "Main bank")
    back_up(folder, december(29))
    assert saved(folder) == {"2026-12-29.db": ["Main bank"]}

    add(folder, "Visa")
    back_up(folder, december(29))
    assert saved(folder) == {"2026-12-29.db": ["Main bank"]}

    both = {"2026-12-29.db": ["Main bank"], "2026-12-30.db": ["Main bank", "Visa"]}
    back_up(folder, december(30))
    assert saved(folder) == both

    back_up(folder, december(31))
    assert saved(folder) == both


def test_example_6_keeps_the_five_newest(folder: Path):
    for day in range(25, 31):
        add(folder, f"Account {day}")
        back_up(folder, december(day))

    assert list(saved(folder)) == [f"2026-12-{day}.db" for day in range(26, 31)]


def damaged_page(path: Path) -> None:
    """Keep the header, so only a real check notices the damage."""
    content = bytearray(path.read_bytes())
    content[4096:] = b"\xff" * (len(content) - 4096)
    path.write_bytes(content)


@pytest.mark.parametrize(
    "damage",
    [
        pytest.param(lambda path: path.write_text("not a database " * 500), id="other content"),
        pytest.param(lambda path: path.write_bytes(b""), id="empty"),
        pytest.param(damaged_page, id="damaged inside"),
        pytest.param(
            lambda path: sqlite3.connect(path).execute("DROP TABLE account"), id="no accounts table"
        ),
    ],
)
def test_example_10_a_damaged_file_stops_the_start(folder: Path, started: list, damage):
    add(folder, "Main bank")
    back_up(folder, december(28))
    data_file = folder / "moneybriz.db"
    damage(data_file)
    before = data_file.read_bytes()

    with pytest.raises(SystemExit) as stop:
        entry.main()

    assert "damaged" in str(stop.value)
    assert "./restore.sh" in str(stop.value)
    assert started == []
    assert data_file.read_bytes() == before
    assert saved(folder) == {"2026-12-28.db": ["Main bank"]}


def test_example_11_no_start_when_the_copy_cannot_be_written(folder: Path, started: list):
    add(folder, "Main bank")
    (folder / "backups").write_text("a file where the folder should be")

    with pytest.raises(SystemExit) as stop:
        entry.main()

    assert "could not be made" in str(stop.value)
    assert started == []


def test_example_11_a_half_made_copy_is_removed(folder: Path, monkeypatch: pytest.MonkeyPatch):
    for day in range(25, 30):
        add(folder, f"Account {day}")
        back_up(folder, december(day))
    before = saved(folder)
    add(folder, "New")

    def disk_full(*_):
        raise OSError("No space left on device")

    monkeypatch.setattr(os, "replace", disk_full)
    with pytest.raises(BackupError, match="No space left"):
        back_up(folder, december(30))

    assert saved(folder) == before


def test_a_missing_file_starts_fresh_and_mentions_the_copies(folder: Path, started: list, capsys):
    add(folder, "Main bank")
    back_up(folder, december(28))
    (folder / "moneybriz.db").unlink()
    entry.main()

    assert len(started) == 1
    assert "./restore.sh" in capsys.readouterr().out
    assert saved(folder) == {"2026-12-28.db": ["Main bank"]}


def test_the_app_cannot_start_twice_on_the_same_data(folder: Path, started: list):
    add(folder, "Main bank")
    with lock(folder), pytest.raises(SystemExit) as stop:
        entry.main()

    assert "already running" in str(stop.value)
    assert started == []
    assert not (folder / "backups").exists()


def test_the_lock_is_held_while_the_app_runs_and_released_after(
    folder: Path, started: list, monkeypatch: pytest.MonkeyPatch
):
    def run(app, **options):
        with pytest.raises(AlreadyRunning), lock(folder):
            pass
        started.append(app)

    monkeypatch.setattr(uvicorn, "run", run)
    entry.main()

    assert len(started) == 1
    with lock(folder):
        pass


def test_copies_are_ignored_by_git(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.delenv("MONEYBRIZ_DATA_DIR")
    for name in ["2026-12-29.db", "before-restore/2026-12-29.db"]:
        path = entry.data_dir() / "backups" / name
        assert subprocess.run(["git", "check-ignore", "-q", path], cwd=REPO).returncode == 0
