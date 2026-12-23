"""Offline sample workspace. No server, credentials, or mutable database."""
from .service import Column, Result
from .validation import page_bounds

DATA = {
    "components": [
        (1, "ESP32-S3", "Microcontrollers", 12, 499.00, "In stock"),
        (2, "MPU6050", "Sensors", 25, 149.00, "In stock"),
        (3, "BMP280", "Sensors", 18, 189.00, "In stock"),
        (4, "A2212 brushless motor", "Propulsion", 8, 650.00, "Low stock"),
        (5, "SimonK 30A ESC", "Propulsion", 6, 799.00, "Low stock"),
        (6, "NEO-M8N", "Navigation", 4, 1199.00, "Low stock"),
        (7, "F450 frame", "Airframes", 3, 799.00, "Low stock"),
        (8, "10×4.5 propeller", "Propulsion", 32, 89.00, "In stock"),
        (9, "XT60 connector", "Power", 48, 35.00, "In stock"),
        (10, "3S LiPo 2200mAh", "Power", 10, 1499.00, "In stock"),
        (11, "SpeedyBee F405", "Flight controllers", 2, 3499.00, "Low stock"),
        (12, "OV2640 camera", "Sensors", 14, 399.00, "In stock"),
    ],
    "projects": [(1, "Electric Propulsion Vehicle", "Aerospace"), (2, "Self-deploying drone", "Embedded systems"),
                 (3, "RISC-V processor", "Digital design"), (4, "DataNexus", "Software")],
}
SCHEMA = {
    "components": [Column("id","int",False,True), Column("name","varchar(100)",False),
                   Column("category","varchar(80)",False), Column("quantity","int",False),
                   Column("price_inr","decimal(10,2)",False), Column("status","varchar(20)",False)],
    "projects": [Column("id","int",False,True), Column("name","varchar(100)",False), Column("discipline","varchar(80)",False)],
}
class DemoService:
    demo = True
    def ping(self): pass
    def databases(self): return ["engineering_lab"]
    def tables(self, database): return list(DATA)
    def columns(self, database, table): return SCHEMA[table]
    def browse(self, database, table, columns, search="", limit=100, offset=0):
        page_bounds(limit, offset)
        rows = [r for r in DATA[table] if any(search.lower() in str(v).lower() for v in r)]
        return Result([c.name for c in columns], rows[offset:offset+limit], truncated=len(rows)>offset+limit)

    def query(self, database, sql, max_rows=500):
        import sqlite3
        from contextlib import closing
        # SQLite is used for the demo only; the connected workspace runs actual MySQL.
        with closing(sqlite3.connect(":memory:")) as db:
            for table, schema in SCHEMA.items():
                names = ", ".join('"' + c.name + '"' for c in schema)
                db.execute(f'CREATE TABLE "{table}" ({names})')
                placeholders = ", ".join("?" for _ in schema)
                db.executemany(f'INSERT INTO "{table}" VALUES ({placeholders})', DATA[table])
            db.commit()
            db.set_authorizer(lambda op, *_: sqlite3.SQLITE_OK if op in (
                sqlite3.SQLITE_SELECT, sqlite3.SQLITE_READ, sqlite3.SQLITE_FUNCTION
            ) else sqlite3.SQLITE_DENY)
            # Bound execution work for queries against sample data.
            budget = [0]
            def progress():
                budget[0] += 1
                return int(budget[0] > 100)
            db.set_progress_handler(progress, 1000)
            cur = db.execute(sql)
            rows = cur.fetchmany(max_rows + 1)
            return Result([d[0] for d in cur.description], rows[:max_rows], truncated=len(rows)>max_rows)
