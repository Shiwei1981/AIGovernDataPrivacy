# Website bootstrap models.

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from app.models.common import PolicyRow
from app.models.web.session import WebsiteSession


class ClassificationOption(BaseModel):
    """Classification option payload."""

    model_config = ConfigDict(populate_by_name=True, coerce_numbers_to_str=True)

    id: str
    classification: str = Field(validation_alias="value")


class EntraGroupOption(BaseModel):
    """Entra group option payload."""

    model_config = ConfigDict(populate_by_name=True, coerce_numbers_to_str=True)

    id: str
    entraGroupName: str = Field(validation_alias="value")


class VisibilityCodeOption(BaseModel):
    """Visibility code option payload."""

    model_config = ConfigDict(populate_by_name=True, coerce_numbers_to_str=True)

    id: str
    visibilityCode: str = Field(validation_alias="value")


class WebsiteBootstrapPayload(BaseModel):
    """Website bootstrap response."""

    classifications: list[ClassificationOption]
    entraGroupNames: list[EntraGroupOption]
    visibilityCodes: list[VisibilityCodeOption]
    policyRows: list[PolicyRow]
    currentUser: WebsiteSession
