# Website policy models.

from __future__ import annotations

from pydantic import BaseModel

from app.models.common import PolicyRow


class CurrentPolicyResponse(BaseModel):
    """Current policy response."""

    classification: str
    entraGroupName: str
    visibilityCode: str


class PolicyUpdateCommand(BaseModel):
    """Website policy update request."""

    classification: str
    entraGroupName: str
    visibilityCode: str


class PolicyUpdateResult(BaseModel):
    """Website policy update response."""

    message: str
    policyRows: list[PolicyRow]
