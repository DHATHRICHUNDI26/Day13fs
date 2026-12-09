<!--
Sync Impact Report
- Version change: template (unversioned) -> 1.0.0
- Modified principles:
  - Template Principle 1 placeholder -> I. Layered Architecture Separation
  - Template Principle 2 placeholder -> II. UTC Time and Injectable Clock
  - Template Principle 3 placeholder -> III. SLA Rule Test Coverage
  - Template Principle 4 placeholder -> IV. Validated API Contracts
  - Template Principle 5 placeholder -> V. Typed Frontend Components
- Added sections:
  - Principle VI. Consistent SLA Logic
  - Principle VII. Test-Only Fixture Controls
  - Principle VIII. Test-Verified Completion
  - Principle IX. Documented Architectural Decisions
  - Principle X. Explicit Data-Quality Handling
  - Technical and Security Constraints
  - Development Workflow and Quality Gates
- Removed sections:
  - Template placeholder sections replaced with concrete project sections
- Templates requiring updates:
  - .specify/templates/plan-template.md ✅ reviewed; Constitution Check remains generic
  - .specify/templates/spec-template.md ✅ reviewed; no constitution-specific coupling
  - .specify/templates/tasks-template.md ✅ reviewed; test and structure guidance compatible
  - .specify/templates/checklist-template.md ✅ reviewed; no constitution-specific coupling
- Follow-up TODOs: None
-->
# SLA Tracking Dashboard Constitution

## Core Principles

### I. Layered Architecture Separation

Backend code MUST keep API routes, business logic, and database access in separate modules.
Route handlers MUST parse requests, invoke services, and return responses; they MUST NOT
contain SLA calculation rules or direct SQL/ORM query logic beyond dependency wiring.
SLA and dashboard rules MUST live in service-layer modules. Database models and persistence
operations MUST be isolated from HTTP and UI concerns. Frontend UI components MUST render
state and delegate data access to typed API client modules. Rationale: clear boundaries make
SLA behavior testable, prevent rule drift, and limit the blast radius of change.

### II. UTC Time and Injectable Clock

All timestamps used for SLA calculation, storage, comparison, and API serialization MUST be
timezone-aware UTC values. SLA due dates MUST be calculated in calendar hours from the ticket
creation timestamp using the fixed priority windows defined by the approved specification.
Code that evaluates "now" MUST obtain the current time through an injectable clock dependency;
production code MUST default to the real UTC clock, and tests MUST be able to supply a fixed
time. Rationale: UTC and injected time make boundary cases deterministic and prevent local
timezone or daylight-saving differences from changing compliance results.

### III. SLA Rule Test Coverage

Every SLA business rule defined by the approved specification MUST be covered by automated
tests before the rule is considered implemented. Coverage MUST include priority windows,
weekend inclusion, exact due-time behavior, overdue transitions, resolved-ticket exemption,
resolved-late classification, priority-change recalculation, reopened-ticket behavior, and
dashboard metric reconciliation. Tests MUST use pytest for backend unit and API coverage and
Playwright for end-to-end user flows. Rationale: SLA outcomes are time-sensitive and
business-critical; untested rules are treated as defects.

### IV. Validated API Contracts

All API inputs and outputs MUST use validated schemas. Request schemas MUST enforce allowed
fields, types, enums, lengths, and required values; responses MUST expose only documented
fields with explicit types. The backend MUST reject invalid payloads with a structured
validation error and MUST NOT persist partially valid ticket data. SLA-derived fields
returned by ticket and dashboard endpoints MUST follow the approved API contract.
Rationale: schema validation prevents invalid state from entering the system and keeps
frontend, tests, and API behavior aligned.

### V. Typed Frontend Components

Frontend code MUST be written in TypeScript. Components, hooks, API client functions, and
shared view models MUST use explicit types or interfaces for props, state, and server data;
`any` MUST NOT be introduced except at a narrowly justified third-party boundary with an
explanatory comment. UI components MUST render server-provided SLA values and MUST NOT
reimplement SLA business rules. Rationale: clear types make contract changes visible at build
time and reduce UI regressions in status and metric displays.

### VI. Consistent SLA Logic

Ticket-level SLA status and dashboard metrics MUST be derived from the same business logic
and the same ticket dataset for a given evaluation time. The backend service layer is the
single source of truth for due date, overdue, resolved-late, within-SLA, and compliance
calculations. Dashboard totals MUST reconcile with ticket classifications according to the
approved specification. Frontend views MUST display the backend's derived values rather than
computing independent SLA decisions. Rationale: duplicate rule implementations create
contradictory counts and erode trust in the dashboard.

### VII. Test-Only Fixture Controls

Playwright fixture, reset, and seed endpoints MUST be available only in test environments.
Such routes MUST be registered only when the application is explicitly running in test mode,
MUST be absent from normal runtime configuration, and MUST be covered by tests that prove
they are unavailable outside test mode. Fixture routes MUST write only to test-controlled
data stores. Rationale: test convenience endpoints are powerful data-mutation paths and must
never be exposed in production-like environments.

### VIII. Test-Verified Completion

No implementation task is complete until relevant automated tests pass. Work that changes SLA
logic MUST pass the affected pytest unit and API tests; work that changes user-visible flows
or dashboard behavior MUST also pass the affected Playwright tests. A task with failing,
skipped-without-justification, or missing relevant tests MUST be reported as incomplete.
Rationale: passing tests are the objective evidence that the feature meets its contract.

### IX. Documented Architectural Decisions

Important architectural decisions MUST be documented in the feature's planning artifacts or an
equivalent repository design record. At minimum, documentation MUST record decisions about
time handling, SLA derivation, data storage, API contracts, test strategy, and any deviation
from the approved specification or plan. A decision that changes system behavior, data shape,
or test strategy MUST be documented in the same change set. Rationale: SLA rules are easy to
misinterpret later without a durable record of why the implementation chose a specific model.

### X. Explicit Data-Quality Handling

The system MUST NOT silently assume that a missing resolution timestamp indicates successful
SLA compliance. A resolved ticket without a trustworthy resolution timestamp MUST be treated
as a data-quality exception: it MUST NOT be counted as within SLA, and the condition MUST be
surfaced through validation, tests, or an explicit operational signal. New resolution
transitions MUST record a UTC resolution timestamp. Rationale: missing evidence is not proof
of on-time resolution and would inflate compliance metrics.

## Technical and Security Constraints

- Backend MUST use Python with FastAPI and expose JSON APIs under `/api`.
- Frontend MUST use React with TypeScript and consume backend SLA values through typed API
  clients.
- Automated tests MUST use pytest for backend coverage and Playwright for end-to-end
  coverage.
- The default local persistence for this feature is SQLite accessed through SQLAlchemy;
  schema or storage changes MUST be documented before adoption.
- SLA due dates and overdue state MUST be derived from stored ticket facts and the current
  UTC clock; stale persisted overdue flags MUST NOT be used as the source of truth.
- The approved specification's business rules are binding: calendar-hour SLA windows,
  weekend inclusion, UTC evaluation, resolved tickets never overdue, resolved-late tickets
  counted as breaches, priority changes recalculated from original creation time, reopened
  tickets retaining the original due time, and dashboard totals/compliance including all
  tickets.
- Test fixture routes and seed data MUST NOT be enabled outside test mode. The feature MUST
  NOT add production authentication bypasses or hidden maintenance endpoints.

## Development Workflow and Quality Gates

- Every change MUST start from the approved specification and plan for the active feature.
- Code review MUST confirm compliance with this constitution before merge.
- New or changed API behavior MUST update the relevant contract or plan artifact in the same
  change set.
- New or changed SLA behavior MUST include pytest coverage for the rule and, when user
  visible, Playwright coverage for the flow.
- Pull requests MUST report the tests run and their results; failing relevant tests block
  completion.
- Dashboard metrics and ticket detail views MUST be verified against the same fixture data
  before release.
- The constitution check in implementation plans MUST pass before design is finalized and MUST
  be rechecked after design artifacts are generated.

## Governance

This constitution supersedes local habits, ad hoc review practices, and undocumented
conventions for the SLA Tracking Dashboard project. Amendments MUST be made by updating this
file in a reviewed change that includes the Sync Impact Report, a semantic version bump, the
rationale for the change, and any required updates to dependent Spec Kit templates or feature
artifacts.

Versioning policy follows semantic versioning:
- MAJOR: removes or redefines a principle in a backward-incompatible way.
- MINOR: adds a principle or materially expands governance or constraints.
- PATCH: clarifies wording without changing meaning or enforcement.

Compliance reviews MUST occur during plan review, code review, and task completion. Reviewers
MUST verify layer separation, UTC/injectable-clock usage, schema validation, TypeScript
typing, consistent SLA logic, test-only fixture guarding, documented decisions, and passing
relevant tests. Violations MUST be corrected or explicitly documented as a constitutional
amendment; silent exceptions are not permitted.

**Version**: 1.0.0 | **Ratified**: 2026-12-09 | **Last Amended**: 2026-12-09
