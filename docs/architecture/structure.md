# Architecture: structure

The parts of MoneyBriz, from the largest to the smallest. Start with the [overview](README.md) if you haven't read it.

1. [The running parts](#1-the-running-parts)
2. [Inside the backend](#2-inside-the-backend)
3. [Inside the page](#3-inside-the-page)
4. [The API between them](#4-the-api-between-them)
5. [Data model](#5-data-model)

## 1. The running parts

```mermaid
flowchart TB
    person["<b>Household member</b>"]

    subgraph computer["Household computer"]
        page["<b>Page</b><br>React, in the browser<br>Shows accounts and movements,<br>and sends what was typed"]
        backend["<b>Backend</b><br>Python, FastAPI<br>Checks, calculates and saves"]
        restore["<b>Restore command</b><br>Python, in the terminal<br>Goes back to a copy"]
        data[("<b>Data file</b><br>SQLite<br>data/moneybriz.db")]
        copies[("<b>Copies</b><br>SQLite<br>data/backups/")]
    end

    person -->|uses| page
    page -->|"HTTP and JSON, on 127.0.0.1:8000"| backend
    backend -->|"reads and writes"| data
    backend -->|"copies the data at startup"| copies
    restore -->|"reads a copy, saves the current data"| copies
    restore -->|replaces| data
```

- **The page** is a set of plain files that the backend serves. It holds no rules and stores nothing in the browser.
- **The backend** is one Python process. It is the only part that changes the data while the app runs.
- **The restore command** is a separate program that refuses to run while the app is running. A [lock](runtime.md#1-starting-the-app) guarantees this.

## 2. Inside the backend
An arrow means "imports". All these files are in `backend/src/moneybriz/`.

```mermaid
flowchart TB
    subgraph start["Entry points"]
        main["<b>__main__.py</b><br>Starts the app"]
        restore["<b>restore.py</b><br>Asks which copy to restore"]
        export["<b>export_openapi.py</b><br>Writes the API description"]
    end
    subgraph edges["Web and files"]
        app["<b>app.py</b><br>The API: requests and errors"]
        views["<b>views.py</b><br>What the API sends back"]
        storage["<b>storage.py</b><br>Saves and loads accounts,<br>movements and transfers"]
        database["<b>database.py</b><br>The tables, and updates<br>of older data files"]
        backup["<b>backup.py</b><br>Copies, restores and locks the data"]
    end
    subgraph rules["Rules"]
        transfers["<b>transfers.py</b><br>Money between two accounts"]
        movements["<b>movements.py</b><br>Movements and current balance"]
        accounts["<b>accounts.py</b><br>What is valid, what is debt"]
        money["<b>money.py</b><br>Amounts and cents"]
    end

    main --> app
    main --> backup
    restore --> main
    restore --> backup
    export --> app
    app --> views
    app --> storage
    app --> movements
    app --> accounts
    app --> transfers
    views --> database
    views --> transfers
    views --> movements
    views --> accounts
    views --> money
    storage --> database
    storage --> transfers
    storage --> movements
    storage --> accounts
    transfers --> movements
    transfers --> accounts
    movements --> accounts
    movements --> money
    accounts --> money
```

**The rule:** arrows never go from the rules to anything outside them. `transfers.py`, `movements.py`, `accounts.py` and `money.py` may not import web or database code. `backend/tests/test_architecture.py` fails if they do. It also checks that `views.py` doesn't import FastAPI or the database library.

Two details that the diagram can't show:
- `backup.py` imports nothing from the app, but it counts the rows of the `account` table to check that a copy is usable. If that table is renamed, `backup.py` must change too.
- `restore.py` imports `__main__.py` only to find the data folder.

The [backend guide](../guides/backend.md#2-what-each-backend-file-is-for) explains each file.

## 3. Inside the page
An arrow means "uses". These files are in `frontend/src/`.

```mermaid
flowchart TB
    main["<b>main.tsx</b><br>Starts React"]
    app["<b>App</b><br>Chooses the page from the address"]

    subgraph accounts["Accounts"]
        accountsPage["<b>AccountsPage</b><br>Loads the accounts"]
        list["<b>AccountList</b><br>One table and total per currency"]
        edit["<b>EditAccount</b><br>Edit dialog of a row"]
        form["<b>AccountForm</b><br>Adds or edits"]
    end

    subgraph movements["Movements"]
        accountPage["<b>AccountPage</b><br>Loads one account"]
        movementList["<b>MovementList</b><br>One table of movements<br>and balances"]
        editMovement["<b>EditMovement</b><br>Edit dialog of a row"]
        movementForm["<b>MovementForm</b><br>Adds or edits,<br>also transfers"]
        movementFields["<b>MovementFields</b><br>Payee and category"]
        transferFields["<b>TransferFields</b><br>From and To"]
        locked["<b>LockedMovement</b><br>What the bank confirmed"]
    end

    subgraph shared["Shared"]
        delete["<b>DeleteQuestion</b><br>Asks, then deletes"]
        date["<b>DateField</b><br>Date and calendar"]
    end

    main --> app
    app --> accountsPage
    app --> accountPage
    accountsPage --> list
    accountsPage --> form
    list --> edit
    edit --> form
    edit --> delete
    form --> date
    accountPage --> movementList
    accountPage --> movementForm
    movementList --> editMovement
    editMovement --> movementForm
    editMovement --> delete
    movementForm --> date
    movementForm --> movementFields
    movementForm --> transferFields
    movementForm --> locked
```

- **Two pages, one program.** `App` reads the end of the address: `#/accounts/3` is account 3, and anything else is the list. The part after `#` never reaches the backend.
- **Left out of the diagram:**
  - The generated `client/`. The two pages use it to load, the two forms and `ReconciledBox` to save, and the two edit dialogs to delete.
  - Small shared pieces: `Balance`, `Choice`, `FieldError`, `SelectField`, `ReconciledBox`, `describe.ts` and `typeNames.ts`.
  - The buttons, dialogs and fields in `components/ui/`, which came from shadcn/ui.
- **State:** `AccountsPage` holds the list with its totals, and `AccountPage` holds one account with its movements. After any change they ask the API again, so the page never guesses what was saved.
- **The one calculation here:** `DateField` reads the typed date to open the calendar in the right month. The backend still decides whether the date is valid.

The [frontend guide](../guides/frontend.md#3-reading-the-pages-code) explains the code.

## 4. The API between them

| Request | Does | Answers |
|---|---|---|
| `GET /api/accounts` | Lists the accounts, sorted, with one total per currency, all ready to display | 200 |
| `POST /api/accounts` | Adds an account | 201, or 400 with one message per wrong field |
| `GET /api/accounts/{account_id}` | Gives one account with its upcoming and past movements, in order, and the balance after each one. Also the accounts to choose in a transfer | 200, or 404 |
| `PUT /api/accounts/{account_id}` | Changes an account | 200, 400, or 404 if it no longer exists |
| `DELETE /api/accounts/{account_id}` | Deletes an account, or does nothing if it is already gone | 204, or 409 if it has movements |
| `POST /api/accounts/{account_id}/movements` | Adds a movement | 201, 400, or 404 if the account no longer exists |
| `POST /api/accounts/{account_id}/transfers` | Adds a transfer between this account and another | 201, 400, or 404 if the account no longer exists |
| `PUT /api/movements/{movement_id}` | Changes a movement. With `?convert=true`, turns a transfer into a movement | 200, 400, 404, or 409 if it is reconciled or not of the expected kind |
| `PUT /api/movements/{movement_id}/transfer` | Changes a transfer, from either half. With `?convert=true`, turns a movement into a transfer | 200, 400, 404, or 409 if it is reconciled or not of the expected kind |
| `PUT /api/movements/{movement_id}/reconciled` | Marks a movement as reconciled, or removes the mark | 200, 404, or 409 if it is upcoming |
| `DELETE /api/movements/{movement_id}` | Deletes a movement, or both halves of a transfer. Does nothing if it is already gone | 204, or 409 if it is reconciled |
| `GET /api/movement-options` | Lists the categories and the payees used before | 200 |
| `GET /api/message` | Says that the app is running. The end-to-end tests wait for it | 200 |

A request that doesn't have the expected shape gets FastAPI's own 422 answer. The page never sends one.

**How both sides stay in agreement**
1. FastAPI describes the API in `frontend/openapi.json`.
2. `openapi-ts` turns that file into TypeScript code in `frontend/src/client/`.
3. CI repeats both steps, and fails if the result differs from what was committed.

The API has no version number, because the page and the backend are always released together.

## 5. Data model
There are two tables. An account has any number of movements, and each movement belongs to one account.

```mermaid
erDiagram
    account ||--o{ movement : has
    account {
        INTEGER id PK "Never reused after a deletion"
        VARCHAR nickname "As typed, without spaces around it"
        VARCHAR nickname_key UK "For finding duplicates"
        VARCHAR type "savings or credit_card"
        VARCHAR currency "ARS or USD"
        BIGINT opening_balance_cents "Whole cents, can be negative"
        DATE opening_date "Balance at the end of this day"
    }
    movement {
        INTEGER id PK "Never reused after a deletion"
        INTEGER account_id FK "The account it belongs to"
        VARCHAR direction "money_out or money_in"
        DATE date "Counts from this day on"
        BIGINT amount_cents "Whole cents, always more than zero"
        VARCHAR payee "Who was paid, or who paid. Empty in a transfer"
        VARCHAR category "One from the list for its direction, or Transfer"
        VARCHAR note "Empty if there is none"
        BOOLEAN reconciled "Checked against the bank's statement"
        INTEGER transfer_id "The same in both halves of a transfer, or NULL"
    }
```

- **Every field is required,** except `transfer_id`.
- **The sign of the balance depends on the type.** Positive means money available in a savings account, and money owed on a credit card.
- **`nickname_key`** is the nickname in a form that ignores capitals. It is unique, so the database itself refuses a duplicate.
- **The database doesn't check `type`, `currency`, `direction` or `category`.** The rules do, before anything is saved.
- **No balance is stored,** neither the current one nor the one after each movement. They are calculated each time from the opening balance and the movements, so they can't disagree with them.
- **A transfer is two movements,** one in each account: money out of one and money in to the other. Both have the same `transfer_id`, date, amount and note. `storage.py` always writes them in the same save ([A18](../decisions/002b-transfers.md#a18)).
- **The other account's name isn't stored in a transfer.** "To Visa" is made when the list is shown, so it follows a new nickname.
- **If either half of a transfer is reconciled,** its accounts, date and amount are locked, and it can't be deleted or turned into a movement.
- **Turning a movement into a transfer** adds the other half. Turning it back deletes the other half, and the one in the open page stays.
- **A reconciled movement is partly locked.** The rules refuse a new direction, date or amount, and `storage.py` refuses to delete it. An upcoming movement can't be marked.
- **The database refuses to delete an account that has movements.** The app checks first, to explain why. SQLite needs `PRAGMA foreign_keys = ON` for this, on each connection.

Both tables are defined in `backend/src/moneybriz/database.py`. When the app starts, it adds a missing table, and the `reconciled` and `transfer_id` columns if the data file is from before they existed. See [Starting the app](runtime.md#1-starting-the-app).
