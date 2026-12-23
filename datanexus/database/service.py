"""MySQL service, separate from Qt and usable in headless tests."""
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Callable
from .validation import identifier, qualified, column_type, page_bounds

@dataclass(frozen=True)
class ConnectionConfig:
    host: str
    port: int
    user: str
    password: str = field(repr=False)
    tls: bool = True

@dataclass
class Result:
    columns: list[str]
    rows: list[tuple]
    affected: int = 0
    truncated: bool = False

@dataclass(frozen=True)
class Column:
    name: str
    sql_type: str
    nullable: bool
    primary: bool = False
    extra: str = ""
    default: object = None

@dataclass(frozen=True)
class NewColumn:
    name: str
    sql_type: str
    nullable: bool = True
    primary: bool = False
    auto_increment: bool = False

class MySQLService:
    demo = False
    def __init__(self, config: ConnectionConfig, connector: Callable | None = None):
        self.config = config
        self._connector = connector

    def _connect(self, database=None):
        if not self.config.tls and self.config.host.lower() not in ("localhost", "127.0.0.1", "::1"):
            raise ValueError("Unverified connections are limited to loopback test servers.")
        connector = self._connector
        if connector is None:
            from mysql.connector import connect
            connector = connect
        kwargs = dict(host=self.config.host, port=self.config.port, user=self.config.user,
                      password=self.config.password, connection_timeout=8,
                      autocommit=False, ssl_disabled=not self.config.tls)
        if self.config.tls:
            kwargs.update(ssl_verify_cert=True, ssl_verify_identity=True)
        if database:
            kwargs["database"] = database
        return connector(**kwargs)

    @contextmanager
    def _cursor(self, database=None, write=False):
        conn = self._connect(database)
        cursor = None
        try:
            cursor = conn.cursor()
            yield cursor
            if write:
                conn.commit()
        except BaseException:
            if write:
                conn.rollback()
            raise
        finally:
            try:
                if cursor is not None:
                    cursor.close()
            finally:
                conn.close()

    def ping(self):
        with self._cursor() as cur:
            cur.execute("SELECT 1")
            cur.fetchone()

    def databases(self):
        with self._cursor() as cur:
            cur.execute("SHOW DATABASES")
            return [row[0] for row in cur.fetchall()]

    def tables(self, database):
        with self._cursor() as cur:
            cur.execute(f"SHOW FULL TABLES FROM {identifier(database)} WHERE Table_type = 'BASE TABLE'")
            return [row[0] for row in cur.fetchall()]

    def columns(self, database, table):
        with self._cursor() as cur:
            cur.execute(f"SHOW COLUMNS FROM {qualified(database, table)}")
            return [Column(r[0], r[1], r[2] == "YES", r[3] == "PRI", r[5] or "", r[4]) for r in cur.fetchall()]

    def browse(self, database, table, columns, search="", limit=100, offset=0):
        page_bounds(limit, offset)
        if not columns:
            raise ValueError("Table has no columns.")
        names = [identifier(c.name) for c in columns]
        where = ""
        params = []
        if search:
            where = " WHERE " + " OR ".join(f"CAST({name} AS CHAR) LIKE %s" for name in names)
            params.extend([f"%{search}%"] * len(names))
        order = [identifier(c.name) for c in columns if c.primary] or names
        query = f"SELECT {', '.join(names)} FROM {qualified(database, table)}{where} ORDER BY {', '.join(order)} LIMIT %s OFFSET %s"
        with self._cursor() as cur:
            cur.execute(query, tuple(params + [limit + 1, offset]))
            rows = cur.fetchall()
            return Result([c.name for c in columns], rows[:limit], truncated=len(rows) > limit)

    def create_database(self, name):
        with self._cursor(write=True) as cur:
            cur.execute(f"CREATE DATABASE {identifier(name)}")

    @staticmethod
    def _column_sql(col):
        typ = column_type(col.sql_type)
        if col.auto_increment and (not col.primary or typ not in {"INT", "BIGINT", "SMALLINT", "TINYINT"}):
            raise ValueError("AUTO_INCREMENT requires an integer primary key.")
        return f"{identifier(col.name)} {typ}" + (" NOT NULL" if col.primary or not col.nullable else " NULL") + (" AUTO_INCREMENT" if col.auto_increment else "")

    def create_table(self, database, table, columns):
        if not columns or len(columns) > 100 or len({c.name.lower() for c in columns}) != len(columns):
            raise ValueError("Provide 1–100 uniquely named columns.")
        definitions = [self._column_sql(c) for c in columns]
        keys = [identifier(c.name) for c in columns if c.primary]
        if keys:
            definitions.append(f"PRIMARY KEY ({', '.join(keys)})")
        if sum(c.auto_increment for c in columns) > 1:
            raise ValueError("Only one AUTO_INCREMENT column is permitted.")
        with self._cursor(write=True) as cur:
            cur.execute(f"CREATE TABLE {qualified(database, table)} ({', '.join(definitions)}) ENGINE=InnoDB")

    def alter(self, database, table, action, **values):
        target = qualified(database, table)
        if action == "add":
            fragment = "ADD COLUMN " + self._column_sql(values["column"])
        elif action == "modify":
            fragment = "MODIFY COLUMN " + self._column_sql(values["column"])
        elif action == "drop":
            fragment = "DROP COLUMN " + identifier(values["name"])
        elif action == "rename_column":
            fragment = f"RENAME COLUMN {identifier(values['name'])} TO {identifier(values['new_name'])}"
        elif action == "rename_table":
            fragment = "RENAME TO " + qualified(database, values["new_name"])
        elif action == "primary":
            fragment = "ADD PRIMARY KEY (" + identifier(values["name"]) + ")"
        elif action == "foreign":
            fragment = (f"ADD FOREIGN KEY ({identifier(values['name'])}) REFERENCES "
                        f"{qualified(database, values['ref_table'])} ({identifier(values['ref_column'])})")
        else:
            raise ValueError("Unsupported ALTER action.")
        with self._cursor(write=True) as cur:
            cur.execute(f"ALTER TABLE {target} {fragment}")

    def insert(self, database, table, rows):
        if not rows:
            raise ValueError("No rows supplied.")
        names = list(rows[0])
        if not names or any(set(row) != set(names) for row in rows):
            raise ValueError("All inserted rows must use the same columns.")
        query = (f"INSERT INTO {qualified(database, table)} ({', '.join(map(identifier, names))}) "
                 f"VALUES ({', '.join(['%s'] * len(names))})")
        with self._cursor(write=True) as cur:
            cur.executemany(query, [tuple(row[name] for name in names) for row in rows])
            return cur.rowcount

    @staticmethod
    def _key_predicate(key, schema):
        required = {col.name for col in schema if col.primary}
        if not required or set(key) != required or any(value is None for value in key.values()):
            raise ValueError("A complete, non-null primary key is required.")
        return " AND ".join(f"{identifier(name)} = %s" for name in key), list(key.values())

    def update(self, database, table, key, changes, schema):
        predicate, params = self._key_predicate(key, schema)
        if not changes:
            raise ValueError("No fields supplied.")
        editable = {c.name for c in schema if not c.primary and "GENERATED" not in c.extra.upper()}
        if not set(changes) <= editable:
            raise ValueError("Primary or generated columns cannot be edited through the row form.")
        assignment = ", ".join(f"{identifier(name)} = %s" for name in changes)
        with self._cursor(write=True) as cur:
            cur.execute(f"UPDATE {qualified(database, table)} SET {assignment} WHERE {predicate}",
                        tuple(changes.values()) + tuple(params))
            return cur.rowcount

    def delete(self, database, table, key, schema):
        predicate, params = self._key_predicate(key, schema)
        with self._cursor(write=True) as cur:
            cur.execute(f"DELETE FROM {qualified(database, table)} WHERE {predicate}", tuple(params))
            return cur.rowcount

    def query(self, database, sql, max_rows=500):
        """Run intentionally entered SQL. Server account permissions remain authoritative."""
        if not sql.strip():
            raise ValueError("Enter a SQL statement.")
        # Explicit confirmation is required by the UI for every manually entered query.
        with self._cursor(database, write=True) as cur:
            cur.execute(sql)
            if cur.description:
                columns = [c[0] for c in cur.description]
                rows = cur.fetchmany(max_rows + 1)
                truncated = len(rows) > max_rows
                # Drain before commit/close; retain only the visible page.
                while cur.fetchmany(1000):
                    pass
                result = Result(columns, rows[:max_rows], truncated=truncated)
            else:
                result = Result([], [], affected=cur.rowcount)
            # Connector versions can accept batches. Refuse and roll back where possible.
            # MySQL DDL may auto-commit: user is warned before every query.
            if cur.nextset():
                raise ValueError("Run one SQL statement at a time. Earlier DDL may already have committed.")
            return result
