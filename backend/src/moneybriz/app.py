"""The API: receives each request, and chooses the answer or the error."""

from collections.abc import Callable
from datetime import date
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from moneybriz.accounts import InvalidAccount, read_account
from moneybriz.movements import (
    CATEGORIES,
    InvalidMovement,
    StillUpcoming,
    check_mark,
    distinct_payees,
    read_movement,
)
from moneybriz.storage import (
    AccountGone,
    AccountHasMovements,
    AccountStore,
    MovementGone,
    MovementReconciled,
    WrongKind,
)
from moneybriz.transfers import read_transfer
from moneybriz.views import (
    AccountPage,
    AccountsOverview,
    AccountView,
    Categories,
    MovementOptions,
    MovementView,
    account_page,
    accounts_overview,
    movement_view,
    view,
)

ACCOUNT_GONE = "This account no longer exists."
MOVEMENT_GONE = "This movement no longer exists."
# Another tab converted it. Saving anyway could undo that without anyone noticing.
A_TRANSFER_NOW = "This is a transfer now. Reload the page to edit it."
NOT_A_TRANSFER_NOW = "This is not a transfer now. Reload the page to edit it."


class Message(BaseModel):
    text: str


class AccountForm(BaseModel):
    """What the user typed, unchecked. An empty text means the field was left blank."""

    nickname: str = ""
    type: str = ""
    currency: str = ""
    opening_balance: str = ""
    opening_date: str = ""


class MovementForm(BaseModel):
    """What the user typed, unchecked. An empty text means the field was left blank."""

    direction: str = ""
    date: str = ""
    amount: str = ""
    payee: str = ""
    category: str = ""
    note: str = ""


class TransferForm(BaseModel):
    """What the user typed or chose, unchecked. From and To are account ids."""

    from_account: str = ""
    to_account: str = ""
    date: str = ""
    amount: str = ""
    note: str = ""


class ReconciledMark(BaseModel):
    reconciled: bool


class FormErrors(BaseModel):
    """One message per wrong field."""

    errors: dict[str, str]


def invalid_form(invalid: InvalidAccount | InvalidMovement) -> JSONResponse:
    return JSONResponse({"errors": invalid.errors}, status_code=400)


def message(text: str, status_code: int) -> JSONResponse:
    return JSONResponse({"text": text}, status_code=status_code)


def untick_first(reconciled_in: list[str]) -> str:
    if not reconciled_in:
        return "This movement is reconciled. Untick Reconciled first."
    where = " and ".join(reconciled_in)
    return f"This transfer is reconciled in {where}. Untick Reconciled there first."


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
    def list_accounts() -> AccountsOverview:
        return accounts_overview(store.all(), store.movements(), today())

    @app.post(
        "/api/accounts",
        operation_id="createAccount",
        status_code=201,
        response_model=AccountView,
        responses={400: {"model": FormErrors}},
    )
    def create_account(form: AccountForm):
        try:
            new = read_account(form.model_dump(), today(), store.used_nicknames())
            return view(store.add(new), [], today())
        except InvalidAccount as invalid:
            return invalid_form(invalid)

    @app.get(
        "/api/accounts/{account_id}",
        operation_id="getAccount",
        response_model=AccountPage,
        responses={404: {"model": Message}},
    )
    def get_account(account_id: int):
        try:
            return account_page(*store.page(account_id), store.all(), today())
        except AccountGone:
            return message(ACCOUNT_GONE, 404)

    @app.put(
        "/api/accounts/{account_id}",
        operation_id="updateAccount",
        response_model=AccountView,
        responses={400: {"model": FormErrors}, 404: {"model": Message}},
    )
    def update_account(account_id: int, form: AccountForm):
        used = store.used_nicknames(except_id=account_id)
        try:
            account = store.update(
                account_id,
                lambda in_use: read_account(form.model_dump(), today(), used, in_use),
            )
            return view(account, store.movements(account_id), today())
        except InvalidAccount as invalid:
            return invalid_form(invalid)
        except AccountGone:
            return message(ACCOUNT_GONE, 404)

    @app.delete(
        "/api/accounts/{account_id}",
        operation_id="deleteAccount",
        status_code=204,
        responses={409: {"model": Message}},
    )
    def delete_account(account_id: int):
        try:
            store.delete(account_id)
        except AccountHasMovements as error:
            what = (
                "1 movement. Delete it"
                if error.count == 1
                else f"{error.count} movements. Delete them"
            )
            return message(f"This account has {what} first.", 409)

    @app.get("/api/movement-options", operation_id="getMovementOptions")
    def get_movement_options() -> MovementOptions:
        return MovementOptions(
            categories=Categories(**CATEGORIES),
            payees=distinct_payees(movement.payee for movement in store.movements()),
        )

    @app.post(
        "/api/accounts/{account_id}/movements",
        operation_id="createMovement",
        status_code=201,
        response_model=MovementView,
        responses={400: {"model": FormErrors}, 404: {"model": Message}},
    )
    def create_movement(account_id: int, form: MovementForm):
        try:
            movement = store.add_movement(
                account_id,
                lambda opening_date: read_movement(form.model_dump(), today(), opening_date),
            )
            return movement_view(movement, None)
        except InvalidMovement as invalid:
            return invalid_form(invalid)
        except AccountGone:
            return message(ACCOUNT_GONE, 404)

    @app.put(
        "/api/movements/{movement_id}",
        operation_id="updateMovement",
        response_model=MovementView,
        responses={400: {"model": FormErrors}, 404: {"model": Message}, 409: {"model": Message}},
    )
    def update_movement(movement_id: int, form: MovementForm, convert: bool = False):
        """With convert, a transfer becomes a normal movement of the same account."""
        try:
            movement = store.update_movement(
                movement_id,
                lambda opening_date, reconciled: read_movement(
                    form.model_dump(), today(), opening_date, reconciled
                ),
                convert,
            )
            return movement_view(movement, None)
        except InvalidMovement as invalid:
            return invalid_form(invalid)
        except MovementGone:
            return message(MOVEMENT_GONE, 404)
        except MovementReconciled as error:
            return message(untick_first(error.reconciled_in), 409)
        except WrongKind:
            return message(NOT_A_TRANSFER_NOW if convert else A_TRANSFER_NOW, 409)

    @app.post(
        "/api/accounts/{account_id}/transfers",
        operation_id="createTransfer",
        status_code=201,
        response_model=MovementView,
        responses={400: {"model": FormErrors}, 404: {"model": Message}},
    )
    def create_transfer(account_id: int, form: TransferForm):
        try:
            half = store.add_transfer(
                account_id,
                lambda account, accounts: read_transfer(
                    form.model_dump(), today(), account, accounts
                ),
            )
            return movement_view(half, store.other_side(half))
        except InvalidMovement as invalid:
            return invalid_form(invalid)
        except AccountGone:
            return message(ACCOUNT_GONE, 404)

    @app.put(
        "/api/movements/{movement_id}/transfer",
        operation_id="updateTransfer",
        response_model=MovementView,
        responses={400: {"model": FormErrors}, 404: {"model": Message}, 409: {"model": Message}},
    )
    def update_transfer(movement_id: int, form: TransferForm, convert: bool = False):
        """With convert, a normal movement becomes a transfer."""
        try:
            half = store.update_transfer(
                movement_id,
                lambda account, accounts, saved: read_transfer(
                    form.model_dump(), today(), account, accounts, saved
                ),
                convert,
            )
            return movement_view(half, store.other_side(half))
        except InvalidMovement as invalid:
            return invalid_form(invalid)
        except MovementGone:
            return message(MOVEMENT_GONE, 404)
        except MovementReconciled as error:
            return message(untick_first(error.reconciled_in), 409)
        except WrongKind:
            return message(A_TRANSFER_NOW if convert else NOT_A_TRANSFER_NOW, 409)

    @app.put(
        "/api/movements/{movement_id}/reconciled",
        operation_id="setReconciled",
        response_model=MovementView,
        responses={404: {"model": Message}, 409: {"model": Message}},
    )
    def set_reconciled(movement_id: int, mark: ReconciledMark):
        try:
            movement = store.set_reconciled(
                movement_id, mark.reconciled, lambda day: check_mark(mark.reconciled, day, today())
            )
            return movement_view(movement, store.other_side(movement))
        except StillUpcoming:
            return message("An upcoming movement can't be reconciled yet.", 409)
        except MovementGone:
            return message(MOVEMENT_GONE, 404)

    @app.delete(
        "/api/movements/{movement_id}",
        operation_id="deleteMovement",
        status_code=204,
        responses={409: {"model": Message}},
    )
    def delete_movement(movement_id: int):
        try:
            store.delete_movement(movement_id)
        except MovementReconciled as error:
            return message(untick_first(error.reconciled_in), 409)

    # Mounted last: "/" matches every path, so API routes must come first.
    if dist_dir is not None:
        app.mount("/", StaticFiles(directory=dist_dir, html=True))

    return app
