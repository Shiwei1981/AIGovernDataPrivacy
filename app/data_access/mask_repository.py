# Mask repository.

from __future__ import annotations

from datetime import datetime

from app.data_access.base import SqlRepositoryBase
from app.data_access.schema_baseline import (
    COLUMN_LOG_DATETIME,
    COLUMN_MASK_METHOD,
    COLUMN_MASK_OUTPUT,
    COLUMN_QUALIFIED_NAME,
    SCHEMA_NAME,
    TABLE_MASK_LOG,
)
from app.data_access.sql_helpers import qualified_table, quote_identifier


class MaskRepository(SqlRepositoryBase):
    """Repository for Mask flows."""

    def write_mask_log(self, qualified_name: str, mask_output: str, logged_at: datetime) -> int:
        """Write a mask log row."""

        query = f"""
            INSERT INTO {qualified_table(SCHEMA_NAME, TABLE_MASK_LOG)} (
                {quote_identifier(COLUMN_QUALIFIED_NAME)},
                {quote_identifier(COLUMN_MASK_METHOD)},
                {quote_identifier(COLUMN_MASK_OUTPUT)},
                {quote_identifier(COLUMN_LOG_DATETIME)}
            ) VALUES (?, ?, ?, ?)
        """
        return self.execute(query, [qualified_name, "*", mask_output, logged_at])
