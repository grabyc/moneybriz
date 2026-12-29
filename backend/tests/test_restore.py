"""Spec 001b: going back to a copy from the terminal."""

import os
import shutil
import subprocess
from datetime import datetime
from pathlib import Path

import pytest
from test_backup import REPO, add, december, nicknames

from moneybriz import restore
from moneybriz.backup import back_up, lock


@pytest.fixture
def folder(temporary_data_folder: Path) -> Path:
    """Example 4: copies of 29/12 (Main bank) and 30/12 (Main bank and Visa)."""
    temporary_data_folder.mkdir()
    add(temporary_data_folder, "Main bank")
    back_up(temporary_data_folder, december(29))
    add(temporary_data_folder, "Visa")
    back_up(temporary_data_folder, december(30))
    return temporary_data_folder


def run(folder: Path, *answers: str) -> tuple[int, str]:
    """Run the command with these answers. Returns its exit code and everything it said."""
    said = []
    remaining = list(answers)

    def ask(question: str) -> str:
        said.append(question)
        return remaining.pop(0)

    code = restore.run(folder, ask=ask, say=said.append)
    assert remaining == []
    return code, "\n".join(said)


def current(folder: Path) -> list[str]:
    return nicknames(folder / "moneybriz.db")


def everything(folder: Path) -> dict[str, bytes]:
    files = [path for path in folder.rglob("*") if path.is_file() and path.suffix != ".lock"]
    return {str(path): path.read_bytes() for path in files}


def test_lists_the_newest_first_with_the_number_of_accounts(folder: Path):
    _, said = run(folder, "")

    first, second = [line for line in said.splitlines() if "/12/2026" in line]
    assert first.strip().startswith("1") and "30/12/2026" in first and "2 accounts" in first
    assert second.strip().startswith("2") and "29/12/2026" in second and "1 account" in second


def test_copies_show_when_they_were_made_and_sort_by_it(folder: Path):
    """The app can start again after a restore, and make the first copy of that day then."""
    saves = folder / "backups" / "before-restore"
    saves.mkdir()
    daily = folder / "backups" / "2026-12-30.db"
    shutil.copy(daily, saves / "2026-12-30T10-00-00-000000.db")
    six_in_the_evening = datetime(2026, 12, 30, 18, 0).timestamp()
    os.utime(daily, (six_in_the_evening, six_in_the_evening))
    _, said = run(folder, "")

    first, second = [line for line in said.splitlines() if "30/12/2026" in line]
    assert "30/12/2026 18:00" in first and "app started" in first
    assert "30/12/2026 10:00" in second and "before a restore" in second


def test_examples_7_and_8_restore_and_undo(folder: Path):
    code, said = run(folder, "2")
    assert code == 0
    assert current(folder) == ["Main bank"]
    assert "./start.sh" in said and "reload" in said and "was saved" in said

    # The daily copies are untouched, and the data from before the restore is now listed too.
    _, said = run(folder, "")
    saved = [line for line in said.splitlines() if "before a restore" in line]
    assert len(saved) == 1 and "2 accounts" in saved[0]
    number = saved[0].split()[0].rstrip(".)")

    run(folder, number)
    assert current(folder) == ["Main bank", "Visa"]


def test_example_9_enter_cancels(folder: Path):
    before = everything(folder)
    code, said = run(folder, "")

    assert code == 0
    assert "Nothing changed" in said
    assert everything(folder) == before


@pytest.mark.parametrize("stop", [EOFError, KeyboardInterrupt])
def test_closing_the_question_cancels(folder: Path, stop: type[BaseException]):
    before = everything(folder)

    asked = []

    def ask(question: str) -> str:
        asked.append(question)
        raise stop

    assert restore.run(folder, ask=ask, say=lambda text: None) == 0
    assert len(asked) == 1
    assert everything(folder) == before


def test_a_damaged_current_file_is_saved_and_replaced(folder: Path):
    (folder / "moneybriz.db").write_text("not a database")
    run(folder, "1")

    assert current(folder) == ["Main bank", "Visa"]
    [saved] = (folder / "backups" / "before-restore").iterdir()
    assert saved.read_text() == "not a database"


def test_restores_when_the_current_file_is_missing(folder: Path):
    (folder / "moneybriz.db").unlink()
    _, said = run(folder, "2")
    assert current(folder) == ["Main bank"]
    assert "was saved" not in said


def test_no_copies(temporary_data_folder: Path):
    temporary_data_folder.mkdir()
    add(temporary_data_folder, "Main bank")
    before = everything(temporary_data_folder)
    _, said = run(temporary_data_folder)

    assert "no copies" in said.lower()
    assert everything(temporary_data_folder) == before


def test_an_invalid_number_asks_again(folder: Path):
    code, said = run(folder, "0", "3", "abc", "-1", "2")
    assert code == 0
    assert said.count("number from the list") >= 4
    assert current(folder) == ["Main bank"]


def test_a_damaged_copy_is_marked_and_cannot_be_restored(folder: Path):
    (folder / "backups" / "2026-12-30.db").write_text("not a database")
    before = everything(folder)
    _, said = run(folder, "1", "")

    [line] = [line for line in said.splitlines() if "30/12/2026" in line]
    assert "damaged" in line
    assert everything(folder) == before


def test_refused_while_the_app_is_running(folder: Path):
    before = everything(folder)
    with lock(folder):
        code, said = run(folder)

    assert code == 1
    assert "running" in said
    assert everything(folder) == before


def test_keeps_the_five_newest_saves_apart_from_the_daily_copies(folder: Path):
    for _ in range(7):
        # The copy of 29/12 comes last, after the saves and the copy of 30/12.
        saves = len(list((folder / "backups" / "before-restore").glob("*")))
        run(folder, str(saves + 2))

    assert len(list((folder / "backups" / "before-restore").iterdir())) == 5
    assert len(list((folder / "backups").glob("*.db"))) == 2


def test_the_command_works_from_start_to_finish(folder: Path):
    """The conftest fixture points MONEYBRIZ_DATA_DIR at the temporary folder."""
    result = subprocess.run(
        [REPO / "restore.sh"], input="2\n", capture_output=True, text=True, timeout=60
    )

    assert result.returncode == 0, result.stderr
    assert "29/12/2026" in result.stdout
    assert current(folder) == ["Main bank"]
