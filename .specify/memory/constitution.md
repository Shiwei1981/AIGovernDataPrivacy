# AIGovernDataPrivacy Constitution

## Core Principles

### I. Language Boundary (NON-NEGOTIABLE)
Project documents, runbooks, operator manuals, requirement analysis, design notes, test evidence, and AI reports MUST be written in Chinese. Code, code comments, log messages, script headers, and Spec Kit governance/workflow artifacts MUST be written in English. Feature work that crosses this boundary MUST make the language choice explicit instead of mixing both styles arbitrarily.

### II. POC Scope and Simplicity (NON-NEGOTIABLE)
This system is a proof of concept. Delivery MUST focus on complete functional behavior and the logs directly required to operate or debug that behavior. High availability, performance engineering, backup, monitoring, disaster recovery, failover, background workers, and speculative platform capabilities are out of scope unless the user explicitly amends this constitution. Simpler designs win over extensible or enterprise-scale designs when both satisfy the same requirement.

### III. Explicit Failure and Authentic Delivery (NON-NEGOTIABLE)
All delivered code MUST be real, runnable, and complete. Placeholder implementations, pseudocode, stubbed production paths, and unfinished TODO-style delivery are forbidden. Runtime failures MUST be written to the console and surfaced back through API responses or the UI whenever feasible. Hidden retry chains, silent fallbacks, and alternate emergency call paths are forbidden unless the user explicitly requests them.

### IV. Environment and Data Discipline (NON-NEGOTIABLE)
All environment-specific, deployment-specific, security-sensitive, and operator-tunable runtime configuration MUST be injectable through environment variables. Safe non-secret defaults are allowed only for local development convenience, and every such value MUST still remain overrideable by environment variables. Secret values MUST NOT be copied into tracked code, prompts, specs, reports, or documentation. `.env.local.PurviewIntegrated` MAY be read locally to discover variable names and runtime values, but its values remain confidential. Any SQL entering code or documentation MUST follow a metadata-first process: inspect the live database schema first, verify table/column names and types, test the SQL, and only then persist the SQL in artifacts. Live database identifiers override assumptions.

### V. Delivery Topology and Verification (NON-NEGOTIABLE)
The website frontend MUST use HTML5, Bootstrap, and vanilla JavaScript. Website backend APIs and external APIs MUST use Python and FastAPI. The website, website backend APIs, and external APIs MUST be deployed together as one Azure Web App for Linux. External APIs remain stateless HTTP endpoints; the website login flow MAY use a server-managed session cookie, including a minimal in-memory server-side store when operating within this single-instance POC scope. Mock auth MUST default to `False` and MAY only be enabled for automated tests or controlled local validation. Development and testing MUST run directly on Linux with bash-started services over HTTP, while production uses Azure Web App HTTPS with platform-managed certificates. All evidence, reports, and manuals MUST be stored under `doc/`.

## Mandatory Delivery Constraints

- Errors from Purview, Entra ID, Azure SQL, OIDC, and website flows MUST be explicit and user-visible where practical.
- Website runtime flows MUST NOT call the external `QueryVisibility` or `Mask` routes.
- Script files and code files MUST include a short English header comment.
- Database object names in specs, plans, tasks, code, and tests MUST match the verified live schema, including quoted hyphenated identifiers.
- Changes that write to shared database records during validation MUST be reversible and reverted within the same validation flow unless the user requests otherwise.

## Workflow and Gates

- This constitution governs `/specify`, `/clarify`, `/plan`, `/tasks`, `/implement`, and all manual repairs.
- Specs MUST define independently testable user stories, explicit functional requirements, measurable success criteria, and traceable acceptance scenarios.
- Plans MUST describe phased delivery, risks, mitigations, rollback, Linux direct-test flow, and deployment/configuration approach.
- Tasks MUST cover every critical constraint, identify dependencies, and mark safe parallel work.
- Implementation MUST include automated tests for website backend APIs and external APIs, reproducible UI evidence, startup/testing scripts, deployment documentation, and Chinese verification reports under `doc/`.
- Any gate result with Critical or High severity is blocking until repaired or explicitly waived by the user.

## Governance

This constitution supersedes conflicting feature-level habits and planning shortcuts. Every review, repair, and report MUST verify compliance against these rules. Amendments require updating this file and any directly affected planning or template artifact in the same change.

**Version**: 1.0.0 | **Ratified**: 2026-04-25 | **Last Amended**: 2026-04-25
