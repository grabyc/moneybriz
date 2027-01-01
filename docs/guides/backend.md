# Guide: the backend

[← The whole picture](README.md) · [Frontend](frontend.md) · [CI](ci.md)

The backend is the Python program that holds the rules and the data. It lives in `backend/`.

**On this page**
1. [What the backend tools do](#1-what-the-backend-tools-do)
2. [What each backend file is for](#2-what-each-backend-file-is-for)
3. [Following one account](#3-following-one-account)
4. [Movements and the balance](#4-movements-and-the-balance)
5. [Patterns worth knowing](#5-patterns-worth-knowing)
6. [Backups](#6-backups)
7. [How the data stays private](#7-how-the-data-stays-private)
8. [How to review a backend change](#8-how-to-review-a-backend-change)

## 1. What the backend tools do

| Tool | Its job |
|---|---|
| **uv** | Installs Python packages and runs commands with them: `uv run pytest` |
| **FastAPI** | Connects web addresses to Python functions, and describes the API for the frontend |
| **uvicorn** | The server that runs FastAPI |
| **Pydantic** | Describes and checks the data that enters and leaves the API |
| **SQLModel** | Saves Python objects as rows in a database |
| **SQLite** | The database: a single file, with no server to install |
| **pytest** | Runs the tests |
| **ruff** | Finds mistakes and keeps the style consistent |

## 2. What each backend file is for

**The code, in `src/moneybriz/`**
| File | Purpose | Knows about |
|---|---|---|
| `money.py` | Turns `150.000,50` into cents and back | Nothing else |
| `accounts.py` | The account rules: what is valid, what counts as debt, the total per currency | `money.py` |
| `movements.py` | The movement rules: categories, what is valid, what is upcoming, their order, the current balance and the one after each movement | `accounts.py`, `money.py` |
| `transfers.py` | The transfer rules: which accounts, what is locked, how the other account is named | `accounts.py`, `movements.py` |
| `database.py` | The tables, and how an older data file is updated | Nothing else |
| `storage.py` | Saves and loads accounts, movements and transfers | `database.py` and the rules |
| `views.py` | What the API sends back: each answer, ready to display | `database.py` and the rules |
| `app.py` | The API: receives each request, and chooses the answer or the error | `views.py`, `storage.py` and the rules |
| `backup.py` | Copies the data file, and puts a copy back | Nothing else |
| `restore.py` | The questions `./restore.sh` asks in the terminal | `backup.py`, `__main__.py` |
| `__main__.py` | Starts the app, and decides the address and the data folder | `app.py`, `backup.py` |
| `export_openapi.py` | Writes the API description used to generate the frontend client | `app.py` |

**Why they are separate:** the **rules** (`money.py`, `accounts.py`, `movements.py` and `transfers.py`) know nothing about the web or the database. You can test a money rule without starting anything, and change how data is saved without touching the rules.

**The tests, in `tests/`**
| File | What it checks |
|---|---|
| `test_money.py` | Reading and showing amounts |
| `test_accounts.py` | The examples and edge cases of spec 001, through the API |
| `test_edit_accounts.py` | The examples and edge cases of spec 001a: editing and deleting |
| `test_movements.py` | The examples and edge cases of spec 002a, through the API |
| `test_totals.py` | The examples of spec 002c, and the total after each kind of change |
| `test_running_balance.py` | The examples of spec 002d |
| `test_reconciled.py` | The examples and edge cases of spec 002e, including older data files |
| `test_transfers.py` | The examples and edge cases of spec 002b |
| `test_backup.py`, `test_restore.py` | The examples and edge cases of spec 001b |
| `test_app.py` | The test message, and serving the built page |
| `test_main.py` | The app listens on this computer only |
| `test_safety.py` | Unknown host names are refused, and the agent may not open `data/` |
| `test_data_folder.py` | Data goes to the right folder |
| `test_architecture.py` | The rules don't use web or database code, and `views.py` doesn't handle requests |
| `conftest.py` | Not a test: gives every test its own empty data folder |

**Settings:** `pyproject.toml` lists the packages and the tool settings. `uv.lock` records the exact version of every package, and uv writes it.

## 3. Following one account

You type a card debt of `80.000` and press Save. The excerpts are shortened with `…`.

### Step 1. The request arrives: app.py

```python
class AccountForm(BaseModel):
    """What the user typed, unchecked. An empty text means the field was left blank."""

    nickname: str = ""
    …
    opening_balance: str = ""
```
A Pydantic model. Every field is text with an empty default, because this only describes **what the user typed**. The rules come later.

```python
@app.post("/api/accounts", …)
def create_account(form: AccountForm):
    try:
        new = read_account(form.model_dump(), today(), store.used_nicknames())
        return view(store.add(new), [], today())
    except InvalidAccount as invalid:
        return invalid_form(invalid)
```
- `@app.post` connects the address to the function.
- `form: AccountForm` makes FastAPI read the request and fill in the model.
- The function has no rules. It passes the work on, then returns the account or the errors.

### Step 2. The rules: accounts.py

```python
for field, read in readers.items():
    try:
        values[field] = read(form[field])
    except ValueError as error:
        errors[field] = str(error)
return values, errors
```
This is `read_fields`. Accounts and movements both use it.
- `readers` holds one small function per field. Each one returns a clean value, or raises `ValueError` with a message for the user.
- The loop does not stop at the first problem, so the form can show **every error at once**.

### Step 3. The money: money.py

```python
cents = int(digits or "0")
return -cents if sign else cents
```
`80.000` becomes `8000000`: whole cents, as an integer. Decimal numbers in Python (`float`) are not exact: `0.1 + 0.2` gives `0.30000000000000004`. Integers do not have that problem.

### Step 4. Saving: storage.py and database.py

`storage.py` saves the account as a row of this table, from `database.py`:

```python
class Account(SQLModel, table=True):
    …
    id: int | None = Field(default=None, primary_key=True)
    nickname: str
    …
    nickname_key: str = Field(unique=True)
    …
```
- `table=True` makes this class a database table. Each field is a column.
- `unique=True` makes the database itself refuse a repeated nickname. The rules already check this, but two requests at the same moment could both pass that check.
- A `table=True` class **does not check its values** when you create one. That is another reason to check everything in step 2.

### Step 5. The answer: views.py

```python
opening_balance=display_balance(account.type, cents),
…
is_debt=is_debt(account.type, cents),
```
`view` turns the saved account into an `AccountView`, ready to display. `display_balance` and the colour both depend on `is_debt`, so the minus sign and the red can never disagree. The page receives `-80.000,00`.

### Editing and deleting

```python
used = store.used_nicknames(except_id=account_id)
…
account = store.update(
    account_id,
    lambda in_use: read_account(form.model_dump(), today(), used, in_use),
)
```
Editing follows the same steps with the same rules, with two differences: an account does not clash with its own nickname, and `in_use` says what can't change because the account has movements. [The next section](#check-and-save-without-interruptions) explains the `lambda`.

| Method and address | Action |
|---|---|
| `GET /api/accounts` | List the accounts, with one total per currency |
| `POST /api/accounts` | Create one |
| `PUT /api/accounts/3` | Replace the details of account 3 |
| `DELETE /api/accounts/3` | Delete account 3 |

```python
__table_args__ = {"sqlite_autoincrement": True}
```
This line in `database.py` stops the database from giving a deleted account's number to a new one. Otherwise, an old browser tab could change the wrong account.

## 4. Movements and the balance

### The balance is calculated, not stored

```python
def _change(type: str, movement: Counted) -> int:
    …
    raises = Direction.money_out if type == AccountType.credit_card else Direction.money_in
    return movement.amount_cents if movement.direction == raises else -movement.amount_cents
```
```python
return opening_cents + sum(
    _change(type, movement) for movement in movements if not is_upcoming(movement.date, today)
)
```
These are `_change` and `current_balance` in `movements.py`, the most important calculation so far.
- **Every stored amount is positive.** `raises` says which direction increases this kind of balance: spending increases a card debt, and income increases savings.
- **Upcoming movements are skipped.** When their date arrives they are no longer skipped, so nothing has to run at midnight.
- **Nothing is stored,** so editing or deleting a movement can't leave an old balance behind.

### The balance after each movement

```python
changes = (_change(type, movement) for movement in movements)
_, *balances = accumulate(changes, initial=opening_cents)
```
This is `running_balances` in `movements.py`. `accumulate` comes with Python: it adds one number at a time and gives every result on the way. The first result is the opening balance itself, so `_, *balances` leaves it out and keeps the rest.

- **One rule for plus or minus.** It uses `_change` too, so it can't disagree with the current balance.
- **The order matters,** so `past_and_upcoming` sorts by date first, and then by the order of adding. It also separates the two lists that the page shows.
- **Upcoming movements are included.** Their dates are the latest, so they come last and show the expected balance.

### The total per currency

```python
return sum(-cents if type == AccountType.credit_card else cents for type, cents in balances)
```
This is `net_total` in `accounts.py`. A card's balance is money owed, so it is subtracted. A card in your favor has a negative balance, and subtracting it adds the money back.

`net_total` doesn't know about currencies. `net_totals`, in the same file, first puts the balances in one group per currency and then calls it once per group, so ARS and USD never meet.

### Check and save without interruptions

```python
movement = store.add_movement(
    account_id,
    lambda opening_date: read_movement(form.model_dump(), today(), opening_date),
)
```
The rule needs the account's opening date, which another tab could be changing at that moment. So `app.py` doesn't check first and save later. It gives the check to `storage.py` as a small function (`lambda`), and `storage.py` does three things in a row:
1. Reserves the data with `BEGIN IMMEDIATE`. Other tabs can still read, but must wait to write.
2. Calls the check with the opening date it has just read.
3. Saves, which also ends the reservation.

If the check fails, nothing is saved. `storage.py` still knows no rules, and `movements.py` still knows nothing about the database.

### Reconciled movements

```python
for field, saved in confirmed.items():
    if field in values and values[field] != saved:
        errors[field] = UNTICK_FIRST
```
This is in `read_movement`, in `movements.py`. `confirmed` holds the saved direction, date and amount. It compares values, not text, so typing `20000,50` instead of `20.000,50` is not a change.

`storage.py` gives the saved movement to the check only if it is reconciled, with the data reserved. So a form opened before the mark, in another tab, is refused too.

### Transfers

A transfer is two movements, one in each account, with the same `transfer_id`. So balances and lists need no special case: one half is money out, and the other is money in.

```python
for each in (half, other):
    each.date, each.amount_cents, each.note = new.date, new.amount_cents, new.note
```
This is in `_fill_in`, in `storage.py`, the only place that writes the details of a transfer. It always writes both halves, and they are saved together, so they can't disagree.

```python
def describe(direction: str, other: OtherSide) -> str:
    """Shown in place of a payee."""
    return f"{'To' if direction == Direction.money_out else 'From'} {other.nickname}"
```
This is in `transfers.py`. The name isn't stored, so a new nickname appears at once in every list.

```python
def same_currency[P: Party](account: Party, accounts: Iterable[P]) -> list[P]:
```
`[P: Party]` means: whatever kind of account comes in, the same kind comes out, as long as it has the fields of `Party`. The rules can then work with database rows without knowing about the database.

**Turning one into the other**
```python
if (movement.transfer_id is not None) != convert:
    raise WrongKind
```
The page sends `convert=true` only when you change the choice in the form. Suppose another tab turned the movement into a transfer while your form was open. Your form doesn't ask to convert, so saving it is refused. Without this, an old form would silently delete the other half.

### Updating an older data file

```python
connection.exec_driver_sql("BEGIN IMMEDIATE")
columns = connection.exec_driver_sql("PRAGMA table_info(movement)").all()
existing = {column.name for column in columns}
for name, definition in ADDED_COLUMNS.items():
    if name not in existing:
```
`_update_old_tables` in `database.py` runs at every start. It asks SQLite which columns the table has, and adds each one of `ADDED_COLUMNS` only if it is missing. Everything between `BEGIN` and `commit` happens completely or not at all.

### The database's own protection

```python
account_id: int = Field(foreign_key="account.id", index=True)
```
A **foreign key** says that this number must belong to a real account, so the database refuses to delete an account that still has movements. SQLite ignores this unless each connection turns it on, which `_turn_on_foreign_keys` does. `index=True` makes finding the movements of one account fast.

| Method and address | Action |
|---|---|
| `GET /api/accounts/3` | Account 3 with its movements |
| `POST /api/accounts/3/movements` | Add a movement to account 3 |
| `POST /api/accounts/3/transfers` | Add a transfer between account 3 and another |
| `PUT /api/movements/7` | Replace the details of movement 7 |
| `PUT /api/movements/7/transfer` | Replace the details of the transfer that movement 7 belongs to |
| `PUT /api/movements/7/reconciled` | Mark movement 7 as reconciled, or remove the mark |
| `DELETE /api/movements/7` | Delete movement 7, or the whole transfer |
| `GET /api/movement-options` | The categories, and the payees used before |

## 5. Patterns worth knowing

**Pass in what changes**
```python
def create_app(
    dist_dir: Path | None = None,
    db_path: Path | None = None,
    today: Callable[[], date] = date.today,
) -> FastAPI:
```
The app receives the database path and the function that says what day it is. A test can pass `today=lambda: date(2026, 12, 22)`, so it gives the same result on any day. This is called **dependency injection**.

**Pydantic at the edges, plain Python in the middle**
Pydantic describes what enters and leaves the API. Inside, `NewAccount` is a simple dataclass, because its values have already been checked. `frozen=True` means it cannot change afterwards.

**Fixed choices**
```python
class Currency(StrEnum):
    ARS = "ARS"
    USD = "USD"
```
An enum lists the only allowed values. The frontend client gets them too, so a typo there stops the build.

**One test, many examples**
```python
@pytest.mark.parametrize("day", ["1/12/2026", "01/12/2026", " 01/12/2026 "])
def test_date_is_read_day_first(app: App, day: str):
```
pytest runs the function once per value and reports each one separately. In `test_accounts.py`, `id="5"` ties a case to example 5 of the spec.

## 6. Backups

```python
with lock(folder):
    back_up(folder, date.today())
    …
    uvicorn.run(create_app(DIST_DIR, folder / DATA_FILE), host=HOST, port=PORT)
```
This is the start of the app, in `__main__.py`. The copy is made before the app runs, so nothing can change meanwhile.

- **`with lock(folder)`** reserves the data while the code inside runs. A second start, or `./restore.sh`, finds it taken and stops. The system releases it even after a crash.
- **`back_up`** first checks that the data is not damaged. If the check or the copy fails, the app does not start.

```python
os.replace(partial, target)
```
In `backup.py`, each copy is written under a temporary name and renamed at the end. Renaming happens in one step, so a half-made copy never looks like a real one.

```python
def lock(folder: Path) -> Iterator[None]:
    …
    yield
```
A function with `@contextmanager` can be used in a `with`. The part before `yield` runs at the start, and the part after it at the end, also when something fails.

**What backups do not cover:** a broken, lost or stolen computer, and changes made since the last copy.

## 7. How the data stays private

| Protection | Where |
|---|---|
| Only this computer can connect: the address is always `127.0.0.1` | `HOST` in `__main__.py` |
| Another website cannot reach the app through your browser: unknown host names are refused | `TrustedHostMiddleware` in `app.py` |
| Real data never enters git | `data/` in `.gitignore` |
| Tests never use real data | `conftest.py` sets `MONEYBRIZ_DATA_DIR` to a temporary folder |
| Account and card numbers are not stored by accident: a nickname with 8 or more digits is refused, and so is a payee or note with 8 or more in a row | `_read_nickname` in `accounts.py`, `read_text` in `movements.py` |

There is no login, so anyone who uses your computer account can open the data file and its copies. A deleted account stays in the copies until newer ones replace them.

## 8. How to review a backend change

1. **Tests:** read them first. Do they match the spec's examples? Was any test removed or loosened?
2. **Money:** is it always whole cents? Look for `float`, `/` and `round`. Is ARS ever added to USD?
3. **Place:** are the rules in `accounts.py`, `movements.py`, `transfers.py` or `money.py`, and not in `app.py`, `views.py` or `storage.py`?
4. **Errors:** does each wrong input give a clear message, and leave the stored data unchanged?
5. **Privacy:** does anything print, log or return more than it needs to?
6. **Saved data:** did a table in `database.py` change? A new table is added by itself. A new column must also be in `ADDED_COLUMNS`.
7. **API:** if a model in `app.py` or `views.py` changed, was the client generated again? The `client` job in [CI](ci.md) checks this.
8. **Packages:** is there anything new in `pyproject.toml`? It needs a reason.

Useful questions for an AI agent:
- "Which test fails if I remove this line?"
- "What happens if two requests arrive at the same time?"
- "Which input would make this rule give a wrong amount?"

New words are in the [glossary](README.md#4-glossary).

**Official documentation:** [FastAPI](https://fastapi.tiangolo.com/tutorial/) · [Pydantic](https://docs.pydantic.dev/) · [SQLModel](https://sqlmodel.tiangolo.com/) · [pytest](https://docs.pytest.org/) · [uv](https://docs.astral.sh/uv/)
