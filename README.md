# Simulated Academic Blockchain

A Flask application for managing academic records and recording selected record
events in a local, SHA-256 hash-linked chain. It includes administrator,
verifier, and student accounts; a record dashboard; and pages for browsing
blocks and transactions.

> **Scope:** This is an educational, single-server simulation. Data and blocks
> are stored in SQLite; there is no peer-to-peer network, consensus protocol,
> or guarantee that a privileged operator cannot alter the database.

## Features

- Admins can add and edit student records and manage user accounts.
- Verifiers can verify student records.
- Students can sign in to view their own record and related activity.
- Passwords are stored as one-way hashes.
- Student additions and verifications create linked block entries and audit
  events.
- The dashboard, block explorer, and transaction pages provide a browser UI.

## Architecture

The application is a small Flask monolith:

1. **HTTP routes and application setup (`app.py`)** handle login, role-aware
   pages, record management, verification, audit events, and application
   startup.
2. **Access-control decorators (`decorators.py`)** restrict administrator and
   verifier operations. Flask-Login manages authenticated user sessions.
3. **Database models (`models.py`)** represent users, student records, blocks,
   and audit events. SQLAlchemy persists them to SQLite.
4. **Extensions (`extensions.py`)** hold the SQLAlchemy and Flask-Migrate
   extension instances.
5. **Templates and static assets (`templates/`, `static/`)** render the
   server-side HTML interface and provide CSS and JavaScript.
6. **Schema migrations (`migrations/`)** contain Alembic revisions for
   creating and updating the database schema.

### Record and block flow

- When an administrator adds a student, the application saves the record,
  writes an audit event, and appends a block whose `previous_hash` refers to
  the preceding block.
- When a verifier verifies a student, the application updates the record and
  appends another block and audit event.
- Each block hash is calculated from its index, previous hash, timestamp,
  transaction type, data, and creator fields. These entries are stored in the
  same SQLite database as the records; this is a demonstration of hash linking,
  not a distributed blockchain.

## Project layout

```text
.
├── app.py                  # Flask app, routes, CLI commands, startup
├── decorators.py           # Role-based route decorators
├── extensions.py           # SQLAlchemy and Flask-Migrate instances
├── models.py               # User, StudentRecord, Block, AuditEvent models
├── requirements.txt        # Pinned Python dependencies
├── migrations/             # Alembic configuration and schema revisions
├── static/
│   ├── css/style.css        # Application styles
│   └── js/app.js            # Browser-side interactions
├── templates/               # Flask/Jinja HTML pages
├── instance/                # Local SQLite database (created at runtime)
├── backups/                 # Local database backups
└── logs/                    # Local logs, if configured
```

The `instance/`, `backups/`, and `logs/` directories contain local runtime
data and are excluded from version control.

## Requirements

- Git
- Python 3.10 or 3.11 recommended
- `pip` (included with standard Python installations)

## Install and run

### Windows (PowerShell)

```powershell
git clone https://github.com/satyompra8595/simulated-academic-blockchain.git
cd simulated-academic-blockchain
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python app.py
```

If PowerShell prevents virtual-environment activation, skip activation and use
the virtual environment's Python directly:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

### macOS or Linux

```bash
git clone https://github.com/satyompra8595/simulated-academic-blockchain.git
cd simulated-academic-blockchain
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python app.py
```

On startup, `python app.py` creates the database tables, a genesis block, and
default demo accounts if they do not already exist. The local database is
created at `instance/academic_data.db`. Open
[http://127.0.0.1:5000](http://127.0.0.1:5000) in your browser. Stop the
development server with `Ctrl+C`.

## Demo sign-in

The first run creates these demo accounts:

| Role | Username | Password |
| --- | --- | --- |
| Administrator | `admin` | `admin123` |
| Verifier | `verifier` | `verifier123` |

Change these passwords after signing in. Student accounts are initialized when
a student with an existing record first signs in using their enrollment number
and date of birth in `DDMMYYYY` format. This initial-password flow is for local
demonstration only.

## Configuration and security

- For local use, the app generates a random session secret when `SECRET_KEY`
  is not set. Existing sessions will become invalid after a restart.
- To provide a stable secret in PowerShell, set it before starting the app:

  ```powershell
  $env:SECRET_KEY = "replace-with-a-long-random-secret"
  python app.py
  ```

- On macOS or Linux:

  ```bash
  export SECRET_KEY="replace-with-a-long-random-secret"
  python app.py
  ```

- Do not commit real student information, database files, backups, or secrets.
- The built-in server runs with Flask debug mode enabled. Use it only for local
  development; do not expose it to the public internet or use the demo
  credentials in a deployment.

## Database migrations

For a fresh local database, running `python app.py` is the simplest setup.
Flask-Migrate is included for applying schema changes to an existing database.
To apply the checked-in migrations, activate the virtual environment and run:

```bash
flask --app app db upgrade
```

For an existing database created directly with `db.create_all()` and not yet
tracked by Alembic, follow the database-specific instructions in
[`migrations/README`](migrations/README) before upgrading.

## Account recovery commands

For an operator with access to the application environment, the Flask CLI
provides account recovery tools:

```bash
flask --app app list-accounts
flask --app app reset-account-password <username>
flask --app app recover-account
```

These commands prompt for replacement passwords; passwords cannot be recovered
in readable form.
