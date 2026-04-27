# SQL helper functions.

from __future__ import annotations

from datetime import datetime, timezone


def quote_identifier(value: str) -> str:
    """Quote an identifier for SQL Server."""

    return f"[{value.replace(']', ']]')}]"


def qualified_table(schema_name: str, table_name: str) -> str:
    """Return a quoted schema-qualified table name."""

    return f"{quote_identifier(schema_name)}.{quote_identifier(table_name)}"


def utc_now() -> datetime:
    """Return the current UTC time."""

    return datetime.now(timezone.utc)
