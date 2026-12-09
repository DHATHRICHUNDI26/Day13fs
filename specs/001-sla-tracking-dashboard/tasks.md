# Tasks: SLA Tracking Dashboard

**Input**: Design documents from `/specs/001-sla-tracking-dashboard/`
**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/

**Tests**: Tests are REQUIRED by the feature specification and `.specify/memory/constitution.md` (Principles III, VII, VIII). Include pytest unit/API tests and Playwright end-to-end tests. No implementation task is complete until its relevant tests pass.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run concurrently with other `[P]` tasks after this task's prerequisites are complete, provided no two concurrently running `[P]` tasks modify the same file. `[P]` does not mean the task has no prerequisites.
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- **Web app**: `backend/app/`, `backend/tests/`, `frontend/src/`, `frontend/tests/`
- Paths below follow the structure in `plan.md`.

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Create the backend/frontend project skeleton and tooling defined in `plan.md`.

- [X] T001 Create project directories and placeholder files per plan in `backend/app/`, `backend/tests/`, `frontend/src/`, and `frontend/tests/`
- [X] T002 Initialize backend Python project and dependencies (FastAPI, Uvicorn, SQLAlchemy 2.x, Pydantic v2, pydantic-settings, pytest, httpx) in `backend/pyproject.toml`
- [X] T003 [P] Initialize frontend React/TypeScript/Vite project and dependencies (React 19, React Router 7, Vite 6, Playwright) in `frontend/package.json`, `frontend/tsconfig.json`, and `frontend/vite.config.ts`; add a `typecheck` npm script running `tsc --noEmit`
- [X] T004 Configure backend pytest discovery and test environment defaults after T002 in `backend/pyproject.toml` and `backend/tests/conftest.py`
- [X] T005 [P] Configure Playwright for one worker, local web servers, and `APP_ENV=test` in `frontend/playwright.config.ts`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core infrastructure, canonical SLA classification, data-quality handling, and deterministic test controls that MUST be complete before ANY user story can be implemented.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

- [X] T006 Implement application settings (`APP_ENV`, `DATABASE_URL`, CORS/dev origins) in `backend/app/core/config.py`
- [X] T007 Implement SQLAlchemy engine, session factory, Base, and `get_db` dependency in `backend/app/db.py` and `backend/app/api/deps.py`
- [X] T008 Implement injectable UTC clock dependency (`datetime.now(timezone.utc)` default, overrideable) in `backend/app/api/deps.py`
- [X] T009 [P] Implement Ticket SQLAlchemy model and table constraints per data-model.md, including nullable legacy priority, non-resolved `resolved_at` constraint, and legacy resolved rows without `resolved_at` (`Ticket.id`, `Ticket.subject`, `Ticket.description`, `Ticket.priority`, `Ticket.status`, `Ticket.created_at`, `Ticket.resolved_at`, `Ticket.updated_at`) in `backend/app/models/ticket.py`
- [X] T010 [P] Implement Pydantic request/response schemas for ticket fields, nullable due timestamps, explicit SLA classification, and data-quality reason per data-model.md (`Ticket.subject`, `Ticket.description`, `Ticket.priority`, `Ticket.status`, `Ticket.created_at`, `Ticket.resolved_at`, `Ticket.updated_at`, `Ticket.sla_due_at`, `Ticket.sla_classification`, `Ticket.data_quality_reason`) in `backend/app/schemas/ticket.py`
- [X] T011 Implement SLA policy and evaluator with the five-value `SlaClassification` result (`within_sla`, `overdue`, `resolved_on_time`, `resolved_late`, `data_quality_exception`), UTC normalization, calendar-hour due-date calculation, exact-due boundaries, data-quality reasons, and nullable due for invalid priority per data-model.md (`Ticket.priority`, `Ticket.status`, `Ticket.created_at`, `Ticket.resolved_at`, `Ticket.sla_due_at`, `Ticket.sla_classification`, `Ticket.data_quality_reason`) in `backend/app/services/sla.py`; consume the injected UTC clock and prohibit direct `datetime.now()` calls in business logic; record any resulting SLA derivation or time-handling decision in `specs/001-sla-tracking-dashboard/research.md` and `specs/001-sla-tracking-dashboard/data-model.md` in the same change set
- [X] T012 Implement FastAPI app factory, startup schema creation, router registration, and health route in `backend/app/main.py` and `backend/app/api/routes/__init__.py`
- [X] T013 [P] Implement typed frontend API client primitives (JSON fetch, error handling, UTC-safe date string handling) in `frontend/src/api/client.ts`
- [X] T014 [P] Implement shared frontend API types matching contracts/openapi.yaml, including nullable priority/due, `sla_classification`, and `data_quality_reason`, in `frontend/src/types/api.ts`
- [X] T015 [P] Implement app shell, navigation, and route placeholders in `frontend/src/App.tsx`, `frontend/src/main.tsx`, `frontend/src/components/Layout.tsx`, and `frontend/src/styles.css`
- [X] T016 Add backend test fixtures for in-memory SQLite, TestClient, fixed-clock override, and a direct legacy-row insertion helper for missing/unrecognized priority and resolved status with null `resolved_at` in `backend/tests/conftest.py`
- [X] T017 Implement the test-only fixture service and guarded reset/seed routes per contracts/test-fixtures.md: the fixture service at `backend/app/services/testing.py` owns all reset/seed validation and ticket creation/deletion persistence, and the thin route handlers at `backend/app/api/routes/testing.py` only parse requests, delegate to the service, and return responses; keep ORM/database operations out of route handlers; both files are required in Phase 2 and T017 depends on T009 and T016
- [X] T018 Register test-only routes conditionally in `backend/app/main.py` and document the guard in `backend/app/core/config.py`
- [X] T019 [P] Add pytest API tests in `backend/tests/api/test_testing_routes.py` for reset returning `204` and deleting all tickets; seed returning `201` with the expected created count; resolved status requiring `resolved_at`; non-resolved statuses forbidding `resolved_at`; `resolved_at` not preceding `created_at`; unknown seed fields rejected; invalid seed `priority` and invalid seed `status` returning `422`; and both fixture endpoints returning `404` outside `APP_ENV=test`
- [X] T020 [P] Add Playwright fixture helpers for reset/seed requests in `frontend/tests/e2e/fixtures.ts`

**Checkpoint**: Foundation ready - canonical SLA behavior, guarded fixtures, and story-independent test support are available.

---

## Phase 3: User Story 1 - Per-ticket SLA visibility (Priority: P1) 🎯 MVP

**Goal**: Show an accurate SLA due timestamp and SLA classification for each ticket, including priority-based calculation, resolved-ticket handling, resolved-late classification, data-quality states, priority changes, and reopen behavior.

**Independent Test**: Create or seed tickets for each priority with known creation times, view list/detail responses and UI, and verify due timestamps and `within_sla` / `overdue` / `resolved_on_time` / `resolved_late` / `data_quality_exception` classifications match the spec examples without using the dashboard.

### Tests for User Story 1 ⚠️

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [X] T021 [P] [US1] Add pytest unit tests in `backend/tests/unit/test_sla.py` for all four priority windows, weekend/overnight spans, UTC normalization, exact-due boundary, unresolved overdue before/at/after due, resolved before due as `resolved_on_time`, resolved exactly at due as `resolved_on_time`, resolved after due as `resolved_late`, missing `resolved_at` as `data_quality_exception` with `missing_resolution_timestamp`, missing/unrecognized priority as `data_quality_exception` with `missing_or_invalid_priority` and null due, non-priority edits preserving the original due timestamp, priority changes recalculating from `created_at`, reopened tickets retaining the original due time, and the complete classification/flag matrix
- [X] T022 [P] [US1] Add pytest API tests in `backend/tests/api/test_tickets.py` for ticket create/list/get/patch; `404` on missing ticket detail GET and PATCH; list ordering by creation timestamp descending; `Location` header on create; UTC serialization; `resolved_at` set/clear rules; `422` validation errors; and legacy data-quality rows inserted via the T016 helper exposing nullable priority/due, `sla_classification`, `data_quality_reason`, and false overdue/late flags per contracts/openapi.yaml
- [X] T023 [P] [US1] Add Playwright tests in `frontend/tests/e2e/tickets.spec.ts` for seeded within-SLA/overdue/resolved-late tickets, per-ticket UTC due date with a visible UTC label and accessible SLA badge states including `Data quality`/SLA-unavailable behavior, ticket-list loading/empty/error states, ticket-detail loading/error/not-found states (including navigation to a missing ticket id), and the create/edit flow

### Implementation for User Story 1

- [X] T024 [US1] Implement ticket service create/list/get/update logic using the injected UTC clock and canonical SLA evaluator: server-generated timestamps, priority-change recalculation from creation, resolve/reopen `resolved_at` transitions, non-priority edits preserving due, and data-quality propagation per data-model.md (`Ticket.subject`, `Ticket.description`, `Ticket.priority`, `Ticket.status`, `Ticket.created_at`, `Ticket.resolved_at`, `Ticket.updated_at`, `Ticket.sla_classification`, `Ticket.data_quality_reason`) in `backend/app/services/tickets.py`; document any ticket-lifecycle or data-quality deviations in `specs/001-sla-tracking-dashboard/data-model.md` and `specs/001-sla-tracking-dashboard/plan.md` in the same change set
- [X] T025 [US1] Implement ticket API routes for `POST/GET /api/tickets` and `GET/PATCH /api/tickets/{ticket_id}` with schema validation, newest-first list ordering, `Location` header, `404` for missing detail GET/PATCH, and derived SLA fields including nullable due, classification, and data-quality reason in `backend/app/api/routes/tickets.py`; update `specs/001-sla-tracking-dashboard/contracts/openapi.yaml` in the same change set for any route or response change
- [X] T026 [US1] Register ticket router and dependency wiring, including the injected clock, in `backend/app/main.py` and `backend/app/api/deps.py`
- [X] T027 [P] [US1] Implement ticket list/detail API client functions in `frontend/src/api/client.ts`
- [X] T028 [P] [US1] Implement SLA status badge component with accessible text labels (`Within SLA`, `Overdue`, `Resolved late`, `Data quality`) and an explicit SLA-unavailable state in `frontend/src/components/SlaBadge.tsx`
- [X] T029 [P] [US1] Implement ticket table component showing priority, status, UTC due date or SLA-unavailable state, and SLA badge in `frontend/src/components/TicketTable.tsx`
- [X] T030 [US1] Implement tickets page with create form, list loading/empty/error states, and UTC due-date display in `frontend/src/pages/TicketsPage.tsx`
- [X] T031 [US1] Implement ticket detail page with loading, error, and not-found states; visible UTC label for SLA timestamps; SLA classification badge; data-quality display; and priority/status edit controls in `frontend/src/pages/TicketDetailPage.tsx`
- [X] T032 [US1] Wire ticket routes/navigation and verify US1 pytest/Playwright tests pass for `backend/tests/unit/test_sla.py`, `backend/tests/api/test_tickets.py`, and `frontend/tests/e2e/tickets.spec.ts`

**Checkpoint**: User Story 1 is independently functional and testable as the MVP.

---

## Phase 4: User Story 2 - Dashboard SLA metrics (Priority: P2)

**Goal**: Show total, within-SLA, overdue, resolved-late, data-quality exception, and compliance metrics that reconcile with ticket-level SLA classifications.

**Independent Test**: Seed a dataset with overdue, resolved-late, within-SLA, and no-ticket cases; insert legacy data-quality rows through the test helper; verify dashboard API and UI counts/percentage match the same ticket data.

### Tests for User Story 2 ⚠️

- [X] T033 [P] [US2] Add pytest unit tests in `backend/tests/unit/test_dashboard_service.py` for dashboard aggregation, within-SLA roll-up of `within_sla` + `resolved_on_time`, data-quality exception counting, one-decimal compliance, null compliance on zero tickets, resolved tickets in the total and denominator, the reconciliation equation `within_sla + overdue + resolved_late + data_quality_exceptions = total_tickets`, and `generated_at` equal to the injected UTC clock value and UTC-aware
- [X] T034 [P] [US2] Add pytest API tests in `backend/tests/api/test_dashboard.py` for `GET /api/dashboard/sla` including empty, mixed, resolved-late, legacy data-quality, and reconciliation datasets per contracts/openapi.yaml, with UTC-aware `generated_at` equal to the injected clock value
- [X] T035 [P] [US2] Add Playwright tests in `frontend/tests/e2e/dashboard.spec.ts` for all dashboard metric cards including `data_quality_exceptions`, accessible labels, empty-state `N/A`, dashboard loading and error states, a visible UTC label for `generated_at` where displayed, and reconciliation scenarios

### Implementation for User Story 2

- [X] T036 [US2] Implement dashboard aggregation service and response schema using the shared canonical SLA evaluator and injected UTC clock: total, within-SLA roll-up, overdue, resolved late, data-quality exceptions, compliance percentage, and generated_at per data-model.md (`Dashboard Summary.total_tickets`, `Dashboard Summary.within_sla`, `Dashboard Summary.overdue`, `Dashboard Summary.resolved_late`, `Dashboard Summary.data_quality_exceptions`, `Dashboard Summary.compliance_percentage`, `Dashboard Summary.generated_at`) and contracts/openapi.yaml in `backend/app/services/dashboard.py` and `backend/app/schemas/dashboard.py`; data-quality rows MUST NOT count as within SLA; document any dashboard aggregation or data-quality deviations in `specs/001-sla-tracking-dashboard/data-model.md` and `specs/001-sla-tracking-dashboard/plan.md` in the same change set
- [X] T037 [US2] Implement dashboard API route for `GET /api/dashboard/sla` in `backend/app/api/routes/dashboard.py`; update `specs/001-sla-tracking-dashboard/contracts/openapi.yaml` in the same change set for any dashboard response change
- [X] T038 [US2] Register dashboard router and clock dependency wiring in `backend/app/main.py`
- [X] T039 [P] [US2] Implement dashboard API client function and dashboard summary types including `data_quality_exceptions` in `frontend/src/api/client.ts` and `frontend/src/types/api.ts`
- [X] T040 [P] [US2] Implement reusable metric card component with accessible labels and `N/A` handling in `frontend/src/components/MetricCard.tsx`
- [X] T041 [US2] Implement dashboard page with loading/empty/error states, all six metric cards including data-quality exceptions, and compliance `N/A` handling in `frontend/src/pages/DashboardPage.tsx`
- [X] T042 [US2] Wire dashboard navigation route and verify US2 pytest/Playwright tests pass for `backend/tests/unit/test_dashboard_service.py`, `backend/tests/api/test_dashboard.py`, and `frontend/tests/e2e/dashboard.spec.ts`

**Checkpoint**: User Stories 1 and 2 both work independently; dashboard metrics match ticket classifications and data-quality counts.

---

## Phase 5: User Story 3 - Time-current SLA accuracy (Priority: P3)

**Goal**: Ensure SLA classifications and dashboard metrics reflect the current UTC time on each request, and that page load/refresh re-fetches server-derived values without manual recalculation or ticket edits.

**Independent Test**: Advance the injected backend clock across a due boundary and observe ticket/dashboard API values change without ticket mutation. In the browser, seed an overdue ticket, resolve it through the UI, and confirm badge/dashboard values update only after re-fetching from the server.

### Tests for User Story 3 ⚠️

- [X] T043 [P] [US3] Add pytest API tests in `backend/tests/api/test_tickets.py` proving ticket SLA classification and flags change across injected clock times without ticket edits
- [X] T044 [P] [US3] Add pytest API tests in `backend/tests/api/test_dashboard.py` proving dashboard metrics change across injected clock times without ticket edits
- [X] T045 [P] [US3] Add Playwright test in `frontend/tests/e2e/dashboard.spec.ts` that seeds an overdue ticket, resolves it through the UI, refreshes, and verifies the SLA badge and dashboard reflect freshly fetched server values

### Implementation for User Story 3

- [X] T046 [US3] Add explicit refresh controls and re-fetch state updates for server-derived SLA values in `frontend/src/pages/TicketsPage.tsx`, `frontend/src/pages/TicketDetailPage.tsx`, and `frontend/src/pages/DashboardPage.tsx`
- [X] T047 [US3] Verify US3 pytest/Playwright tests pass for `backend/tests/api/test_tickets.py`, `backend/tests/api/test_dashboard.py`, and `frontend/tests/e2e/dashboard.spec.ts`

**Checkpoint**: All user stories are independently functional; SLA values are current on every request and refresh.

---

## Phase 6: Polish & Cross-Cutting Concerns

**Purpose**: Final cross-story hardening and acceptance validation.

- [X] T048 Run `npm run typecheck` (`tsc --noEmit`) across `frontend/src` and `frontend/tests`, fix all reported type errors, and confirm the `typecheck` script is configured in `frontend/package.json` and `frontend/tsconfig.json`
- [X] T049 [P] Perform a final documentation audit and correct any drift in `specs/001-sla-tracking-dashboard/plan.md`, `specs/001-sla-tracking-dashboard/quickstart.md`, `specs/001-sla-tracking-dashboard/research.md`, `specs/001-sla-tracking-dashboard/data-model.md`, and `specs/001-sla-tracking-dashboard/contracts/`; behavior, data-shape, test-strategy, and API-contract updates are expected to have been made in the relevant story and implementation tasks, so T049 is an audit rather than the first documentation update
- [X] T050 [P] Run the full backend pytest suite across `backend/tests/unit/test_sla.py`, `backend/tests/unit/test_dashboard_service.py`, `backend/tests/api/test_tickets.py`, `backend/tests/api/test_dashboard.py`, and `backend/tests/api/test_testing_routes.py`, and fix regressions
- [X] T051 [P] Run the full Playwright suite across `frontend/tests/e2e/tickets.spec.ts`, `frontend/tests/e2e/dashboard.spec.ts`, and `frontend/tests/e2e/fixtures.ts`, and fix regressions
- [X] T052 Validate manual quickstart scenarios and confirm constitution gates (UTC clock, schema validation, test-only fixtures, canonical classification, no silent data-quality compliance, typecheck) in `specs/001-sla-tracking-dashboard/quickstart.md`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies - can start immediately.
- **Foundational (Phase 2)**: Depends on Setup completion - BLOCKS all user stories.
- **User Story 1 (Phase 3)**: Depends on Foundational completion - MVP.
- **User Story 2 (Phase 4)**: Depends on Foundational completion and reuses the shared canonical SLA evaluator and ticket data; independently testable with seeded and legacy data-quality rows.
- **User Story 3 (Phase 5)**: Depends on US1/US2 endpoints and pages; time-boundary behavior is proven at the API layer with the injected clock, while browser refresh behavior builds on existing pages.
- **Polish (Phase 6)**: Depends on all desired user stories being complete.

### User Story Dependencies

- **US1 (P1)**: No dependency on other user stories after Phase 2.
- **US2 (P2)**: Depends on shared canonical SLA evaluator, Ticket model, and seeded/legacy data from Phase 2; remains independently verifiable through dashboard API/UI tests.
- **US3 (P3)**: Depends on US1/US2 endpoints and pages for refresh verification; the fixture guard and clock behavior are independently verifiable.

### Within Each User Story

- Tests MUST be written and FAIL before implementation.
- Models/schemas before services.
- Services before routes.
- API/types before pages that consume them.
- Clock injection and canonical classification are required in every SLA-related service.
- Story tests pass before moving to the next priority.

### Parallel Opportunities

- T003 and T005 can run in parallel after T001.
- T004 must wait for T002 because both modify `backend/pyproject.toml`.
- T009, T010, T013, T014, T015 can run in parallel after T006-T008 are started as needed.
- T017 depends on T009 and T016; T019 and T020 can run in parallel after T017-T018.
- US1 tests T021-T023 can run in parallel.
- US1 UI tasks T028 and T029 can run in parallel after T014/T027.
- US2 tests T033-T035 can run in parallel.
- US2 tasks T039 and T040 can run in parallel after T036 contract is stable.
- US3 tests T043-T045 can run in parallel after US1/US2 implementation exists.
- T049, T050, and T051 can run in parallel after all user stories are complete; T048 must complete before T052.
- No two concurrently scheduled `[P]` tasks modify the same file. Each `[P]` marker assumes the task's listed prerequisites are already complete; it does not assert that the task has no prerequisites.

## Parallel Example: Setup

```bash
# After T001:
Task: "T003 [P] Initialize frontend project and typecheck script"
Task: "T005 [P] Configure Playwright"

# T004 depends on T002 because both modify backend/pyproject.toml:
Task: "T002 Initialize backend project"
Task: "T004 Configure backend pytest after T002"
```

## Parallel Example: User Story 1

```bash
# Launch US1 tests together:
Task: "T021 [US1] Unit tests in backend/tests/unit/test_sla.py"
Task: "T022 [US1] API tests in backend/tests/api/test_tickets.py"
Task: "T023 [US1] Playwright tests in frontend/tests/e2e/tickets.spec.ts"

# Launch US1 UI components together after API types/client are ready:
Task: "T028 [US1] SlaBadge in frontend/src/components/SlaBadge.tsx"
Task: "T029 [US1] TicketTable in frontend/src/components/TicketTable.tsx"
```

## Parallel Example: User Story 2

```bash
# Launch US2 tests together:
Task: "T033 [US2] Dashboard unit tests in backend/tests/unit/test_dashboard_service.py"
Task: "T034 [US2] Dashboard API tests in backend/tests/api/test_dashboard.py"
Task: "T035 [US2] Playwright dashboard tests in frontend/tests/e2e/dashboard.spec.ts"
```

## Parallel Example: User Story 3

```bash
# Launch US3 time/refresh verification together after US1/US2 endpoints exist:
Task: "T043 [US3] Ticket clock tests in backend/tests/api/test_tickets.py"
Task: "T044 [US3] Dashboard clock tests in backend/tests/api/test_dashboard.py"
Task: "T045 [US3] Playwright refresh test in frontend/tests/e2e/dashboard.spec.ts"
```

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup.
2. Complete Phase 2: Foundational (CRITICAL - blocks all stories).
3. Complete Phase 3: User Story 1.
4. **STOP and VALIDATE**: Run US1 tests and confirm per-ticket SLA due/classification behavior.
5. Demo the ticket list/detail flow.

### Incremental Delivery

1. Setup + Foundational → foundation ready.
2. Add US1 → test independently → demo MVP.
3. Add US2 → test independently → demo dashboard and data-quality counts.
4. Add US3 → test independently → demo current-time accuracy and refresh behavior.
5. Finish with typecheck, full suites, and manual verification.

### Parallel Team Strategy

With multiple developers:

1. Team completes Setup + Foundational together.
2. After Foundational:
   - Developer A: US1 backend SLA/ticket flow.
   - Developer B: US1 frontend ticket views.
   - Developer C: US2 dashboard backend and UI once the shared canonical evaluator is stable.
3. US3 adds refresh controls and clock-advancement verification across both stories.
4. Polish runs typecheck, documentation, and full suites.

## Notes

- [P] tasks = no file overlap with other concurrently running tasks; listed prerequisites must already be complete.
- [Story] labels map tasks to spec user stories for traceability.
- Every task includes an exact file path.
- SLA rules, canonical classification, schema validation, and test-only fixture guards are non-negotiable per the constitution.
- Data-quality exceptions are never within SLA; they are exposed through `sla_classification`, `data_quality_reason`, and the dashboard `data_quality_exceptions` count.
- Direct `datetime.now()` calls are prohibited in business logic; use the injected UTC clock.
- Do not add business-hours logic, notifications, historical reporting, or auth beyond existing assumptions.
