# Website lookup repository.

from __future__ import annotations

from app.data_access.base import SqlRepositoryBase
from app.data_access.schema_baseline import (
    COLUMN_CLASSIFICATION,
    COLUMN_ENTRA_GROUP_NAME,
    COLUMN_ID,
    COLUMN_VISIBILITY_CODE,
    SCHEMA_NAME,
    TABLE_CLASSIFICATION,
    TABLE_ENTRA_GROUP_NAME,
    TABLE_VISIBILITY_CODE,
    TABLE_VISIBILITY_POLICY,
)
from app.data_access.sql_helpers import qualified_table, quote_identifier
from app.models.common import PolicyRow, QueryResult
from app.models.web.bootstrap import ClassificationOption, EntraGroupOption, VisibilityCodeOption


class WebsiteLookupRepository(SqlRepositoryBase):
    """Repository for website read-only queries."""

    def list_classifications(self) -> list[ClassificationOption]:
        """Return classification options."""

        query = (
            f"SELECT {quote_identifier(COLUMN_ID)} AS id, "
            f"{quote_identifier(COLUMN_CLASSIFICATION)} AS value "
            f"FROM {qualified_table(SCHEMA_NAME, TABLE_CLASSIFICATION)} "
            f"ORDER BY {quote_identifier(COLUMN_CLASSIFICATION)}"
        )
        return [ClassificationOption(**QueryResult(**row).model_dump()) for row in self.fetch_all(query)]

    def list_entra_group_names(self) -> list[EntraGroupOption]:
        """Return Entra group options."""

        query = (
            f"SELECT {quote_identifier(COLUMN_ID)} AS id, "
            f"{quote_identifier(COLUMN_ENTRA_GROUP_NAME)} AS value "
            f"FROM {qualified_table(SCHEMA_NAME, TABLE_ENTRA_GROUP_NAME)} "
            f"ORDER BY {quote_identifier(COLUMN_ENTRA_GROUP_NAME)}"
        )
        return [EntraGroupOption(**QueryResult(**row).model_dump()) for row in self.fetch_all(query)]

    def list_visibility_codes(self) -> list[VisibilityCodeOption]:
        """Return visibility options."""

        query = (
            f"SELECT {quote_identifier(COLUMN_ID)} AS id, "
            f"{quote_identifier(COLUMN_VISIBILITY_CODE)} AS value "
            f"FROM {qualified_table(SCHEMA_NAME, TABLE_VISIBILITY_CODE)} "
            f"ORDER BY {quote_identifier(COLUMN_ID)}"
        )
        return [VisibilityCodeOption(**QueryResult(**row).model_dump()) for row in self.fetch_all(query)]

    def list_policy_rows(self) -> list[PolicyRow]:
        """Return joined policy rows."""

        query = f"""
            SELECT
                c.{quote_identifier(COLUMN_CLASSIFICATION)} AS classification,
                g.{quote_identifier(COLUMN_ENTRA_GROUP_NAME)} AS entraGroupName,
                v.{quote_identifier(COLUMN_VISIBILITY_CODE)} AS visibilityCode
            FROM {qualified_table(SCHEMA_NAME, TABLE_VISIBILITY_POLICY)} p
            JOIN {qualified_table(SCHEMA_NAME, TABLE_CLASSIFICATION)} c
              ON p.{quote_identifier('classification-ID')} = c.{quote_identifier(COLUMN_ID)}
            JOIN {qualified_table(SCHEMA_NAME, TABLE_ENTRA_GROUP_NAME)} g
              ON p.{quote_identifier('entra-group-ID')} = g.{quote_identifier(COLUMN_ID)}
            JOIN {qualified_table(SCHEMA_NAME, TABLE_VISIBILITY_CODE)} v
              ON p.{quote_identifier('visibility-code-ID')} = v.{quote_identifier(COLUMN_ID)}
            ORDER BY classification, entraGroupName
        """
        return [PolicyRow(**row) for row in self.fetch_all(query)]
