# ◈ DataNexus 2.0

**A desktop database studio for exploring and managing MySQL without memorizing SQL.**

DataNexus combines a graphical database explorer, schema tools, editable row forms and an SQL console into one application. It began as a Tkinter project and has been rebuilt around a PySide6 interface and a separated MySQL service.

![DataNexus desktop workspace](docs/dashboard.png)

[Watch the offline demo](docs/demo.mp4) · [Schema screenshot](docs/schema.png) · [SQL editor screenshot](docs/sql-editor.png)

## Try it without a database

The app opens in a **read-only engineering lab demo** with sample electronics inventory and projects. Browse tables, search, inspect schemas, export displayed rows and run read-only SQLite-compatible sample queries. No MySQL server or password needed in demo mode.

## Features

- Database and table explorer with search and pagination.
- Create databases and tables with validated names and supported types.
- Add/modify/drop/rename columns, rename tables, and add primary or foreign keys.
- Insert records, edit and delete rows using complete primary keys; CSV batch import and displayed-result export.
- SQL editor with selected-table query preview, capped displayed results and in-memory session history.
- Configurable host, port, username and password; TLS certificate/hostname verification enabled by default.
- Parameterized generated data operations, transaction boundaries and connection cleanup.

## Quick start

**Requirements:** Python 3.11+ (tests use 3.11 and 3.12 in CI), Windows/macOS/Linux with a graphical desktop. Live MySQL mode requires a reachable MySQL 8 server and an authorized account.

```sh
git clone https://github.com/yogeshwaran932/DATANEXUS.git
cd DATANEXUS
python -m venv .venv
```

Activate it:

- Windows PowerShell: `.venv\Scripts\Activate.ps1`
- macOS/Linux: `source .venv/bin/activate`

```sh
python -m pip install -r requirements.txt
python main.py
```

The original `Main_DATANEXUS.py` filename remains a compatibility launcher.

### Connect a MySQL server

1. Start your own MySQL 8 server or use an authorized existing one.
2. Use a dedicated account with only the permissions needed for your intended databases; do not use root for everyday work.
3. Optionally initialize a disposable database by running [examples/sample_database.sql](examples/sample_database.sql) in an authorized MySQL client. It uses synthetic data.
4. Click **Connect MySQL**, enter the host, port, account and password. Certificate and hostname verification are enabled by default; an unverified connection is allowed only to loopback test servers after explicitly unchecking TLS verification.
5. Select a database and expand it to explore tables. Connect with the correct privileges to enable edits and schema changes.

For bulk insertion, [examples/components_import.csv](examples/components_import.csv) contains example rows matching the sample table's headers. Import accepts UTF-8 CSV (up to 10 MB / 10,000 rows). Export writes **the displayed result page**, not the entire database; NULL is written as an empty field and spreadsheet-formula-looking strings receive a leading apostrophe for safety.

## Architecture

```mermaid
flowchart TB
    UI["PySide6 UI · dashboard & dialogs"] --> SERVICE["Database service"]
    SERVICE --> VALIDATION["Identifier / DDL validation"]
    SERVICE --> MYSQL["MySQL Connector/Python"]
    MYSQL --> DB[("MySQL 8")]
    UI --> DEMO["Read-only offline sample"]
```

```text
main.py                     # Application entry point
Main_DATANEXUS.py           # Original-name compatibility entry
datanexus/
  database/                 # MySQL service, validation, offline demo
  ui/                       # Dashboard, dialogs, theme
examples/                   # Reproducible MySQL sample and CSV
tests/                      # Unit, Qt smoke and optional MySQL integration tests
docs/                       # Screenshots, recorded demo and design notes
.github/workflows/          # Test automation and Windows packaging
```

## Testing

```sh
python -m unittest discover -s tests -v
python -m compileall -q main.py Main_DATANEXUS.py datanexus tests
```

The GUI suite runs offscreen. The optional real-server suite requires a disposable MySQL instance and environment variables `DATANEXUS_MYSQL_TEST=1`, `MYSQL_HOST`, `MYSQL_PORT`, `MYSQL_USER`, `MYSQL_PASSWORD`. It creates and drops a randomly named isolated schema. **Never point it at production.** CI is configured for a disposable MySQL 8 service and a Windows executable build.

For a local Windows package, install PyInstaller and build in an activated Windows environment:

```powershell
python -m pip install pyinstaller
python -m PyInstaller --noconfirm --clean --windowed --name DataNexus --collect-all mysql.connector --hidden-import=_mysql_connector main.py
```

The executable will be in `dist/DataNexus/DataNexus.exe`. Windows installers and production-ready releases should only be distributed after testing on an actual target machine. See [Actions](https://github.com/yogeshwaran932/DATANEXUS/actions) for CI artifacts when available.

## Security and limitations

- Credentials are not saved by the app. Use a restricted account and verified TLS for remote servers.
- Generated SQL accepts ASCII identifiers (letters, digits, underscores) and a deliberately restricted set of common MySQL types. Use intentional manual SQL for unsupported identifiers or advanced DDL.
- The SQL console is not a sandbox for MySQL. It executes user-entered SQL under the account's real privileges; review the confirmation and run one statement at a time. MySQL DDL can implicitly commit. Never run untrusted SQL.
- Single-row edit/delete requires a complete primary key; primary/generated columns are excluded from edits. Use explicit SQL for binary fields.
- Imports commit as one batch for transactional tables such as InnoDB; nontransactional engines cannot be rolled back reliably.
- The demo uses synthetic data and SQLite only; it does not represent MySQL compatibility or benchmark performance. Real server tests are separate.
- Live queries currently execute synchronously; expensive queries or slow servers can temporarily block the UI. Use bounded queries and a test database.
- Credentials previously committed to Git history must be rotated/revoked separately; removing them from today's file does not erase historical copies.

See [engineering notes](docs/engineering-notes.md) for implementation and test scope.

## Author

**S. Yogeshwaran** · Electronics & Communication Engineering student

DataNexus is a learning and portfolio project; no production-readiness or performance claims are made.

## License

MIT for the DataNexus source code added in this version. Third-party dependencies retain their respective licenses.
