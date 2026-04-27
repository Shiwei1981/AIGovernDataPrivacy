# Mask integration tests.

from __future__ import annotations

from datetime import timezone

from app.models.external.mask import MaskRequest
from app.services.external_mask_service import ExternalMaskService
from app.models.common import AppFailure
from tests.conftest import InMemoryMaskRepository


def test_mask_flow_writes_one_utc_log_entry_even_for_empty_input() -> None:
    repository = InMemoryMaskRepository()
    service = ExternalMaskService(repository)

    response = service.execute(MaskRequest(MaskInput="", QualifiedName="sql://demo/Orders/Email"))

    assert response.model_dump(by_alias=True) == {"MaskOutput": ""}
    assert len(repository.logs) == 1
    assert repository.logs[0]["mask_output"] == ""
    assert repository.logs[0]["logged_at"].tzinfo == timezone.utc


def test_mask_flow_returns_explicit_failure_when_repository_raises() -> None:
    class FailingRepository:
        def write_mask_log(self, qualified_name: str, mask_output: str, logged_at) -> int:
            raise RuntimeError("db write failed")

    service = ExternalMaskService(FailingRepository())

    try:
        service.execute(MaskRequest(MaskInput="abc", QualifiedName="sql://demo/Orders/Email"))
    except AppFailure as error:
        assert error.failure_code == "MASK_FAILED"
    else:  # pragma: no cover - defensive assertion
        raise AssertionError("Expected AppFailure to be raised.")
