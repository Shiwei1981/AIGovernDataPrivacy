# Mask service.

from __future__ import annotations

from app.data_access.sql_helpers import utc_now
from app.models.common import AppFailure
from app.models.external.mask import MaskRequest, MaskResponse
from app.services.error_service import log_error, wrap_unexpected


class ExternalMaskService:
    """Orchestrate Mask."""

    def __init__(self, mask_repository) -> None:
        self._mask_repository = mask_repository

    def execute(self, request: MaskRequest) -> MaskResponse:
        """Process a Mask request."""

        try:
            output = "*" * len(request.mask_input)
            self._mask_repository.write_mask_log(request.qualified_name, output, utc_now())
            return MaskResponse(mask_output=output)
        except AppFailure as error:
            log_error(error.failure_message, error)
            raise
        except Exception as error:  # pragma: no cover - defensive wrapper
            raise wrap_unexpected("MASK_FAILED", "Unable to generate masked output.", error) from error
