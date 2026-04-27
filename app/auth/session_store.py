# Server-side website session store.

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from threading import Lock
from uuid import uuid4

from app.data_access.sql_helpers import utc_now
from app.models.web.session import WebsiteSession


@dataclass(slots=True)
class StoredSession:
    """A persisted website session entry."""

    session: WebsiteSession
    expires_at: datetime


class InMemorySessionStore:
    """Minimal in-memory server-side session store for the POC."""

    def __init__(self, default_ttl_seconds: int) -> None:
        self._default_ttl_seconds = default_ttl_seconds
        self._items: dict[str, StoredSession] = {}
        self._lock = Lock()

    def create(self, session: WebsiteSession) -> str:
        """Store a session and return an opaque session identifier."""

        session_id = uuid4().hex
        expires_at = session.expiresAt or (utc_now() + timedelta(seconds=self._default_ttl_seconds))
        with self._lock:
            self._purge_expired_locked()
            self._items[session_id] = StoredSession(session=session, expires_at=expires_at)
        return session_id

    def get(self, session_id: str) -> WebsiteSession | None:
        """Return the stored session when it is still valid."""

        with self._lock:
            self._purge_expired_locked()
            stored = self._items.get(session_id)
            if stored is None:
                return None
            return stored.session

    def delete(self, session_id: str | None) -> None:
        """Delete a stored session when present."""

        if not session_id:
            return
        with self._lock:
            self._items.pop(session_id, None)

    def _purge_expired_locked(self) -> None:
        """Remove expired sessions from the store."""

        now = utc_now()
        expired_ids = [session_id for session_id, stored in self._items.items() if stored.expires_at <= now]
        for session_id in expired_ids:
            self._items.pop(session_id, None)
