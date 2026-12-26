from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel


class Message(BaseModel):
    text: str


def create_app(dist_dir: Path | None = None) -> FastAPI:
    """Build the app. With dist_dir, it also serves the built frontend."""
    app = FastAPI(title="MoneyBriz")

    # Refuse other host names, so a malicious web page can't reach the app through the browser.
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])

    # operation_id becomes the function name in the generated frontend client.
    @app.get("/api/message", operation_id="getMessage")
    def get_message() -> Message:
        return Message(text="MoneyBriz API is running")

    # Mounted last: "/" matches every path, so API routes must come first.
    if dist_dir is not None:
        app.mount("/", StaticFiles(directory=dist_dir, html=True))

    return app
