# Visibility repository.

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from app.data_access.base import SqlRepositoryBase
from app.data_access.schema_baseline import (
    COLUMN_CLASSIFICATION,
    COLUMN_CLASSIFICATION_ID,
    COLUMN_ENTRA_GROUP_ID,
    COLUMN_ENTRA_GROUP_NAME,
    COLUMN_ENTRA_GROUP_NAME_LOG,
    COLUMN_ID,
    COLUMN_LOG_DATETIME,
    COLUMN_QUALIFIED_NAME,
    COLUMN_VISIBILITY_CODE,
    COLUMN_VISIBILITY_CODE_ID,
    SCHEMA_NAME,
    TABLE_CLASSIFICATION,
    TABLE_ENTRA_GROUP_NAME,
    TABLE_VISIBILITY_CODE,
    TABLE_VISIBILITY_POLICY,
    TABLE_VISIBILITY_QUERY_LOG,
)
from app.data_access.sql_helpers import qualified_table, quote_identifier
from app.services.group_normalization import normalize_group_name


@dataclass
class VisibilityDecision:
    """Resolved visibility decision."""

    visibility_code_id: int
    visibility: str


class VisibilityRepository(SqlRepositoryBase):
    """Repository for QueryVisibility flows."""

    def resolve_visibility(self, classification: str, normalized_groups: list[str]) -> VisibilityDecision | None:
        """Return the minimum-ranked visibility for the classification/group set."""

        classification_sql = (
            f"SELECT {quote_identifier(COLUMN_ID)} AS id "
            f"FROM {qualified_table(SCHEMA_NAME, TABLE_CLASSIFICATION)} "
            f"WHERE {quote_identifier(COLUMN_CLASSIFICATION)} = ?"
        )
        classification_row = self.fetch_one(classification_sql, [classification])
        if not classification_row:
            return None
        query = f"""
            SELECT
                g.{quote_identifier(COLUMN_ENTRA_GROUP_NAME)} AS entra_group_name,
                v.{quote_identifier(COLUMN_VISIBILITY_CODE_ID)} AS visibility_code_id,
                c.{quote_identifier(COLUMN_VISIBILITY_CODE)} AS visibility_code
            FROM {qualified_table(SCHEMA_NAME, TABLE_VISIBILITY_POLICY)} v
            JOIN {qualified_table(SCHEMA_NAME, TABLE_ENTRA_GROUP_NAME)} g
              ON v.{quote_identifier(COLUMN_ENTRA_GROUP_ID)} = g.{quote_identifier(COLUMN_ID)}
            JOIN {qualified_table(SCHEMA_NAME, TABLE_VISIBILITY_CODE)} c
              ON v.{quote_identifier(COLUMN_VISIBILITY_CODE_ID)} = c.{quote_identifier(COLUMN_ID)}
            WHERE v.{quote_identifier(COLUMN_CLASSIFICATION_ID)} = ?
        """
        candidates = self.fetch_all(query, [classification_row["id"]])
        matched = [
            row
            for row in candidates
            if normalize_group_name(str(row["entra_group_name"])) in normalized_groups
        ]
        if not matched:
            return None
        selected = min(matched, key=lambda row: int(row["visibility_code_id"]))
        return VisibilityDecision(
            visibility_code_id=int(selected["visibility_code_id"]),
            visibility=str(selected["visibility_code"]),
        )

    def write_query_log(
        self,
        qualified_name: str,
        normalized_group_names: list[str],
        visibility: str,
        logged_at: datetime,
    ) -> int:
        """Write a visibility query log row."""

        query = f"""
            INSERT INTO {qualified_table(SCHEMA_NAME, TABLE_VISIBILITY_QUERY_LOG)} (
                {quote_identifier(COLUMN_QUALIFIED_NAME)},
                {quote_identifier(COLUMN_ENTRA_GROUP_NAME_LOG)},
                {quote_identifier(COLUMN_VISIBILITY_CODE)},
                {quote_identifier(COLUMN_LOG_DATETIME)}
            ) VALUES (?, ?, ?, ?)
        """
        return self.execute(query, [qualified_name, ",".join(normalized_group_names), visibility, logged_at])
