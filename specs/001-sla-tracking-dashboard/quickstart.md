# Quickstart: SLA Tracking Dashboard

**Feature**: `specs/001-sla-tracking-dashboard/spec.md` | **Date**: 2026-12-08

This guide describes how to run and validate the feature. Contracts and rules live in [contracts/openapi.yaml](./contracts/openapi.yaml), [contracts/test-fixtures.md](./contracts/test-fixtures.md), and [data-model.md](./data-model.md).

## Implementation status

The feature is implemented in `backend/` (FastAPI, SQLAlchemy, pytest) and `frontend/` (React, TypeScript, Playwright) following this quickstart. The canonical SLA evaluator lives in `backend/app/services/sla.py` and is shared by ticket responses (`backend/app/services/tickets.py`) and dashboard aggregation (`backend/app/services/dashboard.py`). Test-only reset/seed routes are thin handlers that delegate persistence to `backend/app/services/testing.py` and are registered only when `APP_ENV=test`. Frontend loading, empty, error, and not-found states are implemented and covered by Playwright, alongside the UTC due-date, SLA badge, dashboard, and refresh scenarios below.

## Prerequisites

- Python 3.11 or newer
- Node.js 20 LTS or newer with npm
- A modern Chromium-based browser
- Windows, macOS, or Linux

## Install

### Backend

```bash
cd backend
python -m venv .venv
```

Activate the virtual environment:

```powershell
# Windows PowerShell
.venv\Scripts\Activate.ps1
```

```bash
# macOS / Linux
source .venv/bin/activate
```

Install dependencies:

```bash
pip install -e ".[dev]"
```

### Frontend

```bash
cd frontend
npm install
```

## Run

Start the backend from `backend/`:

```bash
uvicorn app.main:app --reload --port 8000
```

Start the frontend from `frontend/` in a second terminal:

```bash
npm run dev
```

Open `http://localhost:5173`. The Vite development server proxies `/api` requests to `http://localhost:8000`.

## Automated tests

### Backend

```bash
cd backend
pytest
```

Expected coverage:

- all four priority windows;
- weekend and overnight spans;
- exact due timestamp;
- overdue transition before and after due;
- resolved tickets never overdue;
- resolved at due is on time;
- priority changes recalculate from creation;
- reopened tickets keep their original due time;
- dashboard reconciliation, one-decimal compliance, and no-ticket `null`;
- explicit SLA classifications and data-quality exceptions;
- API validation, 404s, ordering, `Location` headers, UTC serialization, fixture validation, and test-route environment guard.

### End-to-end

```bash
cd frontend
npx playwright install
npm run typecheck
npm run test:e2e
```

`npm run typecheck` runs `tsc --noEmit` across `frontend/src` and `frontend/tests`. Playwright starts the backend in test mode and the frontend, resets the fixture database between tests, seeds known tickets, and verifies the dashboard and ticket views. E2E coverage includes per-ticket UTC due dates and accessible SLA badges, ticket-list loading/empty/error states, ticket-detail loading/error/not-found states, dashboard loading/error states, empty and reconciled dashboard metrics, a visible UTC `generated_at` label, and a refresh-after-resolve flow. E2E runs with one worker to avoid shared-SQLite races.

## Manual validation scenarios

### 1. Create a ticket and verify its due date

Create a Critical ticket through the UI or API:

```bash
curl.exe -s -X POST http://localhost:8000/api/tickets -H "Content-Type: application/json" -d "{\"subject\":\"Printer offline\",\"description\":\"Floor 2\",\"priority\":\"critical\"}"
```

Expected:

- `201` response with `status: "open"` and a `Location` header;
- `created_at` and `sla_due_at` in UTC;
- `sla_due_at` exactly 4 hours after `created_at`;
- `sla_classification: "within_sla"`;
- `data_quality_reason: null`;
- `is_overdue: false`;
- `is_resolved_late: false`.

Repeat with `high`, `medium`, and `low` and verify 8, 24, and 48 hours.

### 2. Verify weekend inclusion

Create a High ticket on a Friday at 17:00 UTC, or use the test fixture route with that `created_at`. Expected due time: Saturday 01:00 UTC. Weekends do not pause the SLA clock.

The deterministic version is covered by the pytest weekend test; manual UI confirmation is optional.

### 3. Verify overdue and dashboard counts

Start the backend in test mode with a disposable database:

```powershell
# Windows PowerShell
$env:APP_ENV = "test"
$env:DATABASE_URL = "sqlite:///./quickstart-test.db"
uvicorn app.main:app --reload --port 8000
```

```bash
# macOS / Linux
APP_ENV=test DATABASE_URL=sqlite:///./quickstart-test.db uvicorn app.main:app --reload --port 8000
```

Reset and seed through the guarded fixture routes:

```bash
curl.exe -s -X POST http://localhost:8000/api/testing/reset
curl.exe -s -X POST http://localhost:8000/api/testing/seed -H "Content-Type: application/json" -d @seed.json
```

Example `seed.json`:

```json
[
  {
    "subject": "Overdue critical",
    "priority": "critical",
    "status": "open",
    "created_at": "2026-01-01T09:00:00Z",
    "resolved_at": null
  },
  {
    "subject": "Resolved late",
    "priority": "high",
    "status": "resolved",
    "created_at": "2026-01-01T09:00:00Z",
    "resolved_at": "2026-01-01T18:00:00Z"
  }
]
```

Expected for the current date:

- the overdue ticket has `sla_classification: "overdue"`, `is_overdue: true`, and `is_resolved_late: false`;
- the resolved-late ticket has `sla_classification: "resolved_late"`, `is_overdue: false`, and `is_resolved_late: true`;
- `GET /api/dashboard/sla` reports `total_tickets: 2`, `overdue: 1`, `resolved_late: 1`, `within_sla: 0`, `data_quality_exceptions: 0`, `compliance_percentage: 0.0`.

### 4. Verify resolved tickets are excluded from overdue

Seed a ticket with `status: "resolved"` and `resolved_at` later than its due time. Expected:

- ticket response: `is_overdue: false`, `is_resolved_late: true`;
- dashboard: excluded from `overdue`, included in `resolved_late`, excluded from `within_sla`.

### 5. Verify current-time evaluation

Use a seeded unresolved ticket whose due time is one minute in the future, reload the ticket and dashboard before and after the due time, and verify the badge and counts change without editing the ticket. The deterministic clock test lives in pytest; manual waiting is optional.

### 6. Verify empty-state dashboard

Reset the fixture database and open the dashboard. Expected: all counts zero, including `data_quality_exceptions: 0`, and compliance shown as `N/A` because `compliance_percentage` is `null`.

### 7. Verify data-quality exceptions

Legacy data-quality rows are covered by pytest API tests because the public API and fixture seed route intentionally reject invalid priorities and missing resolution timestamps. The tests insert a legacy row directly and verify:

- missing/unrecognized priority returns `priority: null`, `sla_due_at: null`, `sla_classification: "data_quality_exception"`, and `data_quality_reason: "missing_or_invalid_priority"`;
- resolved status with `resolved_at: null` returns `sla_classification: "data_quality_exception"` and `data_quality_reason: "missing_resolution_timestamp"`;
- neither case is counted in `within_sla`;
- `data_quality_exceptions` increases and `within_sla + overdue + resolved_late + data_quality_exceptions = total_tickets`.

## Acceptance criteria mapping

| Acceptance criterion | Validation |
|----------------------|------------|
| Due dates correct for all four priorities | pytest unit tests; manual API check |
| Weekend hours included | pytest unit test with Friday-to-Saturday span |
| Overdue updates with current time | pytest with injected clock; optional manual wait |
| Resolved tickets excluded from overdue | pytest API/service tests; Playwright resolved scenario |
| Resolved before/exactly at/after due classified correctly | pytest unit tests for `resolved_on_time` and `resolved_late` |
| Data-quality rows never counted as within SLA | pytest unit/API tests; dashboard `data_quality_exceptions` check |
| Dashboard metrics match ticket data | pytest reconciliation tests; Playwright dashboard check |
| API exposes classification, due date, and overdue status | API tests; OpenAPI contract review |
| Fixture routes unavailable outside test mode | pytest guard tests; fixture validation tests |
| Frontend type safety | `npm run typecheck` using `tsc --noEmit` |

## Troubleshooting

- **Frontend shows API errors**: confirm the backend is on port 8000 and the Vite proxy is running.
- **Test fixture routes return 404**: ensure `APP_ENV=test` is set before starting the backend.
- **E2E tests interfere with each other**: keep `workers: 1`; the shared SQLite fixture database is reset per test.
- **Times look shifted**: the UI intentionally displays UTC. SLA math is always UTC; browser local time is not used for compliance.
