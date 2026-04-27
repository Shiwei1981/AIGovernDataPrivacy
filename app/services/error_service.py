# Error logging helpers.

from __future__ import annotations

import traceback

from app.models.common import AppFailure


def log_error(message: str, error: Exception | None = None) -> None:
    """Print an explicit console error."""

    print(f"ERROR: {message}")
    if error is not None:
        print(f"ERROR_DETAIL: {error}")
        print(traceback.format_exc())


def wrap_unexpected(failure_code: str, failure_message: str, error: Exception) -> AppFailure:
    """Convert unexpected exceptions into an AppFailure."""

    log_error(failure_message, error)
    return AppFailure(failure_code, failure_message, status_code=500)
