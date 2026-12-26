import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from moneybriz.app import create_app

REPO = Path(__file__).parents[2]


@pytest.mark.parametrize("path", ["/api/message", "/"])
@pytest.mark.parametrize(
    ("host", "status"),
    [
        ("127.0.0.1:8000", 200),
        ("localhost:8000", 200),
        ("example.com", 400),
        ("127.0.0.1.example.com", 400),
    ],
)
def test_only_local_host_names_are_answered(tmp_path: Path, path: str, host: str, status: int):
    (tmp_path / "index.html").write_text("<title>built page</title>")

    response = TestClient(create_app(tmp_path)).get(path, headers={"Host": host})

    assert response.status_code == status


def test_claude_code_is_denied_the_data_folder():
    settings = json.loads((REPO / ".claude" / "settings.json").read_text())

    assert {"Read(/data/**)", "Edit(/data/**)"} <= set(settings["permissions"]["deny"])
