# Data Model: SLA Tracking Dashboard

**Feature**: `specs/001-sla-tracking-dashboard/spec.md` | **Date**: 2026-12-08 | **Updated**: 2026-12-09

## Overview

The only persisted entity is **Ticket**. SLA policy is a fixed code-level mapping, and the dashboard summary is derived on each request. SLA due timestamps, SLA classifications, overdue flags, resolved-late flags, and data-quality reasons are never stored, so they cannot drift from ticket data or the current time.

All ticket-level and dashboard classifications MUST come from one canonical SLA evaluator. Dashboard counts are derived from that evaluator, not from a second set of rules.

## Entity Relationship

```text
SLA Policy (fixed constants)
        │
        │ determines window
        ▼
Ticket ──────────────► Derived SLA classification ──────────────► Dashboard Summary
   (persisted)            (computed per request)                  (computed per request)
```

There are no foreign keys in v1: tickets are not associated with users, teams, or categories because those concepts are out of scope.

## Ticket

Represents a support request in a single support queue.

| Field | Type | Nullable | Source | Description |
|-------|------|----------|--------|-------------|
| `id` | integer | No | Database | Primary key, auto-increment |
| `subject` | string(200) | No | Client | Short ticket title; trimmed; 1–200 characters |
| `description` | text | Yes | Client | Optional details; maximum 5,000 characters |
| `priority` | enum or null | Yes (legacy only) | Client | `critical`, `high`, `medium`, or `low`. New writes MUST supply a valid value. Missing or unrecognized legacy values are exposed as `null`. |
| `status` | enum | No | Client/API workflow | `open`, `in_progress`, or `resolved` |
| `created_at` | datetime (UTC) | No | Server | Immutable SLA anchor; set when the ticket is created |
| `resolved_at` | datetime (UTC) | Yes | Server | Most recent transition into `resolved`; cleared when leaving `resolved`. Legacy resolved rows may lack it and become data-quality exceptions. |
| `updated_at` | datetime (UTC) | No | Server | Set on creation and every successful update |

## Derived SLA fields (not persisted)

| Field | Type | Rule |
|-------|------|------|
| `sla_due_at` | datetime (UTC) or null | `created_at + SLA_HOURS[priority]` when priority is valid; `null` when priority is missing or unrecognized. |
| `sla_classification` | enum | One of `within_sla`, `overdue`, `resolved_on_time`, `resolved_late`, or `data_quality_exception`. See the classification matrix. |
| `data_quality_reason` | enum or null | `missing_or_invalid_priority` or `missing_resolution_timestamp` when `sla_classification = data_quality_exception`; `null` otherwise. |
| `is_overdue` | boolean | `true` only when `sla_classification = overdue`. Always `false` for resolved and data-quality tickets. |
| `is_resolved_late` | boolean | `true` only when `sla_classification = resolved_late`. Always `false` when resolution evidence is missing or priority is invalid. |

### SLA classification values

| Classification | Meaning |
|----------------|---------|
| `within_sla` | Unresolved ticket whose due timestamp has not been exceeded. |
| `overdue` | Unresolved ticket whose due timestamp has been exceeded. |
| `resolved_on_time` | Resolved ticket with a trustworthy resolution timestamp at or before its due timestamp. |
| `resolved_late` | Resolved ticket with a trustworthy resolution timestamp after its due timestamp. |
| `data_quality_exception` | Ticket cannot be classified because priority is missing/unrecognized or a resolved ticket lacks a trustworthy resolution timestamp. |

The dashboard `within_sla` count rolls up both `within_sla` and `resolved_on_time` classifications.

### Data-quality reason precedence

If a resolved ticket has both an invalid priority and a missing resolution timestamp, it is classified as `data_quality_exception` with reason `missing_or_invalid_priority`, because no SLA due timestamp can be derived. The record still appears in the dashboard data-quality exception count.

## SLA Policy

| Priority | Calendar hours | Example |
|----------|----------------|---------|
| `critical` | 4 | Created 09:00 → due 13:00 same day |
| `high` | 8 | Created Friday 17:00 → due Saturday 01:00 |
| `medium` | 24 | Created Monday 09:00 → due Tuesday 09:00 |
| `low` | 48 | Created Monday 09:00 → due Wednesday 09:00 |

All durations are calendar hours. Weekends, holidays, and non-working hours count as elapsed time.

## SLA Classification Matrix

`now` is the current UTC time at the moment of evaluation.

| Priority valid? | Current status | Resolution timing | `sla_due_at` | `is_overdue` | `is_resolved_late` | `sla_classification` | `data_quality_reason` | Dashboard bucket |
|-----------------|----------------|-------------------|--------------|--------------|--------------------|----------------------|-----------------------|------------------|
| No | any | N/A | null | false | false | `data_quality_exception` | `missing_or_invalid_priority` | Data-quality exceptions |
| Yes | `resolved` | `resolved_at` missing | set | false | false | `data_quality_exception` | `missing_resolution_timestamp` | Data-quality exceptions |
| Yes | `resolved` | `resolved_at <= sla_due_at` (including exact due) | set | false | false | `resolved_on_time` | null | Within SLA |
| Yes | `resolved` | `resolved_at > sla_due_at` | set | false | true | `resolved_late` | null | Resolved late |
| Yes | `open` or `in_progress` | `now <= sla_due_at` | set | false | false | `within_sla` | null | Within SLA |
| Yes | `open` or `in_progress` | `now > sla_due_at` | set | true | false | `overdue` | null | Overdue |

Only the `resolved` status is exempt from overdue evaluation. At the exact due timestamp, an unresolved ticket is still within SLA; overdue begins strictly after that instant. A resolution exactly at the due timestamp is `resolved_on_time`.

## Dashboard Summary

Derived from the same ticket population and the same canonical classification used for ticket responses.

| Field | Type | Rule |
|-------|------|------|
| `total_tickets` | integer | Count of all tickets, including resolved tickets and data-quality exceptions |
| `within_sla` | integer | Count of tickets classified as `within_sla` or `resolved_on_time` |
| `overdue` | integer | Count of tickets classified as `overdue` |
| `resolved_late` | integer | Count of tickets classified as `resolved_late` |
| `data_quality_exceptions` | integer | Count of tickets classified as `data_quality_exception` |
| `compliance_percentage` | number or null | `round(within_sla / total_tickets * 100, 1)`; `null` when total is zero |
| `generated_at` | datetime (UTC) | Server time used for the evaluation |

For every dataset, `within_sla + overdue + resolved_late + data_quality_exceptions = total_tickets`. Data-quality exceptions remain in the compliance denominator and are surfaced explicitly; they are never silently counted as within SLA and never inflate compliance.

## State Transitions

| From | To | Side effects |
|------|----|--------------|
| — (create) | `open` | Set `created_at` and `updated_at`; `resolved_at = null` |
| `open` | `in_progress` | Update `updated_at` |
| `in_progress` | `open` | Update `updated_at` |
| `open` or `in_progress` | `resolved` | Set `resolved_at = now` from the injected UTC clock; update `updated_at` |
| `resolved` | `open` or `in_progress` | Clear `resolved_at`; update `updated_at`; ticket is re-evaluated and may become overdue immediately |
| `resolved` | `resolved` | No-op for `resolved_at`; update other supplied fields |
| Any | Same status | Update allowed fields and `updated_at`; no resolution change; due timestamp is unchanged unless priority changes |

### Priority changes

Priority may be changed at any time through validated update requests. Because the due timestamp is derived from the immutable `created_at` and the current priority, changing priority recalculates the due timestamp automatically. The SLA clock never restarts.

### Reopened tickets

Reopening a resolved ticket clears `resolved_at` and re-evaluates the ticket under its current status using the original due timestamp. A reopened ticket may become overdue immediately if its original due time has passed.

## Validation Rules

- `subject`: required, trimmed, length 1–200.
- `description`: optional, maximum 5,000 characters.
- `priority`: required on create and must be one of `critical`, `high`, `medium`, `low`; when supplied on update it must also be one of those values. Omitting `priority` on update leaves it unchanged. Legacy stored rows may contain a missing or unrecognized value and are classified as data-quality exceptions.
- `status`: defaults to `open`; one of `open`, `in_progress`, `resolved`.
- `created_at`: server-generated; never accepted from the client.
- `resolved_at`: server-managed; required when a ticket newly enters `resolved`, and null for non-resolved tickets. Legacy resolved rows may lack it and are classified as data-quality exceptions.
- `PATCH`: at least one editable field must be supplied.
- Unknown request fields are rejected.
- All datetimes are UTC; API serialization uses ISO 8601 with a UTC offset or `Z`.
- API responses expose `sla_classification` and `data_quality_reason`. A missing or unrecognized stored priority is exposed as `priority: null` with `sla_due_at: null`.
- A ticket with missing/unrecognized priority or a resolved ticket without a trustworthy `resolved_at` is a data-quality exception, never within SLA.

## Database Schema (SQLite)

```sql
CREATE TABLE tickets (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    subject     VARCHAR(200) NOT NULL,
    description TEXT,
    priority    VARCHAR(16),
    status      VARCHAR(16) NOT NULL DEFAULT 'open',
    created_at  DATETIME NOT NULL,
    resolved_at DATETIME,
    updated_at  DATETIME NOT NULL,
    CHECK (status IN ('open', 'in_progress', 'resolved')),
    CHECK (length(trim(subject)) > 0),
    CHECK (status = 'resolved' OR resolved_at IS NULL)
);

CREATE INDEX ix_tickets_status ON tickets (status);
CREATE INDEX ix_tickets_priority ON tickets (priority);
CREATE INDEX ix_tickets_created_at ON tickets (created_at);
```

`VARCHAR` length is enforced by the API schema; SQLite does not enforce declared string lengths. Timestamps are stored as UTC values and normalized on read.

Priority validity is enforced by the API on new writes, not by a SQLite check, so legacy or manually inserted invalid priorities remain representable and are classified as data-quality exceptions. The resolution constraint permits a resolved legacy row to lack `resolved_at` while still preventing non-resolved rows from carrying a resolution timestamp.

## Scale and Indexing

- Expected volume: up to roughly 5,000 tickets for a single support queue.
- Indexes support ordering by creation time and future filtering by status or priority.
- Dashboard aggregation reads all tickets and evaluates them in Python; acceptable at this scale.
- No pagination, archiving, or historical metric table in v1.

## Data-Quality Exceptions

The API prevents new invalid priorities, invalid statuses, and new resolved tickets without a resolution timestamp. Legacy or manually inserted rows may still violate these rules; they MUST be handled explicitly.

| Condition | SLA due | Classification | Reason | Overdue | Resolved late | Dashboard treatment |
|-----------|---------|----------------|--------|---------|---------------|---------------------|
| Missing or unrecognized priority | null | `data_quality_exception` | `missing_or_invalid_priority` | false | false | Counted in `data_quality_exceptions`; never within SLA |
| Resolved ticket without `resolved_at` | computed from valid priority | `data_quality_exception` | `missing_resolution_timestamp` | false | false | Counted in `data_quality_exceptions`; never within SLA |
| Both conditions present | null | `data_quality_exception` | `missing_or_invalid_priority` (precedence) | false | false | Counted in `data_quality_exceptions`; never within SLA |

Data-quality exceptions remain in `total_tickets` and the compliance denominator. The dashboard exposes their count so the reconciliation is explicit: `within_sla + overdue + resolved_late + data_quality_exceptions = total_tickets`.

Because this repository starts with an empty database, such rows are not expected in normal operation, but the API and dashboard must not silently classify them as compliant.
