# Common API models.

from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class FailureResponse(BaseModel):
    """Public failure payload."""

    failureCode: str
    failureMessage: str


class AppFailure(Exception):
    """Application failure with HTTP mapping."""

    def __init__(self, failure_code: str, failure_message: str, status_code: int = 500) -> None:
        super().__init__(failure_message)
        self.failure_code = failure_code
        self.failure_message = failure_message
        self.status_code = status_code


class QueryResult(BaseModel):
    """Simple ID/text pair."""

    model_config = ConfigDict(coerce_numbers_to_str=True)

    id: str
    value: str


class PolicyRow(BaseModel):
    """Joined policy row."""

    classification: str
    entraGroupName: str
    visibilityCode: str
