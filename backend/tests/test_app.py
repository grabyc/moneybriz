from pathlib import Path

from fastapi.testclient import TestClient

from moneybriz.app import create_app


def test_message_endpoint_returns_text():
    response = TestClient(create_app()).get("/api/message")

    assert response.status_code == 200
    assert response.json() == {"text": "MoneyBriz API is running"}


def test_root_serves_the_built_frontend(tmp_path: Path):
    (tmp_path / "index.html").write_text("<title>built page</title>")

    response = TestClient(create_app(tmp_path)).get("/")

    assert response.status_code == 200
    assert "built page" in response.text


def test_api_still_answers_when_the_frontend_is_served(tmp_path: Path):
    (tmp_path / "index.html").write_text("<title>built page</title>")

    response = TestClient(create_app(tmp_path)).get("/api/message")

    assert response.json() == {"text": "MoneyBriz API is running"}
