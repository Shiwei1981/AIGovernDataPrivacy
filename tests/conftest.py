# Shared test fixtures.

from __future__ import annotations

import os
from dataclasses import dataclass, field

import pytest
from fastapi.testclient import TestClient

os.environ.setdefault("SESSION_SECRET", "test-session-secret")

from app.config import get_settings
from app.data_access.visibility_repository import VisibilityDecision
from app.main import create_app


@dataclass
class InMemoryVisibilityRepository:
    """In-memory visibility repository for tests."""

    classification_map: dict[str, str] = field(default_factory=lambda: {"PII": "1"})
    policy_rows: list[dict] = field(
        default_factory=lambda: [
            {
                "classification": "PII",
                "entra_group_name": "finance-admins",
                "visibility_code_id": 5,
                "visibility": "Restricted",
            },
            {
                "classification": "PII",
                "entra_group_name": "financeadmins",
                "visibility_code_id": 2,
                "visibility": "Internal",
            },
        ]
    )
    query_logs: list[dict] = field(default_factory=list)

    def resolve_visibility(self, classification: str, normalized_groups: list[str]) -> VisibilityDecision | None:
        matched = [
            row
            for row in self.policy_rows
            if row["classification"] == classification and row["entra_group_name"] in normalized_groups
        ]
        if not matched:
            return None
        selected = min(matched, key=lambda row: int(row["visibility_code_id"]))
        return VisibilityDecision(
            visibility_code_id=int(selected["visibility_code_id"]),
            visibility=str(selected["visibility"]),
        )

    def write_query_log(self, qualified_name: str, normalized_group_names: list[str], visibility: str, logged_at) -> int:
        self.query_logs.append(
            {
                "qualified_name": qualified_name,
                "normalized_group_names": list(normalized_group_names),
                "visibility": visibility,
                "logged_at": logged_at,
            }
        )
        return 1


@dataclass
class InMemoryMaskRepository:
    """In-memory mask repository for tests."""

    logs: list[dict] = field(default_factory=list)

    def write_mask_log(self, qualified_name: str, mask_output: str, logged_at) -> int:
        self.logs.append(
            {
                "qualified_name": qualified_name,
                "mask_output": mask_output,
                "logged_at": logged_at,
            }
        )
        return 1


@dataclass
class InMemoryWebsiteLookupRepository:
    """In-memory website read repository for tests."""

    bootstrap_failure: bool = False
    policy_rows: list[dict] = field(
        default_factory=lambda: [
            {
                "classification": "PII",
                "entraGroupName": "Finance Admins",
                "visibilityCode": "Internal",
            },
            {
                "classification": "Public",
                "entraGroupName": "All Employees",
                "visibilityCode": "Public",
            },
        ]
    )

    def _ensure_ok(self) -> None:
        if self.bootstrap_failure:
            raise RuntimeError("bootstrap failed")

    def list_classifications(self):
        self._ensure_ok()
        return [
            {"id": "1", "classification": "PII"},
            {"id": "2", "classification": "Public"},
        ]

    def list_entra_group_names(self):
        self._ensure_ok()
        return [
            {"id": "10", "entraGroupName": "Finance Admins"},
            {"id": "11", "entraGroupName": "All Employees"},
        ]

    def list_visibility_codes(self):
        self._ensure_ok()
        return [
            {"id": "100", "visibilityCode": "Internal"},
            {"id": "101", "visibilityCode": "Restricted"},
            {"id": "102", "visibilityCode": "Public"},
        ]

    def list_policy_rows(self):
        self._ensure_ok()
        return list(self.policy_rows)


@dataclass
class InMemoryPolicyRepository:
    """In-memory policy update repository for tests."""

    lookup_repository: InMemoryWebsiteLookupRepository | None = None
    classifications: dict[str, str] = field(default_factory=lambda: {"PII": "1", "Public": "2"})
    groups: dict[str, str] = field(default_factory=lambda: {"Finance Admins": "10", "All Employees": "11"})
    visibility_codes: dict[str, str] = field(
        default_factory=lambda: {"Internal": "100", "Restricted": "101", "Public": "102"}
    )
    policy_rows: list[dict] = field(
        default_factory=lambda: [
            {"id": "500", "classification_id": "1", "entra_group_id": "10", "visibility_code": "Internal"},
            {"id": "501", "classification_id": "2", "entra_group_id": "11", "visibility_code": "Public"},
        ]
    )

    def resolve_classification_id(self, classification: str):
        return self.classifications.get(classification)

    def resolve_entra_group_id(self, entra_group_name: str):
        return self.groups.get(entra_group_name)

    def resolve_visibility_code_id(self, visibility_code: str):
        return self.visibility_codes.get(visibility_code)

    def get_current_policy_rows(self, classification_id: str, entra_group_id: str):
        return [
            {"id": row["id"], "visibility_code": row["visibility_code"]}
            for row in self.policy_rows
            if row["classification_id"] == classification_id and row["entra_group_id"] == entra_group_id
        ]

    def update_policy_visibility(self, policy_id: str, visibility_code_id: str):
        target_name = next(name for name, code_id in self.visibility_codes.items() if code_id == visibility_code_id)
        for row in self.policy_rows:
            if row["id"] == policy_id:
                row["visibility_code"] = target_name
                if self.lookup_repository is not None:
                    for policy_row in self.lookup_repository.policy_rows:
                        if (
                            policy_row["classification"] == "PII"
                            and policy_row["entraGroupName"] == "Finance Admins"
                            and row["classification_id"] == "1"
                            and row["entra_group_id"] == "10"
                        ):
                            policy_row["visibilityCode"] = target_name
                return 1
        return 0


class FakePurviewClient:
    """Fake Purview client."""

    def __init__(self, classifications: list[str] | None = None) -> None:
        self.classifications = classifications if classifications is not None else ["PII"]

    def get_classifications(self, qualified_name: str) -> list[str]:
        return list(self.classifications)


class FakeEntraClient:
    """Fake Entra client."""

    def __init__(self, groups: list[str] | None = None) -> None:
        self.groups = groups if groups is not None else ["Finance Admins", "finance-admins", "FINANCE ADMINS"]

    def get_user_group_names(self, user_principal_name: str) -> list[str]:
        return list(self.groups)


class ExplodingService:
    """Service that must not be called."""

    def execute(self, payload):  # pragma: no cover - called only on isolation failures
        raise AssertionError("This service should not be used by website routes.")


@pytest.fixture
def app_factory(monkeypatch):
    """Create a test app with overridable in-memory collaborators."""

    def _factory(
        *,
        mock_auth_enabled: bool = True,
        app_env: str = "test",
        purview_client=None,
        entra_client=None,
        visibility_repository=None,
        mask_repository=None,
        website_lookup_repository=None,
        policy_repository=None,
        query_visibility_service=None,
        mask_service=None,
    ):
        monkeypatch.setenv("APP_ENV", app_env)
        monkeypatch.setenv("MOCK_AUTH_ENABLED", "true" if mock_auth_enabled else "false")
        monkeypatch.setenv("SESSION_SECRET", "test-session-secret")
        monkeypatch.setenv("AZURE_TENANT_ID", "test-tenant")
        monkeypatch.setenv("PROD_AZURE_CLIENT_ID", "test-client-id")
        monkeypatch.setenv("PROD_AZURE_CLIENT_SECRET", "test-client-secret")
        monkeypatch.setenv("OIDC_AUTHORITY_URL", "https://login.microsoftonline.com/test-tenant/v2.0")
        monkeypatch.setenv("AZURE_CLIENT_REDIRECT_URI_TEST", "http://testserver/auth/callback")
        monkeypatch.setenv("OIDC_CALLBACK_URL_TEST", "http://testserver/auth/callback")
        get_settings.cache_clear()
        app = create_app()

        visibility_repository = visibility_repository or InMemoryVisibilityRepository()
        mask_repository = mask_repository or InMemoryMaskRepository()
        website_lookup_repository = website_lookup_repository or InMemoryWebsiteLookupRepository()
        policy_repository = policy_repository or InMemoryPolicyRepository(lookup_repository=website_lookup_repository)

        from app.services.external_mask_service import ExternalMaskService
        from app.services.external_query_visibility_service import ExternalQueryVisibilityService
        from app.services.web_auth_service import WebAuthService
        from app.services.web_policy_service import WebPolicyService
        from app.config import get_settings as get_runtime_settings

        app.state.query_visibility_service = query_visibility_service or ExternalQueryVisibilityService(
            purview_client=purview_client or FakePurviewClient(),
            entra_client=entra_client or FakeEntraClient(),
            visibility_repository=visibility_repository,
        )
        app.state.mask_service = mask_service or ExternalMaskService(mask_repository=mask_repository)
        app.state.web_auth_service = WebAuthService(get_runtime_settings())
        app.state.website_lookup_repository = website_lookup_repository
        app.state.web_policy_service = WebPolicyService(policy_repository, website_lookup_repository)

        app.state._test_repositories = {
            "visibility": visibility_repository,
            "mask": mask_repository,
            "lookup": website_lookup_repository,
            "policy": policy_repository,
        }
        return app

    return _factory


@pytest.fixture
def client(app_factory) -> TestClient:
    """Return a default test client."""

    return TestClient(app_factory())
