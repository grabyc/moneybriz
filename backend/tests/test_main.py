from pathlib import Path

import pytest
import uvicorn

from moneybriz import __main__ as entry


def test_server_listens_on_this_computer_only(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    calls = []
    monkeypatch.setattr(uvicorn, "run", lambda app, **options: calls.append(options))
    monkeypatch.setattr(entry, "DIST_DIR", tmp_path)

    entry.main()

    assert len(calls) == 1
    assert calls[0]["host"] == "127.0.0.1"
    assert calls[0]["port"] == 8000
