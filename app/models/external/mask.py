# Mask models.

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class MaskRequest(BaseModel):
    """Request contract for Mask."""

    model_config = ConfigDict(populate_by_name=True)

    mask_input: str = Field(alias="MaskInput")
    qualified_name: str = Field(min_length=1, alias="QualifiedName")


class MaskResponse(BaseModel):
    """Success contract for Mask."""

    model_config = ConfigDict(populate_by_name=True)

    mask_output: str = Field(alias="MaskOutput")
