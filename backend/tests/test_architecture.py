"""Keeps calculations apart from web and database code, as docs/architecture/structure.md says."""

import ast
import sys
from pathlib import Path

import pytest

import moneybriz

SOURCE = Path(moneybriz.__file__).parent

# Part of Python itself, but still storage or web code.
STORAGE_OR_WEB = {"sqlite3", "dbm", "shelve", "socket", "http", "urllib"}


def imported_modules(file: Path) -> set[str]:
    modules = set()
    for node in ast.walk(ast.parse(file.read_text())):
        if isinstance(node, ast.Import):
            modules |= {alias.name for alias in node.names}
        elif isinstance(node, ast.ImportFrom):
            modules.add("." * node.level + (node.module or ""))
    return modules


@pytest.mark.parametrize(
    ("file", "own_modules"),
    [
        ("money.py", set()),
        ("accounts.py", {"moneybriz.money"}),
        ("movements.py", {"moneybriz.accounts", "moneybriz.money"}),
        ("transfers.py", {"moneybriz.accounts", "moneybriz.movements"}),
    ],
)
def test_rules_do_not_use_web_or_database_code(file: str, own_modules: set[str]):
    not_allowed = {
        module
        for module in imported_modules(SOURCE / file) - own_modules
        if module.split(".")[0] not in sys.stdlib_module_names - STORAGE_OR_WEB
    }

    assert not_allowed == set()


def test_views_do_not_handle_requests_or_use_the_database_library():
    used = {module.split(".")[0] for module in imported_modules(SOURCE / "views.py")}

    assert used & (STORAGE_OR_WEB | {"fastapi", "starlette", "sqlmodel", "sqlalchemy"}) == set()
