import os
from pathlib import Path

import uvicorn

from moneybriz.app import create_app

REPO = Path(__file__).parents[3]
DIST_DIR = REPO / "frontend" / "dist"

# Only this computer may connect. Do not make the host configurable.
HOST = "127.0.0.1"
PORT = 8000


def data_dir() -> Path:
    """The household's data folder. Tests set MONEYBRIZ_DATA_DIR to use another one."""
    return Path(os.environ.get("MONEYBRIZ_DATA_DIR") or REPO / "data")


def main() -> None:
    uvicorn.run(create_app(DIST_DIR, data_dir() / "moneybriz.db"), host=HOST, port=PORT)


if __name__ == "__main__":
    main()
