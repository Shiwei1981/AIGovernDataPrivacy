# Mask API tests.

from __future__ import annotations

from fastapi.testclient import TestClient


class FailingMaskRepository:
    """Repository that simulates a mask log failure."""

    def write_mask_log(self, qualified_name: str, mask_output: str, logged_at) -> int:
        raise RuntimeError("mask log failed")


def test_mask_returns_same_length_mask_output(app_factory) -> None:
    app = app_factory()
    client = TestClient(app)

    response = client.post(
        "/api/external/mask",
        json={"MaskInput": "Alice@example.com", "QualifiedName": "sql://demo/Orders/Email"},
    )

    assert response.status_code == 200
    assert response.json() == {"MaskOutput": "*****************"}


def test_mask_supports_empty_string_input(app_factory) -> None:
    app = app_factory()
    client = TestClient(app)

    response = client.post(
        "/api/external/mask",
        json={"MaskInput": "", "QualifiedName": "sql://demo/Orders/Email"},
    )

    assert response.status_code == 200
    assert response.json() == {"MaskOutput": ""}


def test_mask_returns_explicit_failure_payload_on_log_error(app_factory) -> None:
    app = app_factory(mask_repository=FailingMaskRepository())
    client = TestClient(app)

    response = client.post(
        "/api/external/mask",
        json={"MaskInput": "abc", "QualifiedName": "sql://demo/Orders/Email"},
    )

    assert response.status_code == 500
    assert response.json()["failureCode"] == "MASK_FAILED"
