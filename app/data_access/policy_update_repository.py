# Policy update repository.

from __future__ import annotations

from app.data_access.base import SqlRepositoryBase
from app.data_access.schema_baseline import (
    COLUMN_CLASSIFICATION,
    COLUMN_CLASSIFICATION_ID,
    COLUMN_ENTRA_GROUP_ID,
    COLUMN_ENTRA_GROUP_NAME,
    COLUMN_ID,
    COLUMN_VISIBILITY_CODE,
    COLUMN_VISIBILITY_CODE_ID,
    SCHEMA_NAME,
    TABLE_CLASSIFICATION,
    TABLE_ENTRA_GROUP_NAME,
    TABLE_VISIBILITY_CODE,
    TABLE_VISIBILITY_POLICY,
)
from app.data_access.sql_helpers import qualified_table, quote_identifier


class PolicyUpdateRepository(SqlRepositoryBase):
    """Repository for website policy updates."""

    def resolve_classification_id(self, classification: str) -> str | None:
        """Return a classification ID."""

        row = self.fetch_one(
            f"SELECT {quote_identifier(COLUMN_ID)} AS id FROM {qualified_table(SCHEMA_NAME, TABLE_CLASSIFICATION)} "
            f"WHERE {quote_identifier(COLUMN_CLASSIFICATION)} = ?",
            [classification],
        )
        return None if row is None else str(row["id"])

    def resolve_entra_group_id(self, entra_group_name: str) -> str | None:
        """Return an Entra group ID."""

        row = self.fetch_one(
            f"SELECT {quote_identifier(COLUMN_ID)} AS id FROM {qualified_table(SCHEMA_NAME, TABLE_ENTRA_GROUP_NAME)} "
            f"WHERE {quote_identifier(COLUMN_ENTRA_GROUP_NAME)} = ?",
            [entra_group_name],
        )
        return None if row is None else str(row["id"])

    def resolve_visibility_code_id(self, visibility_code: str) -> str | None:
        """Return a visibility code ID."""

        row = self.fetch_one(
            f"SELECT {quote_identifier(COLUMN_ID)} AS id FROM {qualified_table(SCHEMA_NAME, TABLE_VISIBILITY_CODE)} "
            f"WHERE {quote_identifier(COLUMN_VISIBILITY_CODE)} = ?",
            [visibility_code],
        )
        return None if row is None else str(row["id"])

    def get_current_policy_rows(self, classification_id: str, entra_group_id: str) -> list[dict]:
        """Return candidate policy rows for a classification/group pair."""

        query = f"""
            SELECT p.{quote_identifier(COLUMN_ID)} AS id, v.{quote_identifier(COLUMN_VISIBILITY_CODE)} AS visibility_code
            FROM {qualified_table(SCHEMA_NAME, TABLE_VISIBILITY_POLICY)} p
            JOIN {qualified_table(SCHEMA_NAME, TABLE_VISIBILITY_CODE)} v
              ON p.{quote_identifier(COLUMN_VISIBILITY_CODE_ID)} = v.{quote_identifier(COLUMN_ID)}
            WHERE p.{quote_identifier(COLUMN_CLASSIFICATION_ID)} = ?
              AND p.{quote_identifier(COLUMN_ENTRA_GROUP_ID)} = ?
        """
        return self.fetch_all(query, [classification_id, entra_group_id])

    def update_policy_visibility(self, policy_id: str, visibility_code_id: str) -> int:
        """Update one policy row."""

        query = f"""
            UPDATE {qualified_table(SCHEMA_NAME, TABLE_VISIBILITY_POLICY)}
            SET {quote_identifier(COLUMN_VISIBILITY_CODE_ID)} = ?
            WHERE {quote_identifier(COLUMN_ID)} = ?
        """
        return self.execute(query, [visibility_code_id, policy_id])
