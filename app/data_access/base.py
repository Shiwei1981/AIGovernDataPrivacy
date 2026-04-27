# Base repository helpers.

from __future__ import annotations

from collections.abc import Iterable

from app.integrations.sql_client import SqlConnectionFactory


class SqlRepositoryBase:
    """Shared SQL repository helpers."""

    def __init__(self, connection_factory: SqlConnectionFactory) -> None:
        self._connection_factory = connection_factory

    def fetch_all(self, query: str, params: Iterable | None = None) -> list[dict]:
        """Return query rows as dictionaries."""

        with self._connection_factory.connect() as connection:
            cursor = connection.cursor()
            cursor.execute(query, list(params or []))
            columns = [column[0] for column in cursor.description]
            return [dict(zip(columns, row)) for row in cursor.fetchall()]

    def fetch_one(self, query: str, params: Iterable | None = None) -> dict | None:
        """Return the first row or none."""

        rows = self.fetch_all(query, params)
        return rows[0] if rows else None

    def execute(self, query: str, params: Iterable | None = None) -> int:
        """Execute a mutating query and return rowcount."""

        with self._connection_factory.connect() as connection:
            cursor = connection.cursor()
            cursor.execute(query, list(params or []))
            connection.commit()
            return cursor.rowcount
