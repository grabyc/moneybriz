from pathlib import Path

import uvicorn

from moneybriz.app import create_app

DIST_DIR = Path(__file__).parents[3] / "frontend" / "dist"

# Only this computer may connect. Do not make the host configurable.
HOST = "127.0.0.1"
PORT = 8000


def main() -> None:
    uvicorn.run(create_app(DIST_DIR), host=HOST, port=PORT)


if __name__ == "__main__":
    main()
