"""Go back to an earlier copy of the data, from the terminal."""

import sys
from collections.abc import Callable
from datetime import datetime
from pathlib import Path

from moneybriz.__main__ import data_dir
from moneybriz.backup import DATA_FILE, AlreadyRunning, BackupError, Copy, copies, lock, restore


def run(folder: Path, ask: Callable[[str], str] = input, say: Callable[[str], None] = print) -> int:
    """Returns the exit code: 0 if all went well, or if the user cancelled."""
    try:
        with lock(folder):
            return _restore_one(folder, ask, say)
    except AlreadyRunning:
        say("MoneyBriz is running. Stop it with Ctrl+C in its terminal, then try again.")
    except BackupError as problem:
        say(str(problem))
    return 1


def _restore_one(folder: Path, ask: Callable[[str], str], say: Callable[[str], None]) -> int:
    found = copies(folder)
    if not found:
        say("There are no copies yet. Nothing changed.")
        return 0

    say("Copies of your data, newest first:")
    for number, copy in enumerate(found, start=1):
        say(f"{number:>3}. {copy.label}: {_contents(copy)}")

    chosen = _choose(found, ask, say)
    if chosen is None:
        say("Nothing changed.")
        return 0

    had_data = (folder / DATA_FILE).exists()
    restore(folder, chosen, datetime.now())
    say(f"Restored the copy of {chosen.label}. It has {_contents(chosen)}.")
    if had_data:
        say("Your previous data was saved and is now in the list, in case you need it.")
    say("Start the app with ./start.sh, and reload any open MoneyBriz page.")
    return 0


def _choose(
    found: list[Copy], ask: Callable[[str], str], say: Callable[[str], None]
) -> Copy | None:
    """Ask until the answer is a usable copy, or None if the user cancels."""
    while True:
        try:
            answer = ask("Number to restore, or Enter to cancel: ").strip()
        except (EOFError, KeyboardInterrupt):
            return None
        if not answer:
            return None
        if answer not in [str(number) for number in range(1, len(found) + 1)]:
            say("Type a number from the list.")
            continue
        copy = found[int(answer) - 1]
        if copy.accounts is not None:
            return copy
        say("That copy is damaged and can't be restored. Choose another.")


def _contents(copy: Copy) -> str:
    if copy.accounts is None:
        return "damaged"
    return "1 account" if copy.accounts == 1 else f"{copy.accounts} accounts"


if __name__ == "__main__":
    sys.exit(run(data_dir()))
