# Test Fixture Contract: SLA Tracking Dashboard

**Feature**: `specs/001-sla-tracking-dashboard/spec.md` | **Date**: 2026-12-08

## Purpose

The public ticket API intentionally does not accept client-supplied creation or resolution timestamps. End-to-end tests still need deterministic overdue and resolved-late tickets, so the backend exposes two fixture routes **only when `APP_ENV=test`**.

When `APP_ENV` is not `test`, these routes are not registered and requests return `404`.

These routes are for automated tests only. They must not be enabled in a deployed environment.

Persistence for these routes is owned by the test-fixture service at `backend/app/services/testing.py`. The route handlers in `backend/app/api/routes/testing.py` only parse requests, delegate to that service, and return responses; they contain no direct ORM or database operations. This preserves the layered architecture and keeps the fixture work inside the Phase 2 foundation.

## `POST /api/testing/reset`

Deletes all tickets and resets the database state for the current test.

### Response

| Status | Body | Meaning |
|--------|------|---------|
| `204` | Empty | All tickets deleted |
| `404` | `{"detail": "Not Found"}` | Test routes are disabled |

## `POST /api/testing/seed`

Creates tickets with explicit UTC timestamps and statuses.

### Request body

A JSON array of seed tickets.

```json
[
  {
    "subject": "Overdue critical ticket",
    "description": "Created four hours and one minute ago",
    "priority": "critical",
    "status": "open",
    "created_at": "2026-01-05T08:59:00Z",
    "resolved_at": null
  },
  {
    "subject": "Resolved late ticket",
    "description": "Resolved after its due time",
    "priority": "high",
    "status": "resolved",
    "created_at": "2026-01-05T09:00:00Z",
    "resolved_at": "2026-01-05T18:00:00Z"
  }
]
```

### Seed ticket schema

| Field | Type | Required | Rules |
|-------|------|----------|-------|
| `subject` | string | Yes | 1–200 characters after trimming |
| `description` | string or null | No | Maximum 5,000 characters |
| `priority` | enum | Yes | `critical`, `high`, `medium`, `low` |
| `status` | enum | Yes | `open`, `in_progress`, `resolved` |
| `created_at` | UTC datetime | Yes | ISO 8601 with `Z` or UTC offset; used as the SLA anchor |
| `resolved_at` | UTC datetime or null | No | Required when `status` is `resolved`; must be null otherwise |

### Validation rules

- `created_at` may be in the future; tests may need future-due tickets.
- `resolved_at` must not be earlier than `created_at`.
- `status = resolved` requires `resolved_at`; any other status forbids it.
- Timestamps are normalized to UTC before persistence.
- Unknown fields are rejected.
- Seed requests MUST NOT create legacy data-quality rows; `priority` must be valid and resolved status must include `resolved_at`.

### Data-quality legacy rows

The seed route deliberately validates priority and resolution evidence, so it cannot create the legacy data-quality rows described by FR-007 and FR-025. Pytest API tests insert those rows directly through a test-only database helper so they can verify `data_quality_exception` responses, nullable due timestamps, and the dashboard exception count.

### Response

| Status | Body | Meaning |
|--------|------|---------|
| `201` | `{"created": 2}` | Number of tickets created |
| `422` | `{"detail": ...}` | Invalid seed payload |
| `404` | `{"detail": "Not Found"}` | Test routes are disabled |

## Playwright usage

1. Start the backend with `APP_ENV=test` and a disposable SQLite database.
2. Start the frontend with the Vite proxy pointing at the backend.
3. In each test or `beforeEach`, call `POST /api/testing/reset`.
4. Seed the exact tickets needed for that test.
5. Navigate the UI and assert due dates, badges, and dashboard totals.

Use `workers: 1` and disable fully parallel execution because all E2E tests share one SQLite database.

## Security and lifecycle

- Registration is conditional on `APP_ENV=test`; the routes are absent otherwise.
- The backend test suite must assert that both routes return `404` when the environment is not `test`.
- The fixture database must be separate from normal development data.
- No authentication is added for test routes; the environment guard is the safety boundary.
