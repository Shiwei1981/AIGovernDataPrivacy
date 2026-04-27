# Query visibility models.

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class QueryVisibilityRequest(BaseModel):
    """Request contract for QueryVisibility."""

    model_config = ConfigDict(populate_by_name=True)

    qualified_name: str = Field(min_length=1, alias="QualifiedName")
    user_principal_name: str = Field(min_length=3, alias="UserPrincipalName")


class QueryVisibilityResponse(BaseModel):
    """Success contract for QueryVisibility."""

    visibility: str
