from pathlib import Path

import pytest
import uvicorn

from moneybriz import __main__ as entry


def test_data_goes_to_the_configured_folder(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, temporary_data_folder: Path
):
    monkeypatch.setattr(uvicorn, "run", lambda app, **options: None)
    monkeypatch.setattr(entry, "DIST_DIR", tmp_path)

    entry.main()

    assert (temporary_data_folder / "moneybriz.db").exists()


def test_data_goes_to_the_ignored_folder_by_default(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.delenv("MONEYBRIZ_DATA_DIR")

    assert entry.data_dir() == Path(__file__).parents[2] / "data"
