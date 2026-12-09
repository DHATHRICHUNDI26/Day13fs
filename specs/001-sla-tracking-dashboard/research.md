# Research: SLA Tracking Dashboard

**Feature**: `specs/001-sla-tracking-dashboard/spec.md` | **Date**: 2026-12-08

## Purpose

Resolve the technical choices needed to plan the SLA Tracking Dashboard. The repository has no application code, so the research also establishes the baseline ticket application structure that the feature extends.

## Unknowns

No `NEEDS CLARIFICATION` items remain. Versions, storage, API shape, time handling, aggregation, frontend tooling, and test strategy are all resolved below.

## Decisions

### 1. Repository baseline and deployment shape

- **Decision**: Build a two-project web application with `backend/` (FastAPI) and `frontend/` (React + TypeScript), managed from one repository.
- **Rationale**: The browser needs a dedicated SPA while SLA truth must remain server-side. A single repository keeps contracts, tests, and local startup coordinated for a small support tool.
- **Alternatives considered**:
  - Server-rendered templates only: rejected because the mandated frontend is React/TypeScript.
  - Separate repositories: rejected as unnecessary overhead for one feature and one team.

### 2. Backend framework and API style

- **Decision**: Use FastAPI with Pydantic v2 schemas and REST/JSON endpoints under `/api`.
- **Rationale**: FastAPI is mandated, provides request/response validation from type hints, and produces OpenAPI documentation that can serve as the contract. REST is sufficient for ticket CRUD and a read-only dashboard summary.
- **Alternatives considered**:
  - GraphQL: rejected as unnecessary for a small, fixed resource model.
  - Server actions or RPC-style endpoints: rejected because a conventional REST contract is easier to test and document.

### 3. Persistence

- **Decision**: Use SQLite through SQLAlchemy 2.x ORM, with schema creation on startup and no migration tool in v1.
- **Rationale**: The application is a single-queue internal tool with no external database requirement. SQLite keeps local setup and automated tests dependency-free and deterministic.
- **Alternatives considered**:
  - PostgreSQL: rejected for v1 because it adds operational setup without a current multi-user or concurrency need.
  - In-memory-only storage: rejected because ticket data must survive a restart during manual validation.
  - Alembic migrations: deferred until the schema is deployed beyond a disposable local database.

### 4. SLA calculation location and persistence

- **Decision**: Derive `sla_due_at`, `sla_classification`, `data_quality_reason`, `is_overdue`, and `is_resolved_late` at read time from persisted ticket fields. Do not store SLA flags, classifications, or the due timestamp.
- **Rationale**: The spec requires due dates anchored to creation time and evaluated against the current time. Derivation guarantees that priority changes recalculate due dates, resolved tickets never become overdue, and time-based transitions need no background job or cache invalidation. A single canonical classification can serve both ticket responses and dashboard metrics without boolean combinations misclassifying missing data.
- **Alternatives considered**:
  - Stored `sla_due_at` column: workable, but requires updates on creation and priority change and risks divergence.
  - Stored `is_overdue` flag with scheduled refresh: rejected because it goes stale between refreshes.
  - Client-side calculation: rejected because browser clocks and timezone differences would undermine compliance consistency.

### 5. UTC and time handling

- **Decision**: Use timezone-aware UTC datetimes throughout the backend. Normalize SQLite-returned values to UTC before evaluation or serialization. Inject the current time through a clock dependency defaulting to `datetime.now(timezone.utc)`.
- **Rationale**: Calendar-hour math must not be affected by local timezones or daylight-saving transitions. SQLite does not reliably preserve timezone offsets, so an explicit normalization boundary is required. An injectable clock makes exact-boundary tests deterministic.
- **Alternatives considered**:
  - Store UTC as naive datetimes with an implicit convention: rejected because the convention is easy to violate.
  - Store epoch integers: workable, but less readable in the database and still needs conversion at the API boundary.
  - Use local server time: rejected because it violates the spec's UTC requirement and daylight-saving expectations.

### 6. Dashboard aggregation

- **Decision**: Compute dashboard metrics in the service layer from the same ticket evaluator used for per-ticket responses.
- **Rationale**: The acceptance criteria require dashboard counts to match ticket-level data. Sharing one classification function removes duplicate rules. At the stated 5,000-ticket scale, loading and evaluating tickets in Python is fast enough and simpler than duplicating the logic in SQL.
- **Alternatives considered**:
  - SQL aggregation with case expressions: faster at large scale but duplicates SLA rules and increases drift risk.
  - Materialized summary table: rejected because the dashboard is current-state only and no historical snapshots are required.
  - Cached metrics: rejected because caching would introduce staleness relative to the current clock.

### 7. Frontend framework and build

- **Decision**: Use React 19 with TypeScript, Vite, and React Router. Use a small typed `fetch` client, local component state/hooks, and plain CSS.
- **Rationale**: Vite provides a fast SPA development loop and a simple proxy for `/api`. React Router covers dashboard, list, and detail routes. A data-fetching library is not necessary for three read-oriented views and two mutations.
- **Alternatives considered**:
  - Next.js: rejected because server rendering and a Node runtime are not needed for an internal SPA.
  - TanStack Query: useful but unnecessary for this small surface; can be added later if caching needs grow.
  - Component library: rejected to keep styling and accessibility behavior explicit.

### 8. API validation and errors

- **Decision**: Use Pydantic enums and field constraints for requests. Return FastAPI's default `{"detail": ...}` error body for 404 and 422 responses. Return `null` compliance only when there are zero tickets. Keep response schemas nullable where legacy data-quality rows require it: `priority`, `sla_due_at`, and `data_quality_reason`.
- **Rationale**: Default FastAPI behavior is well understood, requires no custom error framework, and is easy for the frontend to surface. Enum validation prevents invalid priorities and statuses from entering through the public API while explicit nullable response fields allow legacy invalid rows to be represented as data-quality exceptions.
- **Alternatives considered**:
  - Custom problem-details error envelope: better for large public APIs but unnecessary here.
  - Free-form priority/status strings: rejected because the SLA policy is a closed set.

### 9. Status and resolution lifecycle

- **Decision**: Use three statuses: `open`, `in_progress`, and `resolved`. Any transition into `resolved` records `resolved_at`; transitioning out of `resolved` clears it; remaining in `resolved` preserves the existing timestamp.
- **Rationale**: The spec exempts only Resolved from overdue evaluation. A minimal status set supports ticket work without inventing terminal states that would need separate SLA rules. Clearing on reopen ensures the next resolution records the most recent transition, as required by FR-025.
- **Alternatives considered**:
  - Additional Closed/Cancelled states: rejected because the clarified requirement says only Resolved is exempt.
  - Keeping `resolved_at` after reopening: rejected because the ticket is no longer resolved and the timestamp must represent the most recent resolution transition.

### 10. Test strategy and deterministic time

- **Decision**: Use pytest for unit and API tests, with dependency override for the clock and an in-memory SQLite database per test. Use Playwright for browser E2E tests with one worker and per-test reset.
- **Rationale**: Unit tests can cover all time boundaries without waiting. API tests verify serialization and reconciliation. E2E verifies the visible dashboard and ticket flows. One worker avoids shared SQLite write races in E2E.
- **Alternatives considered**:
  - Freezegun-based tests only: rejected because an explicit injected clock keeps the production time boundary visible and avoids monkey-patching global time.
  - Multiple Playwright workers with one database: rejected because reset operations would race.
  - E2E only: rejected because exact due-time boundaries and dashboard math are more reliably tested below the browser.

### 11. Deterministic E2E fixtures

- **Decision**: Register `POST /api/testing/reset` and `POST /api/testing/seed` only when `APP_ENV=test`. Seed accepts explicit UTC creation/resolution timestamps and statuses.
- **Rationale**: The normal API intentionally cannot backdate tickets. Without a controlled fixture path, E2E tests could not produce overdue or resolved-late tickets without waiting hours. Guarded routes keep this capability out of normal runs while preserving realistic browser flows.
- **Alternatives considered**:
  - Directly writing to SQLite from Playwright: rejected because it couples the test runner to the schema and bypasses validation.
  - Waiting for real SLA windows: rejected as slow and flaky.
  - Allowing `created_at` in the public create schema: rejected because clients must not control SLA anchors.
  - A separate fake clock endpoint: more complex than seeding timestamps; seeded data already exercises the real evaluator.

### 12. Authentication and security

- **Decision**: Do not add authentication in this feature. The application is intended for local/internal use until placed behind existing authentication or a trusted reverse proxy. Test-only routes are absent unless `APP_ENV=test`.
- **Rationale**: The specification assumes existing authentication but the repository has no auth baseline. Adding an auth system here would expand scope well beyond SLA tracking. Guarding test routes prevents fixture endpoints from becoming a production data-write path.
- **Alternatives considered**:
  - Build session or OAuth authentication: out of scope and not requested.
  - Leave test routes enabled by default: rejected as a security and data-integrity risk.

### 13. Compliance representation and rounding

- **Decision**: Backend returns `compliance_percentage` rounded to one decimal place, or `null` when `total_tickets` is zero. Frontend displays `null` as `N/A`.
- **Rationale**: Rounding server-side ensures the API, tests, and UI agree on the displayed value. `null` distinguishes "no data" from a real 0% compliance result.
- **Alternatives considered**:
  - Return full floating-point precision: workable but invites display/test mismatches.
  - Return 0% for empty data: rejected because the spec explicitly calls for not applicable.

### 14. Constitution status

- **Decision**: Apply the ratified constitution at `.specify/memory/constitution.md`, version 1.0.0 ratified on 2026-12-09, including all ten principles and the development workflow gates.
- **Rationale**: The constitution now contains enforceable project principles for layered architecture, UTC/injected time, SLA test coverage, validated contracts, typed frontend code, consistent SLA logic, test-only fixtures, test-verified completion, documented decisions, and explicit data-quality handling. Planning, implementation, and task verification must be evaluated against those principles.
- **Alternatives considered**:
  - Treat the constitution as an unratified placeholder: rejected because the file is ratified and enforceable.
  - Defer constitution review until after implementation: rejected because the plan, task list, and tests depend on the ratified gates.

### 15. Data-quality representation

- **Decision**: Represent every ticket with one canonical `sla_classification`: `within_sla`, `overdue`, `resolved_on_time`, `resolved_late`, or `data_quality_exception`. A missing/unrecognized priority produces `data_quality_exception` with reason `missing_or_invalid_priority` and a null due timestamp. A resolved ticket missing `resolved_at` produces `data_quality_exception` with reason `missing_resolution_timestamp`. The dashboard exposes `data_quality_exceptions`, and `within_sla + overdue + resolved_late + data_quality_exceptions = total_tickets`.
- **Rationale**: Boolean field combinations previously allowed a resolved ticket with a missing resolution timestamp to look within SLA. An explicit classification and reason make the data-quality state observable in the API and dashboard, keep compliance from being inflated, and give unit/API tests a precise contract.
- **Alternatives considered**:
  - Infer data quality from null fields on the frontend: rejected because the browser would duplicate SLA rules and could disagree with the server.
  - Exclude data-quality rows from totals: rejected because it hides their existence and breaks reconciliation with the stored ticket population.
  - Add a separate dashboard endpoint for exceptions: rejected as unnecessary for one count.

## Summary

| Area | Resolved choice |
|------|-----------------|
| Architecture | FastAPI backend + React/TypeScript SPA |
| Storage | SQLite via SQLAlchemy 2.x |
| SLA values | Derived at read time with an injected UTC clock |
| SLA classification | `within_sla`, `overdue`, `resolved_on_time`, `resolved_late`, `data_quality_exception` |
| Data quality | Explicit reason, nullable due for invalid priority, dashboard exception count |
| Dashboard | Service-layer aggregation using the shared canonical evaluator |
| Frontend | React 19, Vite, React Router, typed fetch client, `tsc --noEmit` gate |
| Tests | pytest unit/API + Playwright E2E |
| E2E data | Test-only reset/seed routes guarded by `APP_ENV=test` |
| Constitution | Ratified v1.0.0 with ten enforceable principles |
| Auth | Deferred; local deployment until existing auth is supplied |
