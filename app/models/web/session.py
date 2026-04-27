# Website session models.

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class WebsiteSession(BaseModel):
    """Website session payload."""

    model_config = ConfigDict(populate_by_name=True)

    userPrincipalName: str
    displayName: str | None = None
    groups: list[str] = Field(default_factory=list)
    expiresAt: datetime | None = None
    authSource: str
