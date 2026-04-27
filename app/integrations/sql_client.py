# SQL client integration.

from __future__ import annotations

from contextlib import contextmanager
import struct

import pyodbc

from app.config import Settings
from app.integrations.aad_token_provider import AadTokenProvider, SQL_RESOURCE_SCOPE
from app.models.common import AppFailure

SQL_ACCESS_TOKEN_ATTRIBUTE = 1256


class SqlConnectionFactory:
    """Create Azure SQL connections from environment settings."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._token_provider = AadTokenProvider(settings)

    def build_connection_string(self) -> str:
        """Build a pyodbc connection string."""

        if self._settings.sql_connection_string:
            return self._settings.sql_connection_string
        if not self._settings.sql_server or not self._settings.sql_database:
            raise AppFailure("SQL_CONFIGURATION_INVALID", "SQL connection settings are not configured.", 500)
        return (
            f"Driver={{{self._settings.sql_driver}}};"
            f"Server=tcp:{self._settings.sql_server},1433;"
            f"Database={self._settings.sql_database};"
            "Encrypt=yes;"
            "TrustServerCertificate=no;"
            "Connection Timeout=30;"
        )

    @contextmanager
    def connect(self):
        """Yield an open pyodbc connection."""

        if self._settings.sql_connection_string:
            connection = pyodbc.connect(self.build_connection_string())
        else:
            access_token = self._token_provider.acquire_token(SQL_RESOURCE_SCOPE)
            encoded_token = access_token.encode("utf-16-le")
            token_struct = struct.pack(f"<I{len(encoded_token)}s", len(encoded_token), encoded_token)
            connection = pyodbc.connect(
                self.build_connection_string(),
                attrs_before={SQL_ACCESS_TOKEN_ATTRIBUTE: token_struct},
            )
        try:
            yield connection
        finally:
            connection.close()
