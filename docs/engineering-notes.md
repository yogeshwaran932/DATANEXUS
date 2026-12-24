# DataNexus engineering notes

## Purpose

Lower the barrier to exploring a MySQL database by mapping common operations to graphical forms, while retaining access to raw SQL for advanced users.

## Design decisions

- PySide6 Essentials for native desktop widgets and a coherent dark theme.
- One shared MySQL service for all generated operations; no hard-coded root account or password.
- A fresh connection for each operation, with cursor and connection cleanup in a context manager; commits/rollbacks for writes.
- Parameter binding for values and deliberately narrow identifier/type validation for SQL fragments.
- Complete primary-key predicates for edit and delete; explicit confirmation for destructive operations and manual SQL.
- Verified TLS by default; the GUI permits disabling verification only on loopback.
- Read-only demo for first-time visitors, useful even without MySQL. Sample prices/stock are illustrative, not market or inventory facts.
- Query history is held in application memory. Switching sessions clears history.

## Acceptance checklist

| Scenario | Evidence |
|---|---|
| Launch offline without credentials | Qt offscreen smoke test and dashboard screenshot |
| Search, browse, inspect schema, run a demo SELECT | Automated demo and Qt tests |
| Generated SQL and validated DDL | Mock-connector unit tests |
| Successful batch commit, rollback and resource cleanup | Unit tests plus optional live-server integration test |
| Create/insert/update/delete/alter on a real server | Optional isolated MySQL integration test configured in CI |
| Windows packaging | Workflow builds a PyInstaller folder artifact on a Windows runner |

## Next steps

Real-server compatibility and packaging must be verified by successful CI runs before claiming a production release. Future work: background workers and cancellable queries, user-selectable CA certificates, data type-aware row editors, richer SQL highlighting and explain plans, installer/code-signing, and accessibility checks on native desktops.

## Demo recording

The video is a short sequence of captured states from the actual offscreen Qt application running its sample workspace, not a mockup. It illustrates the data, search, schema and SQL editor views. Synthetic values are used throughout.
