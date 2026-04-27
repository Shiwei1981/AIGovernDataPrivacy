# Query visibility service.

from __future__ import annotations

from app.data_access.sql_helpers import utc_now
from app.models.common import AppFailure
from app.models.external.query_visibility import QueryVisibilityRequest, QueryVisibilityResponse
from app.services.error_service import log_error, wrap_unexpected
from app.services.group_normalization import normalize_group_names


class ExternalQueryVisibilityService:
    """Orchestrate QueryVisibility."""

    def __init__(self, purview_client, entra_client, visibility_repository) -> None:
        self._purview_client = purview_client
        self._entra_client = entra_client
        self._visibility_repository = visibility_repository

    def execute(self, request: QueryVisibilityRequest) -> QueryVisibilityResponse:
        """Process a QueryVisibility request."""

        try:
            classifications = self._resolve_classifications(request.qualified_name)
            group_names = self._entra_client.get_user_group_names(request.user_principal_name)
            normalized_groups = normalize_group_names(group_names)
            if not normalized_groups:
                raise AppFailure(
                    "ENTRA_GROUP_LOOKUP_FAILED",
                    "Unable to resolve Entra group names for the provided user.",
                    500,
                )
            decision = self._resolve_visibility(classifications, normalized_groups)
            if decision is None:
                raise AppFailure(
                    "VISIBILITY_POLICY_NOT_FOUND",
                    "Unable to resolve a matching visibility policy.",
                    500,
                )
            self._visibility_repository.write_query_log(
                qualified_name=request.qualified_name,
                normalized_group_names=normalized_groups,
                visibility=decision.visibility,
                logged_at=utc_now(),
            )
            return QueryVisibilityResponse(visibility=decision.visibility)
        except AppFailure as error:
            log_error(error.failure_message, error)
            raise
        except Exception as error:  # pragma: no cover - defensive wrapper
            raise wrap_unexpected(
                "PURVIEW_LOOKUP_FAILED",
                "Unable to resolve classification for the provided QualifiedName.",
                error,
            ) from error

    def _resolve_classifications(self, qualified_name: str) -> list[str]:
        """Resolve classifications with fallback behavior."""

        try:
            classifications = self._purview_client.get_classifications(qualified_name)
        except Exception as error:
            log_error("Purview lookup failed. Fallback to no_classification.", error)
            return ["no_classification"]

        if not classifications:
            return ["no_classification"]

        resolved: list[str] = []
        seen: set[str] = set()
        for classification in classifications:
            value = str(classification).strip()
            if value and value not in seen:
                seen.add(value)
                resolved.append(value)
        return resolved or ["no_classification"]

    def _resolve_visibility(self, classifications: list[str], normalized_groups: list[str]):
        """Resolve the final visibility across all matched classifications."""

        decisions = []
        for classification in classifications:
            decision = self._visibility_repository.resolve_visibility(classification, normalized_groups)
            if decision is not None:
                decisions.append(decision)
        if not decisions:
            return None
        return min(decisions, key=lambda decision: decision.visibility_code_id)
