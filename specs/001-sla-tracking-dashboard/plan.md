# Implementation Plan: SLA Tracking Dashboard

**Branch**: `001-sla-tracking-dashboard` | **Date**: 2026-12-08 | **Updated**: 2026-12-09 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-sla-tracking-dashboard/spec.md`

## Summary

Add priority-based SLA tracking to a support ticket application. The backend calculates each ticket's SLA due timestamp from its immutable creation timestamp and priority and derives one canonical SLA classification (`within_sla`, `overdue`, `resolved_on_time`, `resolved_late`, or `data_quality_exception`) against the current UTC time, exposing those values through the ticket API. The dashboard aggregates total, within-SLA, overdue, resolved-late, data-quality exception, and compliance metrics from the same evaluator. The frontend displays per-ticket due dates, classifications, data-quality states, and status badges plus the dashboard summary.

The repository currently contains only Spec Kit scaffolding. This plan therefore establishes the baseline ticket application together with the SLA feature: a FastAPI + SQLAlchemy backend using SQLite, a React + TypeScript SPA built with Vite, pytest coverage for SLA and API behavior, and Playwright end-to-end coverage.

## Technical Context

**Language/Version**: Python 3.11+; TypeScript 5.x; Node.js 20 LTS

**Primary Dependencies**: FastAPI, Uvicorn, SQLAlchemy 2.x, Pydantic v2, pydantic-settings; React 19, React Router 7, Vite 6

**Storage**: SQLite file database accessed through SQLAlchemy 2.x ORM; schema created on application startup; no migration tool in v1

**Testing**: pytest 8 with FastAPI TestClient/httpx for unit and API tests; Playwright 1.4x for end-to-end tests

**Target Platform**: Local developer machines and CI (Windows, macOS, Linux); modern Chromium browser; single backend process

**Project Type**: Web application with separate backend API and frontend SPA

**Performance Goals**: Dashboard API p95 under 500 ms with up to 5,000 tickets; ticket list p95 under 300 ms at the same scale

**Constraints**: Calendar-hour SLA math only; UTC timestamps internally; no business hours, holidays, or SLA pause clocks; server is the sole source of SLA truth; no authentication is introduced by this feature

**Scale/Scope**: One support queue with up to roughly 5,000 tickets; four priorities and three statuses; dashboard, ticket list, ticket detail, and create/edit flows; no pagination or dashboard filtering in v1

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

The project constitution at `.specify/memory/constitution.md` is ratified as version 1.0.0 on 2026-12-09. This plan is evaluated against all ten ratified principles.

| Principle | Gate | Status | Evidence |
|-----------|------|--------|----------|
| I. Layered Architecture Separation | Routes delegate; SLA rules live in services; persistence stays out of HTTP/UI | PASS | `services/sla.py`, `services/tickets.py`, and `services/dashboard.py` own business logic; route modules validate, wire dependencies, and return responses. |
| II. UTC Time and Injectable Clock | UTC-aware values; injected clock in all business logic; no direct `datetime.now()` | PASS | Clock dependency in `api/deps.py`; SLA, ticket, and dashboard services consume it; tests override it. |
| III. SLA Rule Test Coverage | Every SLA rule covered by pytest and Playwright where user-visible | PASS | Unit tests cover priority windows, boundaries, resolved states, priority changes, reopen, and data-quality cases; API and E2E tests cover the contract and views. |
| IV. Validated API Contracts | Validated request/response schemas and documented fields | PASS | Pydantic schemas, OpenAPI contract, validation tests, and 404/422 behavior are required. |
| V. Typed Frontend Components | TypeScript with explicit props/state/API types; no unjustified `any` | PASS | Shared API types and typed client; `npm run typecheck` runs `tsc --noEmit` as a completion gate. |
| VI. Consistent SLA Logic | One canonical evaluator feeds ticket and dashboard classifications | PASS | Dashboard aggregation consumes the same classification result used by ticket responses. |
| VII. Test-Only Fixture Controls | Fixture routes registered only in test mode and tested as unavailable otherwise | PASS | Conditional registration; reset/seed guard tests; fixture validation tests. |
| VIII. Test-Verified Completion | Relevant tests pass before a task is considered complete | PASS | Per-story verification tasks, full pytest suite, full Playwright suite, and typecheck gate. |
| IX. Documented Architectural Decisions | Time, SLA derivation, storage, contracts, test strategy, and deviations documented | PASS | `research.md`, `data-model.md`, OpenAPI, test-fixture contract, and this plan record the decisions. |
| X. Explicit Data-Quality Handling | Missing/invalid priority or resolution evidence never counted as within SLA | PASS | Explicit `data_quality_exception` classification, reason, nullable due timestamp for invalid priority, dashboard exception count, and dedicated tests. |

**Post-Design Re-check**: PASS. Phase 1 introduces no additional services, storage engines, or test frameworks. The Complexity Tracking table remains empty. The specification, data model, OpenAPI contract, and task list agree on the five-value SLA classification and data-quality representation.

## Project Structure

### Documentation (this feature)

```text
specs/001-sla-tracking-dashboard/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── openapi.yaml
│   └── test-fixtures.md
├── checklists/
│   └── requirements.md
└── tasks.md              # generated task list
```

### Source Code (repository root)

```text
backend/
├── app/
│   ├── main.py
│   ├── core/
│   │   └── config.py
│   ├── db.py
│   ├── models/
│   │   └── ticket.py
│   ├── schemas/
│   │   ├── ticket.py
│   │   └── dashboard.py
│   ├── services/
│   │   ├── sla.py
│   │   ├── tickets.py
│   │   ├── dashboard.py
│   │   └── testing.py
│   └── api/
│       ├── deps.py
│       └── routes/
│           ├── tickets.py
│           ├── dashboard.py
│           └── testing.py
├── tests/
│   ├── conftest.py
│   ├── unit/
│   │   ├── test_sla.py
│   │   └── test_dashboard_service.py
│   └── api/
│       ├── test_tickets.py
│       ├── test_dashboard.py
│       └── test_testing_routes.py
└── pyproject.toml

frontend/
├── src/
│   ├── api/
│   │   └── client.ts
│   ├── components/
│   │   ├── Layout.tsx
│   │   ├── MetricCard.tsx
│   │   ├── SlaBadge.tsx
│   │   └── TicketTable.tsx
│   ├── pages/
│   │   ├── DashboardPage.tsx
│   │   ├── TicketsPage.tsx
│   │   └── TicketDetailPage.tsx
│   ├── types/
│   │   └── api.ts
│   ├── App.tsx
│   ├── main.tsx
│   └── styles.css
├── tests/
│   └── e2e/
│       ├── dashboard.spec.ts
│       ├── fixtures.ts
│       └── tickets.spec.ts
├── playwright.config.ts
├── vite.config.ts
├── tsconfig.json
└── package.json
```

**Structure Decision**: Use a two-project web application layout. The backend owns all SLA calculation and dashboard aggregation; the frontend only renders API responses and sends ticket changes. SQLite keeps local setup and automated testing dependency-free. The Vite development server proxies `/api` to `http://localhost:8000`, so browser code uses same-origin relative URLs.

## Implementation Approach

### Backend

- Persist tickets only. Do not store SLA due dates, classifications, or flags; derive them at read time from `created_at`, `priority`, `status`, `resolved_at`, and the current UTC clock. This keeps priority changes and the passage of time automatically reflected without background jobs.
- Centralize rules in `services/sla.py`:
  - priority-to-hours policy: Critical 4, High 8, Medium 24, Low 48;
  - UTC normalization for values loaded from SQLite;
  - one canonical classification result: `within_sla`, `overdue`, `resolved_on_time`, `resolved_late`, or `data_quality_exception`;
  - `data_quality_reason` values `missing_or_invalid_priority` and `missing_resolution_timestamp`;
  - nullable due timestamp when priority is missing or unrecognized;
  - injectable clock so tests can evaluate boundaries deterministically.
- Business logic MUST obtain the current time from the injected `Clock` dependency. Direct `datetime.now()` calls are prohibited in SLA, ticket, and dashboard services; only the default clock provider may call the real clock.
- Data-quality rules:
  - a missing/unrecognized priority produces `data_quality_exception` with no SLA due timestamp and reason `missing_or_invalid_priority`;
  - a resolved ticket with no trustworthy `resolved_at` produces `data_quality_exception` with reason `missing_resolution_timestamp`;
  - data-quality tickets are never within SLA, never overdue, and never resolved late;
  - invalid-priority reason takes precedence when both conditions apply.
- Ticket endpoints:
  - `GET /api/tickets` returns all tickets ordered newest first, each with derived SLA fields, nullable due timestamp, classification, and data-quality reason.
  - `POST /api/tickets` creates a ticket with status `open`, a server-generated UTC creation timestamp, no resolution timestamp, and a `Location` header.
  - `GET /api/tickets/{id}` returns one ticket with derived SLA fields or `404` when absent.
  - `PATCH /api/tickets/{id}` updates editable fields or returns `404` when absent. Changing priority recalculates the due timestamp implicitly because it is derived from creation time. Entering `resolved` records `resolved_at`; leaving `resolved` clears it; non-priority edits do not shift the due timestamp.
- New writes validate priority and status enums, subject length, and patch payloads through FastAPI/Pydantic. Legacy rows with invalid priority or missing resolution evidence are still exposed through the read model as data-quality exceptions. FastAPI's default `detail` error shape is the public error contract for 404 and 422 responses.
- Dashboard endpoint computes metrics from the same ticket list and canonical SLA evaluator used by ticket responses:
  - total includes every ticket, including resolved tickets and data-quality exceptions;
  - within SLA counts classifications `within_sla` and `resolved_on_time`;
  - overdue counts only `overdue`;
  - resolved late counts only `resolved_late`;
  - data-quality exceptions count only `data_quality_exception`;
  - `within_sla + overdue + resolved_late + data_quality_exceptions = total_tickets`;
  - compliance is within-SLA divided by total, rounded to one decimal, or `null` when no tickets exist; exceptions remain in the denominator and are surfaced rather than counted as compliant.
- Use a server-side `Clock` dependency returning `datetime.now(timezone.utc)`. Tests override it to pin `now`.
- Expose test-only reset and seed routes only when `APP_ENV=test`. They are not registered in normal runs and are used by Playwright to create deterministic overdue and resolved-late fixtures. Seed routes validate their payloads and do not create legacy data-quality rows; API tests insert those rows through a test-only helper.
- Keep the fixture routes thin: the test-fixture service at `backend/app/services/testing.py` owns all reset/seed validation and persistence, including ticket creation and deletion. Route handlers in `backend/app/api/routes/testing.py` only parse requests, delegate to the service, and return responses; they MUST NOT contain direct SQL/ORM operations. The service is part of Phase 2, so the foundation checkpoint and user-story ordering remain valid.

### Frontend

- Build a Vite React SPA with routes for the dashboard, ticket list, and ticket detail. Provide a create form on the ticket list and edit controls on the detail page for priority and status.
- Render due timestamps explicitly in UTC with a visible "UTC" label so acceptance checks do not depend on the browser timezone. When `sla_due_at` is null, show an explicit "SLA unavailable" or data-quality state rather than an empty cell. Display a text badge for `Within SLA`, `Overdue`, `Resolved late`, or `Data quality`; color is supplementary, not the sole signal. Both `within_sla` and `resolved_on_time` classifications display as `Within SLA`.
- Show dashboard cards for total, within SLA, overdue, resolved late, data-quality exceptions, and compliance. Render `N/A` when compliance is `null`.
- Fetch on page load and provide a refresh control. No polling is required; the backend re-evaluates current time on every request.
- Provide loading, empty, error, and not-found states. Use semantic tables, labels, and accessible names for badges and controls.
- Keep the API client typed against `types/api.ts`; fail visibly on non-2xx responses. The frontend completion gate includes `npm run typecheck`, configured with `tsc --noEmit`.

### Testing

- **Unit tests (`pytest`)**: all four priority windows; weekend and overnight spans; UTC normalization and exact-due boundary; unresolved overdue before/at/after due; resolved before due as `resolved_on_time`; resolved exactly at due as `resolved_on_time`; resolved after due as `resolved_late`; missing `resolved_at` as `data_quality_exception` with `missing_resolution_timestamp`; missing/unrecognized priority as `data_quality_exception` with `missing_or_invalid_priority` and null due; non-priority edits preserving due; priority changes recalculating from creation; reopen retaining original due; dashboard aggregate math, within-SLA roll-up, data-quality count, one-decimal compliance, no-ticket `null`, and reconciliation.
- **API tests (`pytest`)**: create/list/get/update tickets; list ordering by creation descending; `Location` header on create; UTC serialization; nullable priority/due and data-quality fields for legacy rows; resolution timestamp set and cleared; 404 on ticket detail GET/PATCH; 422 validation behavior; dashboard values match ticket classifications; test-only fixture routes validate reset/seed payloads and return 404 outside `APP_ENV=test`.
- **End-to-end (`Playwright`)**: seed known tickets through the test-only endpoint, then verify dashboard cards including data-quality exceptions, ticket due dates, visible UTC labels, overdue badges, resolved-late exclusion, resolved-not-overdue behavior, refresh behavior, and create/edit flows. Cover the required frontend states: ticket-list loading/empty/error, ticket-detail loading/error/not-found, and dashboard loading/error. Use one worker and reset state between tests to avoid shared-SQLite races.
- **Frontend typecheck**: `npm run typecheck` runs `tsc --noEmit` across `frontend/src` and `frontend/tests`.
- **Acceptance mapping**: deterministic SLA boundaries and data-quality cases map to unit tests; API field exposure, 404, ordering, `Location`, and fixture validation map to API tests; dashboard reconciliation, resolved exclusion, and data-quality count map to both API and E2E tests; current-time transitions map to unit/API tests with the injected clock.

## Key Design Decisions

| Decision | Choice | Rationale |
|----------|--------|-----------|
| Where SLA values live | Derived at read time, not stored | Eliminates stale flags, background recalculation, and priority-change synchronization bugs |
| Time handling | Timezone-aware UTC values with a normalization helper and injected `Clock` | SQLite may return naive datetimes; explicit normalization preserves calendar-hour correctness and injected time makes boundaries deterministic |
| SLA classification | Five-value canonical result: `within_sla`, `overdue`, `resolved_on_time`, `resolved_late`, `data_quality_exception` | One explicit result prevents boolean combinations from misclassifying missing data |
| Data-quality representation | Nullable priority/due, `data_quality_reason`, and dashboard exception count | Legacy invalid rows are visible and never counted as compliant without inventing a second rule set |
| Backend data store | SQLite through SQLAlchemy | No external dependency for a single-queue application; easy deterministic tests |
| Dashboard aggregation | Load tickets and evaluate in the service layer | Same evaluator as per-ticket responses guarantees reconciliation; fine at 5,000 tickets |
| API ownership of SLA | Server computes all SLA fields | Browser clock or locale differences cannot change compliance results |
| Frontend stack | React 19 + Vite + React Router | Matches mandated stack with minimal build and routing complexity |
| Compliance representation | Nullable percentage, one decimal, `null` for no tickets | Avoids a misleading 0% when no data exists |
| E2E fixtures | Guarded test-only reset/seed endpoints | Enables deterministic overdue cases without waiting or exposing production test hooks |
| Fixture route layering | Thin routes delegate to `backend/app/services/testing.py` | Keeps ORM/persistence out of route handlers and preserves the Phase 2 foundation checkpoint |
| Legacy data quality | Persistence permits legacy invalid rows; API validates new writes; evaluator classifies legacy rows | Preserves FR-007/FR-025 behavior without allowing new invalid records through the public API |

## Risks & Mitigations

| Risk | Mitigation |
|------|------------|
| SQLite returns naive datetimes | Normalize every persisted/loaded timestamp to UTC in the SLA service and API serialization tests |
| Frontend and backend clocks differ | Never calculate overdue or compliance in the browser; display server-derived values only |
| E2E cannot create past-due tickets through the normal API | Use `APP_ENV=test`-guarded seed routes that accept explicit creation/resolution timestamps |
| Parallel E2E tests share one SQLite database | Configure Playwright with one worker and reset state per test |
| No authentication exists in the baseline repository | Keep deployment local; place behind existing authentication or a trusted reverse proxy before exposure |
| Historical resolved tickets may lack resolution timestamps | Enforce `resolved_at` when entering `resolved`; classify legacy missing values as `data_quality_exception` and expose the dashboard exception count |
| Legacy tickets may have missing/unrecognized priority | Permit legacy persistence, enforce priority on new writes, expose null priority/due with `data_quality_reason`, and test data-quality API output |
| Data-quality fields drift between spec, model, and contract | Keep classification/reason definitions identical across spec, data-model, OpenAPI, tests, and frontend types; include reconciliation assertions |
| Dashboard loads all tickets | Acceptable at the stated 5,000-ticket scale; add server-side aggregation/pagination if scale grows |

## Phase 0 Output

Research is consolidated in [research.md](./research.md). All technical unknowns are resolved; no `NEEDS CLARIFICATION` markers remain.

## Phase 1 Output

- [data-model.md](./data-model.md) — ticket entity, derived SLA classification, validation rules, and state transitions.
- [contracts/openapi.yaml](./contracts/openapi.yaml) — public REST contract.
- [contracts/test-fixtures.md](./contracts/test-fixtures.md) — guarded E2E fixture contract.
- [quickstart.md](./quickstart.md) — setup and end-to-end validation guide.

## Complexity Tracking

> No constitution violations or additional complexity require justification.

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| None | N/A | N/A |

## Next Step

Implement tasks in `tasks.md` in dependency order, starting with Phase 1. Do not begin implementation until the specification, data model, OpenAPI contract, fixture contract, and task dependencies agree.
