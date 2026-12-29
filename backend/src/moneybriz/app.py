from collections.abc import Callable
from datetime import date
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from moneybriz.accounts import (
    DATE_FORMAT,
    AccountType,
    Currency,
    InvalidAccount,
    balance_meaning,
    display_balance,
    is_debt,
    read_account,
    sort_key,
)
from moneybriz.money import typed_amount
from moneybriz.storage import Account, AccountGone, AccountStore


class Message(BaseModel):
    text: str


class AccountForm(BaseModel):
    """What the user typed, unchecked. An empty text means the field was left blank."""

    nickname: str = ""
    type: str = ""
    currency: str = ""
    opening_balance: str = ""
    opening_date: str = ""


class AccountErrors(BaseModel):
    """One message per wrong field."""

    errors: dict[str, str]


class AccountView(BaseModel):
    """An account, ready to display."""

    id: int
    nickname: str
    type: AccountType
    currency: Currency
    opening_balance: str
    typed_balance: str  # As the user would type it, to fill in the edit form.
    is_debt: bool
    balance_meaning: str
    opening_date: str


def view(account: Account) -> AccountView:
    cents = account.opening_balance_cents
    return AccountView(
        id=account.id,
        nickname=account.nickname,
        type=account.type,
        currency=account.currency,
        opening_balance=display_balance(account.type, cents),
        typed_balance=typed_amount(cents),
        is_debt=is_debt(account.type, cents),
        balance_meaning=balance_meaning(account.type, cents),
        opening_date=account.opening_date.strftime(DATE_FORMAT),
    )


def create_app(
    dist_dir: Path | None = None,
    db_path: Path | None = None,
    today: Callable[[], date] = date.today,
) -> FastAPI:
    """Build the app. With dist_dir, it also serves the built frontend."""
    app = FastAPI(title="MoneyBriz")
    store = AccountStore(db_path)

    # Refuse other host names, so a malicious web page can't reach the app through the browser.
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])

    # operation_id becomes the function name in the generated frontend client.
    @app.get("/api/message", operation_id="getMessage")
    def get_message() -> Message:
        return Message(text="MoneyBriz API is running")

    @app.get("/api/accounts", operation_id="listAccounts")
    def list_accounts() -> list[AccountView]:
        accounts = sorted(store.all(), key=lambda a: (a.currency, sort_key(a.nickname)))
        return [view(account) for account in accounts]

    @app.post(
        "/api/accounts",
        operation_id="createAccount",
        status_code=201,
        response_model=AccountView,
        responses={400: {"model": AccountErrors}},
    )
    def create_account(form: AccountForm):
        try:
            new = read_account(form.model_dump(), today(), store.used_nicknames())
            return view(store.add(new))
        except InvalidAccount as invalid:
            return JSONResponse({"errors": invalid.errors}, status_code=400)

    @app.put(
        "/api/accounts/{account_id}",
        operation_id="updateAccount",
        response_model=AccountView,
        responses={400: {"model": AccountErrors}, 404: {"model": Message}},
    )
    def update_account(account_id: int, form: AccountForm):
        try:
            # First, so a deleted account is reported even if the form has errors too.
            store.check_exists(account_id)
            used = store.used_nicknames(except_id=account_id)
            new = read_account(form.model_dump(), today(), used)
            return view(store.update(account_id, new))
        except InvalidAccount as invalid:
            return JSONResponse({"errors": invalid.errors}, status_code=400)
        except AccountGone:
            return JSONResponse({"text": "This account no longer exists."}, status_code=404)

    @app.delete("/api/accounts/{account_id}", operation_id="deleteAccount", status_code=204)
    def delete_account(account_id: int) -> None:
        store.delete(account_id)

    # Mounted last: "/" matches every path, so API routes must come first.
    if dist_dir is not None:
        app.mount("/", StaticFiles(directory=dist_dir, html=True))

    return app
