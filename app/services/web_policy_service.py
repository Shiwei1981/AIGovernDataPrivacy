# Website policy service.

from __future__ import annotations

from app.models.common import AppFailure
from app.models.web.policy import CurrentPolicyResponse, PolicyUpdateCommand, PolicyUpdateResult


class WebPolicyService:
    """Orchestrate website policy reads and updates."""

    def __init__(self, policy_repository, website_lookup_repository) -> None:
        self._policy_repository = policy_repository
        self._website_lookup_repository = website_lookup_repository

    def get_current_policy(self, classification: str, entra_group_name: str) -> CurrentPolicyResponse:
        """Return the current mapped visibility code."""

        classification_id = self._policy_repository.resolve_classification_id(classification)
        if classification_id is None:
            raise AppFailure("POLICY_CURRENT_VALUE_NOT_FOUND", "Classification was not found.", 400)
        entra_group_id = self._policy_repository.resolve_entra_group_id(entra_group_name)
        if entra_group_id is None:
            raise AppFailure("POLICY_CURRENT_VALUE_NOT_FOUND", "Entra group name was not found.", 400)
        rows = self._policy_repository.get_current_policy_rows(classification_id, entra_group_id)
        if not rows:
            raise AppFailure("POLICY_CURRENT_VALUE_NOT_FOUND", "Current policy value was not found.", 400)
        if len(rows) != 1:
            raise AppFailure("POLICY_CURRENT_VALUE_INVALID", "Current policy mapping is not unique.", 400)
        return CurrentPolicyResponse(
            classification=classification,
            entraGroupName=entra_group_name,
            visibilityCode=str(rows[0]["visibility_code"]),
        )

    def update_policy(self, command: PolicyUpdateCommand) -> PolicyUpdateResult:
        """Update the visibility code for a unique policy row."""

        classification_id = self._policy_repository.resolve_classification_id(command.classification)
        if classification_id is None:
            raise AppFailure("POLICY_TARGET_NOT_FOUND", "Classification was not found.", 400)
        entra_group_id = self._policy_repository.resolve_entra_group_id(command.entraGroupName)
        if entra_group_id is None:
            raise AppFailure("POLICY_TARGET_NOT_FOUND", "Entra group name was not found.", 400)
        visibility_code_id = self._policy_repository.resolve_visibility_code_id(command.visibilityCode)
        if visibility_code_id is None:
            raise AppFailure("VISIBILITY_CODE_NOT_FOUND", "Visibility code was not found.", 400)
        rows = self._policy_repository.get_current_policy_rows(classification_id, entra_group_id)
        if not rows:
            raise AppFailure("POLICY_TARGET_NOT_FOUND", "Target policy was not found.", 400)
        if len(rows) != 1:
            raise AppFailure("POLICY_TARGET_NOT_UNIQUE", "Target policy is not unique.", 400)
        self._policy_repository.update_policy_visibility(str(rows[0]["id"]), visibility_code_id)
        return PolicyUpdateResult(
            message="Policy updated successfully.",
            policyRows=self._website_lookup_repository.list_policy_rows(),
        )
