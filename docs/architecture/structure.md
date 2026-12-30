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
        page["<b>Page</b><br>React, in the browser<br>Shows accounts and sends what was typed"]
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
        app["<b>app.py</b><br>The API"]
        storage["<b>storage.py</b><br>Saves and loads accounts"]
        backup["<b>backup.py</b><br>Copies, restores and locks the data"]
    end
    subgraph rules["Rules"]
        accounts["<b>accounts.py</b><br>What is valid, what is debt"]
        money["<b>money.py</b><br>Amounts and cents"]
    end

    main --> app
    main --> backup
    restore --> main
    restore --> backup
    export --> app
    app --> storage
    app --> accounts
    app --> money
    storage --> accounts
    accounts --> money
```

**The rule:** arrows never go from the rules to anything outside them. `accounts.py` and `money.py` may not import web or database code. `backend/tests/test_architecture.py` fails if they do.

Two details that the diagram can't show:
- `backup.py` imports nothing from the app, but it counts the rows of the `account` table to check that a copy is usable. If that table is renamed, `backup.py` must change too.
- `restore.py` imports `__main__.py` only to find the data folder.

The [backend guide](../guides/backend.md#2-what-each-backend-file-is-for) explains each file.

## 3. Inside the page
An arrow means "uses". These files are in `frontend/src/`.

```mermaid
flowchart TB
    main["<b>main.tsx</b><br>Starts React"]
    app["<b>App</b><br>Loads the accounts"]
    list["<b>AccountList</b><br>One table per currency"]
    edit["<b>EditAccount</b><br>Edit dialog of a row"]
    delete["<b>DeleteAccount</b><br>Asks, then deletes"]
    form["<b>AccountForm</b><br>Adds or edits"]
    date["<b>DateField</b><br>Date and calendar"]
    client["<b>client/</b><br>Generated from the API"]

    main --> app
    app --> list
    app --> form
    list --> edit
    edit --> form
    edit --> delete
    form --> date
    app -->|list| client
    form -->|"create, update"| client
    delete -->|delete| client
```

- **Left out of the diagram:** all these components except `main.tsx` also use the buttons, dialogs and fields in `components/ui/`, which came from shadcn/ui. `AccountList` and `EditAccount` use the client only for its types.
- **State:** `App` holds the list of accounts. After any change it asks the API for the list again, so the page never guesses what was saved.
- **The one calculation here:** `DateField` reads the typed date to open the calendar in the right month. The backend still decides whether the date is valid.

The [frontend guide](../guides/frontend.md#3-reading-the-pages-code) explains the code.

## 4. The API between them

| Request | Does | Answers |
|---|---|---|
| `GET /api/accounts` | Lists the accounts, sorted and ready to display | 200 |
| `POST /api/accounts` | Adds an account | 201, or 400 with one message per wrong field |
| `PUT /api/accounts/{account_id}` | Changes an account | 200, 400, or 404 if it no longer exists |
| `DELETE /api/accounts/{account_id}` | Deletes an account, or does nothing if it is already gone | 204 |
| `GET /api/message` | Says that the app is running. The end-to-end tests wait for it | 200 |

A request that doesn't have the expected shape gets FastAPI's own 422 answer. The page never sends one.

**How both sides stay in agreement**
1. FastAPI describes the API in `frontend/openapi.json`.
2. `openapi-ts` turns that file into TypeScript code in `frontend/src/client/`.
3. CI repeats both steps, and fails if the result differs from what was committed.

The API has no version number, because the page and the backend are always released together.

## 5. Data model
There is one table so far.

```mermaid
erDiagram
    account {
        INTEGER id PK "Never reused after a deletion"
        VARCHAR nickname "As typed, without spaces around it"
        VARCHAR nickname_key UK "For finding duplicates"
        VARCHAR type "savings or credit_card"
        VARCHAR currency "ARS or USD"
        BIGINT opening_balance_cents "Whole cents, can be negative"
        DATE opening_date "Balance at the end of this day"
    }
```

- **Every field is required.**
- **The sign of the balance depends on the type.** Positive means money available in a savings account, and money owed on a credit card.
- **`nickname_key`** is the nickname in a form that ignores capitals. It is unique, so the database itself refuses a duplicate.
- **The database doesn't check `type` or `currency`.** The rules in `accounts.py` do, before anything is saved.
- **The balance shown is the opening balance.** Current balances need movements, which arrive in slice 2.

The table is defined in `backend/src/moneybriz/storage.py`. Nothing updates existing data files if it changes: see [known gaps](quality-and-risks.md#4-known-gaps-and-technical-debt).
