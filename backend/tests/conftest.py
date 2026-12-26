from pathlib import Path

import pytest


@pytest.fixture(autouse=True)
def temporary_data_folder(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Every test gets its own data folder, so none can touch the household's real data."""
    folder = tmp_path / "data"
    monkeypatch.setenv("MONEYBRIZ_DATA_DIR", str(folder))
    return folder
