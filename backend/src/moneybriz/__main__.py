import os
import sys
from datetime import date
from pathlib import Path

import uvicorn

from moneybriz.app import create_app
from moneybriz.backup import DATA_FILE, AlreadyRunning, BackupError, back_up, copies, lock

REPO = Path(__file__).parents[3]
DIST_DIR = REPO / "frontend" / "dist"

# Only this computer may connect. Do not make the host configurable.
HOST = "127.0.0.1"
PORT = 8000


def data_dir() -> Path:
    """The household's data folder. Tests set MONEYBRIZ_DATA_DIR to use another one."""
    return Path(os.environ.get("MONEYBRIZ_DATA_DIR") or REPO / "data")


def main() -> None:
    folder = data_dir()
    try:
        with lock(folder):
            back_up(folder, date.today())
            if not (folder / DATA_FILE).exists() and copies(folder):
                print("No data file found, so MoneyBriz starts empty.")
                print("To go back to a copy, stop it and run ./restore.sh")
            uvicorn.run(create_app(DIST_DIR, folder / DATA_FILE), host=HOST, port=PORT)
    except AlreadyRunning:
        sys.exit("MoneyBriz is already running. Open http://127.0.0.1:8000")
    except BackupError as problem:
        sys.exit(f"MoneyBriz did not start. {problem}\nTo go back to a copy, run ./restore.sh")


if __name__ == "__main__":
    main()
