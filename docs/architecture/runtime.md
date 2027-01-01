# Architecture: runtime

What happens while MoneyBriz runs, and where it runs. The parts are described in [Structure](structure.md).

1. [Starting the app](#1-starting-the-app)
2. [Saving an account](#2-saving-an-account)
3. [Restoring a backup](#3-restoring-a-backup)
4. [Where it runs](#4-where-it-runs)

## 1. Starting the app
`./start.sh` checks the tools, installs what is missing and builds the page. Then it starts Python, which does this:

```mermaid
flowchart TB
    start(["Python starts"]) --> lock{"Is the data<br>already in use?"}
    lock -->|yes| running["Stop: MoneyBriz<br>is already running"]
    lock -->|"no, reserve it"| exists{"Is there<br>a data file?"}
    exists -->|no| update
    exists -->|yes| healthy{"Is it readable?"}
    healthy -->|no| damaged["Stop: explain, and name<br>the restore command"]
    healthy -->|yes| needed{"Is there a copy from today,<br>or has nothing changed?"}
    needed -->|yes| update
    needed -->|no| copy{"Make a copy.<br>Did it work?"}
    copy -->|no| damaged
    copy -->|"yes, keep the newest 5"| update["Add the tables or columns<br>that are missing"]
    update --> serve(["Serve the page<br>on 127.0.0.1:8000"])
```

- **The lock** is held until the app stops. The operating system releases it even after a crash, so it can't get stuck.
- **The copy is made before the app serves the page,** so the data can't change halfway through.
- **A data file from an older version is updated in one step.** SQLite completes it or undoes it, so a crash leaves the file as it was and the next start tries again. A restored older copy is updated the same way.
- **The update doesn't make a copy of its own.** If today's copy already exists, changes made after it are only in the data file.
- **If there is no data file but there are copies,** the app starts empty, and the terminal explains how to go back to a copy.

## 2. Saving an account

```mermaid
sequenceDiagram
    actor person as Household member
    participant page as Page
    participant app as app.py
    participant rules as accounts.py
    participant storage as storage.py

    person->>page: Fills in the form and saves
    page->>app: POST /api/accounts, with the text as typed
    app->>storage: Which nicknames are in use?
    storage-->>app: Nicknames
    app->>rules: Check every field
    alt Something is wrong
        rules-->>app: One message per wrong field
        app-->>page: 400 with the messages
        page-->>person: Shows them and moves to the first wrong field
    else All correct
        rules-->>app: A checked account, in cents
        app->>storage: Save it
        storage-->>app: The saved account
        app-->>page: 201 with the account
        page->>app: GET /api/accounts
        app-->>page: The full list and its totals, ready to display
        page-->>person: Closes the form and shows the list
    end
```

- **Two saves at the same moment** could both pass the nickname check. The database then refuses the second one, and the person sees the same "already used" message.
- **Editing** follows the same steps with `PUT`. The backend first checks that the account still exists, because it may have been deleted in another tab.
- **Movements** follow the same steps too, with the rules in `movements.py`. **Transfers** use `transfers.py`, and save both halves at once: if the app stops halfway, neither is saved.
- **Some checks depend on other saved data.** For example, an account's type can't change if it has movements. In those cases `storage.py` reserves the data first, then calls the rules, then saves. Another tab has to wait, so nothing can change between the check and the save.
- **If two tabs edit the same account,** the last save wins, without a warning.
- **If the app has stopped,** the form stays open with a message, and nothing typed is lost.

## 3. Restoring a backup

```mermaid
sequenceDiagram
    actor owner as Owner
    participant restore as restore.py
    participant backup as backup.py
    participant files as data/

    owner->>restore: ./restore.sh
    restore->>backup: Reserve the data
    alt The app is running
        backup-->>restore: Already in use
        restore-->>owner: Stop the app first. Nothing changed
    else The data is free
        restore->>backup: List the copies
        backup->>files: Read and check each copy
        restore-->>owner: Shows the copies, newest first
        owner->>restore: Chooses a number
        restore->>backup: Restore that copy
        backup->>files: Save the current data
        backup->>files: Replace it with the copy
        restore-->>owner: Done. Start the app again
    end
```

- **The current data is saved first,** even if it is damaged, so a restore can be undone.
- **Each copy is written under a temporary name,** checked, and then renamed in one step. A half-made copy never looks like a real one.
- **Pressing only Enter** cancels, and a damaged copy can't be chosen.

## 4. Where it runs

```mermaid
flowchart LR
    subgraph computer["Household computer: Linux or macOS"]
        browser["<b>Browser</b>"]
        python["<b>Python process</b><br>Listens on 127.0.0.1:8000"]
        repo["<b>Repo folder</b><br>Code and built page"]
        data[("<b>data/</b><br>Real data and copies<br>Not in git")]
    end
    subgraph github["GitHub, public"]
        remote["<b>Repository</b>"]
        ci["<b>GitHub Actions</b><br>5 checks per pull request"]
    end
    other["Other devices"]

    browser --> python
    python --> repo
    python --> data
    repo <-->|"code only, through git"| remote
    remote --> ci
    other -.-x|refused| python
```

- **There is no separate production environment.** The household uses the version in the repo folder, and updates it with `git pull` and `./start.sh`.
- **CI only checks the code.** It never deploys anything, and it only sees made-up data. The [CI guide](../guides/ci.md) explains the five checks.
- **Windows is not supported:** the lock uses a Linux and macOS feature. It has been used on Linux; macOS hasn't been tried.
- **Another data folder** can be set with `MONEYBRIZ_DATA_DIR`. Tests use this to stay away from real data.
