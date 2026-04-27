# Tasks: AIGovernDataPrivacy POC 双界面数据可见性与掩码治理

**Input**: Design documents from `/specs/001-visibility-mask-poc/`  
**Prerequisites**: `plan.md`, `spec.md`, `research.md`, `data-model.md`, `quickstart.md`, `contracts/external-apis.openapi.yaml`, `contracts/website-backend.openapi.yaml`

**Tests**: Automated tests are REQUIRED for website own backend APIs and the two external APIs. Website pages/UI require manual validation evidence in `doc/visibility-mask-poc/`.

**Organization**: Tasks are grouped by user story so each story can be implemented and validated independently while preserving website/backend/external API runtime isolation.

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Create the project skeleton, dependency manifests, scripts, and Chinese evidence workspace.

- [X] T001 Create project structure for `app/api/external/`, `app/api/web/`, `app/auth/`, `app/services/`, `app/integrations/`, `app/data_access/`, `app/models/`, `app/static/`, `tests/website/`, `tests/external_api/`, `tests/integration/`, `scripts/dev/`, `scripts/azure/`, and `doc/visibility-mask-poc/`
- [X] T002 Initialize Python dependency manifests for FastAPI/Authlib/httpx/pyodbc/pytest in `requirements.txt` and `requirements-dev.txt`
- [X] T003 [P] Create Chinese evidence stubs in `doc/visibility-mask-poc/manual-test-cases.md`, `doc/visibility-mask-poc/manual-test-results.md`, `doc/visibility-mask-poc/db-metadata-validation.md`, `doc/visibility-mask-poc/deployment-verification.md`, and `doc/visibility-mask-poc/test-evidence.md`
- [X] T004 [P] Create Linux bash startup and test flow scripts in `scripts/dev/start-local.sh` and `scripts/dev/run-tests.sh`
- [X] T005 [P] Create Chinese environment-variable contract notes in `doc/visibility-mask-poc/env-vars.md`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Complete shared infrastructure before any user story work starts.

**⚠️ CRITICAL**: No user story implementation starts until this phase is complete.

- [X] T006 Re-check live DB metadata for `dbo.classification`, `dbo.entra_group_name`, `dbo.visibility_code`, `dbo.visibility_policy`, `dbo.visibility_query_log`, and `dbo.mask_log`, then record the verified columns in `doc/visibility-mask-poc/db-metadata-validation.md`
- [X] T007 Implement environment-variable-only settings with `MOCK_AUTH_ENABLED=False` default in `app/config.py`
- [X] T008 [P] Implement verified schema constants and quoted identifier helpers for `ID`, `classification`, `entra_group_name`, `visibility-code`, `classification-ID`, `entra-group-ID`, `visibility-code-ID`, `qualifiedname`, `entra-group-name`, `mask-method`, `mask-output`, and `log-datetime` in `app/data_access/schema_baseline.py` and `app/data_access/sql_helpers.py`
- [X] T009 [P] Implement Azure SQL connection factory and repository base in `app/integrations/sql_client.py` and `app/data_access/base.py`
- [X] T010 [P] Implement shared failure models and explicit console error helpers in `app/models/common.py` and `app/services/error_service.py`
- [X] T011 Implement FastAPI app bootstrap with static asset serving plus isolated website/external router registration in `app/main.py`, `app/api/web/router.py`, and `app/api/external/router.py`
- [X] T012 [P] Implement session middleware and website auth dependency scaffolding in `app/auth/session.py` and `app/auth/dependencies.py`
- [X] T013 [P] Implement Linux Azure CLI App Settings batch script in `scripts/azure/set-webapp-env.sh`
- [X] T049 [P] Implement test-only mock auth adapter and `MOCK_AUTH_ENABLED` guardrails in `app/auth/mock_auth.py` and `app/auth/dependencies.py`
- [X] T050 [P] Add automated tests verifying mock auth defaults to `False`, can be enabled only for tests, and is unavailable in normal runtime in `tests/website/test_mock_auth_mode.py`

**Checkpoint**: Foundation ready; user stories can proceed.

---

## Phase 3: User Story 1 - 外部调用方查询数据可见性 (Priority: P1) 🎯 MVP

**Goal**: Deliver `QueryVisibility` so an external caller can resolve the final visibility result from Purview, Entra groups, and SQL policy tables.

**Independent Test**: Call `POST /api/external/query-visibility` and verify success, explicit failure modes, group normalization, minimum `visibility-code-ID` selection, and a single UTC query-log write.

### Tests for User Story 1

- [X] T014 [P] [US1] Add `QueryVisibility` API success and failure tests in `tests/external_api/test_query_visibility_api.py`
- [X] T015 [P] [US1] Add `QueryVisibility` integration tests for group normalization, minimum policy ranking, and UTC `log-datetime` writes in `tests/integration/test_query_visibility_flow.py`

### Implementation for User Story 1

- [X] T016 [P] [US1] Create `QueryVisibility` request/response models in `app/models/external/query_visibility.py`
- [X] T017 [P] [US1] Implement Entra group normalization helper for duplicate/case/symbol tolerance in `app/services/group_normalization.py`
- [X] T018 [P] [US1] Implement visibility lookup and audit-log repository over `dbo.classification`, `dbo.entra_group_name`, `dbo.visibility_code`, `dbo.visibility_policy`, and `dbo.visibility_query_log` in `app/data_access/visibility_repository.py`
- [X] T019 [US1] Implement `QueryVisibility` orchestration with Purview lookup, Entra lookup, explicit failure handling, and application-layer UTC `log-datetime` writes in `app/services/external_query_visibility_service.py`
- [X] T020 [US1] Implement `POST /api/external/query-visibility` and register it in `app/api/external/query_visibility.py` and `app/api/external/router.py`

**Checkpoint**: User Story 1 is independently functional and demoable.

---

## Phase 4: User Story 2 - 外部调用方执行掩码 (Priority: P1)

**Goal**: Deliver `Mask` so an external caller receives a same-length `*` output and one audit log entry per successful request.

**Independent Test**: Call `POST /api/external/mask` and verify same-length masking, empty-string handling, explicit failures, and a single UTC mask-log write.

### Tests for User Story 2

- [X] T021 [P] [US2] Add `Mask` API success and failure tests in `tests/external_api/test_mask_api.py`
- [X] T022 [P] [US2] Add `Mask` integration tests for empty input, explicit failure handling, and UTC `log-datetime` writes in `tests/integration/test_mask_flow.py`

### Implementation for User Story 2

- [X] T023 [P] [US2] Create `Mask` request/response models in `app/models/external/mask.py`
- [X] T024 [P] [US2] Implement mask audit-log repository over `dbo.mask_log` with application-layer UTC `log-datetime` writes in `app/data_access/mask_repository.py`
- [X] T025 [US2] Implement `Mask` orchestration and explicit failure handling in `app/services/external_mask_service.py`
- [X] T026 [US2] Implement `POST /api/external/mask` and register it in `app/api/external/mask.py` and `app/api/external/router.py`

**Checkpoint**: User Story 2 is independently functional and does not depend on website runtime flows.

---

## Phase 5: User Story 3 - 内部用户查看当前可见性策略 (Priority: P2)

**Goal**: Let an internal user sign in with Entra ID, establish a FastAPI-managed session cookie, and view website data through website own backend APIs only.

**Independent Test**: Complete login/callback/session validation and load the website bootstrap data from `/api/web/*` without any runtime call to `QueryVisibility` or `Mask`.

### Tests for User Story 3

- [X] T027 [P] [US3] Add website auth/session tests for login redirect, OIDC callback, and server-side session cookie behavior in `tests/website/test_auth_session_api.py`
- [X] T028 [P] [US3] Add website bootstrap data tests in `tests/website/test_bootstrap_api.py`
- [X] T029 [P] [US3] Add integration test proving website runtime isolation from `QueryVisibility` and `Mask` in `tests/integration/test_website_runtime_isolation.py`
- [X] T051 [P] [US3] Add tests for login failure, invalid session, and bootstrap failure responses that drive frontend-visible error states in `tests/website/test_frontend_error_flows.py`

### Implementation for User Story 3

- [X] T030 [P] [US3] Create website session and bootstrap payload models in `app/models/web/session.py` and `app/models/web/bootstrap.py`
- [X] T031 [P] [US3] Implement Entra OIDC login, FastAPI callback handling, and server-side session cookie flows in `app/auth/routes.py` and `app/services/web_auth_service.py`
- [X] T032 [P] [US3] Implement website read-only repository over `dbo.classification`, `dbo.entra_group_name`, `dbo.visibility_code`, and `dbo.visibility_policy` in `app/data_access/website_lookup_repository.py`
- [X] T033 [US3] Implement `/api/web/session` and `/api/web/bootstrap` endpoints in `app/api/web/session.py`, `app/api/web/bootstrap.py`, and `app/api/web/router.py`
- [X] T034 [US3] Implement same-app static HTML/Bootstrap/vanilla JS website shell in `app/static/index.html`, `app/static/js/app.js`, and `app/static/css/site.css`
- [X] T052 [US3] Implement frontend-visible error banners/states for login failure, session expiry, and bootstrap failure in `app/static/js/app.js` and `app/static/index.html`
- [X] T035 [US3] Write Chinese manual validation steps for login and read-only website viewing in `doc/visibility-mask-poc/manual-test-cases.md`

**Checkpoint**: User Story 3 is independently functional and website runtime isolation is verifiable.

---

## Phase 6: User Story 4 - 内部用户维护可见性策略 (Priority: P2)

**Goal**: Let an internal user read the current mapping, change the selected visibility code, submit an update against one unique policy row, and refresh the website table.

**Independent Test**: Use website own backend APIs to fetch the current mapping, change dropdown 3, update exactly one `dbo.visibility_policy` row, and refresh the rendered table with explicit errors for invalid states.

### Tests for User Story 4

- [X] T036 [P] [US4] Add current-policy lookup tests in `tests/website/test_policy_current_api.py`
- [X] T037 [P] [US4] Add policy update tests for unique-row enforcement and refresh behavior in `tests/website/test_policy_update_api.py`
- [X] T038 [P] [US4] Add integration tests for policy update flow and refreshed policy table output in `tests/integration/test_policy_update_flow.py`

### Implementation for User Story 4

- [X] T039 [P] [US4] Create website policy query/update models in `app/models/web/policy.py`
- [X] T040 [P] [US4] Implement current-policy lookup and update repository over `dbo.visibility_policy`, `dbo.classification`, `dbo.entra_group_name`, and `dbo.visibility_code` in `app/data_access/policy_update_repository.py`
- [X] T041 [US4] Implement current-value lookup and unique-row update services in `app/services/web_policy_service.py` (depends on T031, T032, T033)
- [X] T042 [US4] Implement `GET /api/web/policy/current` and `PUT /api/web/policy` in `app/api/web/policy.py` and `app/api/web/router.py` (depends on T040, T041)
- [X] T043 [US4] Implement dropdown state management, submit gating, explicit UI errors, and table refresh in `app/static/js/policy-editor.js` and `app/static/index.html` (depends on T034, T042, T052)
- [X] T044 [US4] Capture Chinese manual website edit-validation results and screenshot index in `doc/visibility-mask-poc/manual-test-results.md` and `doc/visibility-mask-poc/screenshots/`

**Checkpoint**: User Story 4 is independently functional and the website maintenance loop is complete.

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Final validation, evidence, and SQL acceptance gate closure.

- [X] T045 [P] Record Chinese automated test evidence for website own backend APIs plus both external APIs in `doc/visibility-mask-poc/test-evidence.md`
- [X] T046 Validate Linux startup flow and Azure CLI environment-variable setup flow, then record the result in `doc/visibility-mask-poc/deployment-verification.md`
- [X] T047 Re-check live DB metadata before final SQL is accepted, then record the verified result in `doc/visibility-mask-poc/db-metadata-validation.md`
- [X] T048 [P] Reconcile executable commands, evidence paths, and scope notes in `specs/001-visibility-mask-poc/quickstart.md`
- [X] T053 Reconcile identifiers and quoted-column usage in `app/data_access/visibility_repository.py`, `app/data_access/mask_repository.py`, `app/data_access/website_lookup_repository.py`, `app/data_access/policy_update_repository.py`, and `doc/visibility-mask-poc/db-metadata-validation.md` after T047 confirms the final metadata
- [X] T054 [P] Verify and fix brief English header comments across all created files in `app/`, `tests/`, and `scripts/`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Phase 1: Setup** -> can start immediately
- **Phase 2: Foundational** -> depends on Phase 1 and blocks all user stories
- **Phase 3: US1** -> depends on Phase 2
- **Phase 4: US2** -> depends on Phase 2
- **Phase 5: US3** -> depends on Phase 2
- **Phase 6: US4** -> depends on Phase 5 because it reuses website session/bootstrap, website shell, and US3 error-state handling
- **Phase 7: Polish** -> depends on all implemented stories

### User Story Dependency Graph

```text
Setup
  ↓
Foundational
  ├── US1 (QueryVisibility)
  ├── US2 (Mask)
  └── US3 (Website Read)
        ↓
       US4 (Website Update)
  ↓
Polish
```

### Within Each User Story

- Tests before implementation
- Models/repositories before services
- Services before route handlers/UI wiring
- Story-specific docs/evidence after behavior is working
- Final SQL acceptance waits for T047 live metadata re-check and T053 identifier reconciliation

### Parallel Opportunities

- Setup tasks `T003`-`T005` can run in parallel after `T001`-`T002`
- Foundational tasks `T008`-`T010`, `T012`, `T013`, `T049`, and `T050` can run in parallel after `T006`-`T007`
- US1 tests/models/helpers/repository (`T014`-`T018`) can run in parallel
- US2 tests/model/repository (`T021`-`T024`) can run in parallel
- US3 tests/models/auth/repository (`T027`-`T032`, `T051`) can run in parallel
- US4 tests/model/repository (`T036`-`T040`) can run in parallel
- Polish tasks `T045`, `T048`, and `T054` can run in parallel with each other, but not before T047/T053 if SQL text changes are still pending

---

## Parallel Example: User Story 1

```bash
# Parallel test/research-ready tasks
T014 tests/external_api/test_query_visibility_api.py
T015 tests/integration/test_query_visibility_flow.py
T016 app/models/external/query_visibility.py
T017 app/services/group_normalization.py
T018 app/data_access/visibility_repository.py
```

## Parallel Example: User Story 2

```bash
T021 tests/external_api/test_mask_api.py
T022 tests/integration/test_mask_flow.py
T023 app/models/external/mask.py
T024 app/data_access/mask_repository.py
```

## Parallel Example: User Story 3

```bash
T027 tests/website/test_auth_session_api.py
T028 tests/website/test_bootstrap_api.py
T029 tests/integration/test_website_runtime_isolation.py
T051 tests/website/test_frontend_error_flows.py
T030 app/models/web/session.py
T031 app/auth/routes.py + app/services/web_auth_service.py
T032 app/data_access/website_lookup_repository.py
```

## Parallel Example: User Story 4

```bash
T036 tests/website/test_policy_current_api.py
T037 tests/website/test_policy_update_api.py
T038 tests/integration/test_policy_update_flow.py
T039 app/models/web/policy.py
T040 app/data_access/policy_update_repository.py
```

---

## Implementation Strategy

### MVP First

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational
3. Complete Phase 3: US1 (`QueryVisibility`)
4. Validate US1 independently
5. Demo the minimum governance loop

### Incremental Delivery

1. Add US2 to complete both external APIs
2. Add US3 to complete authenticated website read flow
3. Add US4 to complete website maintenance flow
4. Finish Phase 7 evidence, quickstart alignment, and final SQL metadata re-check

### Scope Guardrails

- Keep one Azure Web App deployment unit
- Keep website own backend APIs separate from external APIs at route/service/runtime levels
- Keep website runtime from calling `QueryVisibility` or `Mask`
- Keep all runtime config in environment variables only
- Keep `log-datetime` writes in UTC from the application layer
- Keep documentation/evidence in Chinese under `doc/visibility-mask-poc/`
- Do not add HA, monitoring, backup, DR, failover, or speculative expansion tasks

---

## Notes

- Every code file and script file should start with a brief English header comment
- Do not copy secrets into source, scripts, docs, or tests
- Treat the verified six-table schema above as the working baseline until T047 re-check and T053 reconciliation confirm final SQL acceptance
- `MOCK_AUTH_ENABLED` is for automated testing only and defaults to `False`
- All tasks above follow the required checklist format
