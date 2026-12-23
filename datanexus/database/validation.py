"""Construct safe MySQL identifiers and restricted DDL fragments."""
import re

_IDENTIFIER = re.compile(r"[A-Za-z_][A-Za-z0-9_]{0,63}\Z")
_TYPE = re.compile(
    r"(?:TINYINT|SMALLINT|INT|BIGINT|FLOAT|DOUBLE|BOOLEAN|DATE|DATETIME|TIMESTAMP|TEXT|BLOB|JSON"
    r"|VARCHAR\([1-9][0-9]{0,3}\)|CHAR\([1-9][0-9]{0,2}\)"
    r"|DECIMAL\([1-9][0-9]?,[0-9]{1,2}\))\Z"
)

def identifier(value: str) -> str:
    if not isinstance(value, str) or not _IDENTIFIER.fullmatch(value):
        raise ValueError("Names must be 1–64 ASCII letters, digits or underscores, starting with a letter or underscore.")
    return f"`{value}`"

def column_type(value: str) -> str:
    normalized = value.strip().upper().replace(" ", "")
    if not _TYPE.fullmatch(normalized):
        raise ValueError("Unsupported type. Use e.g. INT, VARCHAR(255), TEXT, DECIMAL(10,2), DATE.")
    if normalized.startswith("DECIMAL"):
        precision, scale = map(int, normalized[8:-1].split(","))
        if precision > 65 or scale > 30 or scale > precision:
            raise ValueError("DECIMAL precision or scale is outside MySQL limits.")
    if normalized.startswith("CHAR(") and int(normalized[5:-1]) > 255:
        raise ValueError("CHAR length cannot exceed 255.")
    return normalized

def qualified(database: str, table: str) -> str:
    return f"{identifier(database)}.{identifier(table)}"

def page_bounds(limit: int, offset: int):
    if not isinstance(limit, int) or not 1 <= limit <= 500 or not isinstance(offset, int) or offset < 0:
        raise ValueError("Invalid page size or offset.")
    return limit, offset
