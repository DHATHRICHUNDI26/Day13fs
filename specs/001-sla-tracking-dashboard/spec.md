# Feature Specification: SLA Tracking Dashboard

**Feature Branch**: `001-sla-tracking-dashboard`

**Created**: 2026-12-08

**Status**: Draft

**Input**: User description: "Add end-to-end SLA tracking to a support ticket management system: priority-based SLA due dates, overdue tracking, dashboard metrics, and per-ticket SLA visibility."

## Clarifications

### Session 2026-12-08

- Q: When a ticket is resolved after its SLA due time, should the dashboard count it as an SLA breach rather than as within SLA? → A: Count it as a breach and add a resolved-late count, so compliance reflects deadline performance and the dashboard categories still reconcile to the total.
- Q: Which ticket statuses should be exempt from overdue evaluation besides Resolved? → A: Only Resolved is exempt; every other status remains subject to overdue evaluation.
- Q: When a ticket's priority changes after creation, how should its SLA due time be determined? → A: Recalculate from the original creation time using the new priority's window; do not restart the clock.
- Q: When a resolved ticket is reopened, should it keep its original SLA due time or receive a new SLA clock? → A: Keep the original due time; a reopened ticket may become overdue immediately if that time has passed.
- Q: Should the dashboard's total-ticket count and compliance denominator include resolved tickets or only tickets that are still open? → A: Include all tickets, including resolved tickets, in both the total and the compliance denominator.

### Session 2026-12-09

- Q: How should legacy tickets with a missing/unrecognized priority or a resolved ticket with a missing resolution timestamp be represented? → A: Expose an explicit SLA classification of `data_quality_exception`, a data-quality reason, a null SLA due timestamp when priority is missing or unrecognized, false overdue and resolved-late flags, and a dashboard `data_quality_exceptions` count. Dashboard within-SLA counts roll up unresolved-within-SLA and resolved-on-time classifications.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - See the SLA due date and overdue state for each ticket (Priority: P1)

A support agent opens a ticket and immediately sees when its SLA commitment is due and whether it is currently overdue, so they can prioritize work before a commitment is missed.

**Why this priority**: Per-ticket SLA visibility is the foundation of the feature and delivers value on its own, even before any dashboard exists.

**Independent Test**: Create tickets at each priority with known creation times, open the ticket list and detail views, and verify the displayed due date and overdue state against the expected values. No dashboard is required.

**Acceptance Scenarios**:

1. **Given** a Critical ticket created at 2026-01-05 09:00 UTC, **When** it is viewed at 2026-01-05 12:59 UTC, **Then** its SLA due date is 2026-01-05 13:00 UTC and it is not overdue.
2. **Given** a High ticket created at 2026-01-05 09:00 UTC, **When** it is viewed at 2026-01-05 17:01 UTC, **Then** its SLA due date is 2026-01-05 17:00 UTC and it is overdue.
3. **Given** a Medium ticket created at 2026-01-05 09:00 UTC, **When** it is viewed at 2026-01-06 08:59 UTC, **Then** its SLA due date is 2026-01-06 09:00 UTC and it is not overdue.
4. **Given** a Low ticket created at 2026-01-05 09:00 UTC, **When** it is viewed at 2026-01-07 09:00 UTC, **Then** its SLA due date is 2026-01-07 09:00 UTC and it is not overdue because the due time has not been exceeded.
5. **Given** a ticket created on Friday at 17:00 UTC with a High priority, **When** it is viewed on Saturday at 01:01 UTC, **Then** its SLA due date is Saturday at 01:00 UTC and it is overdue, because weekends count as elapsed calendar time.
6. **Given** a ticket whose SLA due time has passed but whose status is Resolved, **When** it is viewed, **Then** it is not marked overdue and its due date remains visible.
7. **Given** a Medium ticket created at 2026-01-05 09:00 UTC, **When** its priority is changed to Critical at 2026-01-05 10:00 UTC, **Then** its SLA due date becomes 2026-01-05 13:00 UTC, based on the original creation time plus 4 hours.

---

### User Story 2 - Monitor SLA performance on a dashboard (Priority: P2)

A support lead opens a dashboard and sees how many tickets exist, how many are within SLA, how many are overdue, how many were resolved late, and the overall SLA compliance percentage, so they can judge team performance at a glance.

**Why this priority**: The dashboard turns per-ticket data into operational insight, but it depends on the same SLA rules established in User Story 1.

**Independent Test**: Prepare a dataset with known ticket statuses and due times, open the dashboard, and verify that all six metrics (total, within SLA, overdue, resolved late, data-quality exceptions, and compliance) match the underlying ticket data.

**Acceptance Scenarios**:

1. **Given** 10 tickets of which 3 are unresolved and past due, none were resolved late, and all have valid priorities, **When** the dashboard is viewed, **Then** it shows 10 total tickets, 3 overdue, 0 resolved late, 0 data-quality exceptions, 7 within SLA, and 70% compliance.
2. **Given** a ticket that was resolved after its due time, **When** the dashboard is viewed, **Then** that ticket is excluded from the overdue count, counted in the resolved-late count, and excluded from the within-SLA count.
3. **Given** no tickets exist, **When** the dashboard is viewed, **Then** total, within-SLA, overdue, resolved-late, and data-quality exception counts are all zero and compliance is shown as not applicable rather than 0%.
4. **Given** every ticket either met its due time or is not yet due, **When** the dashboard is viewed, **Then** compliance is 100%.

---

### User Story 3 - Trust that SLA states are current as time passes (Priority: P3)

A support lead revisits the dashboard during the day and sees overdue states and metrics that reflect the current time, without anyone editing tickets or running a manual recalculation.

**Why this priority**: This hardens accuracy over time; the core ticket and dashboard views already deliver value without it.

**Independent Test**: Open a ticket one minute before its due time, wait until one minute after, reload the ticket and dashboard, and verify the overdue state and counts change without any ticket edits.

**Acceptance Scenarios**:

1. **Given** a ticket due at 13:00 UTC and no ticket edits, **When** it is viewed at 12:59 UTC and again at 13:01 UTC, **Then** it is not overdue in the first view and is overdue in the second.
2. **Given** a dashboard opened before a ticket's due time, **When** the dashboard is reloaded after the due time, **Then** the overdue count and compliance percentage reflect the newly overdue ticket.
3. **Given** a ticket was overdue and is then resolved, **When** the ticket and dashboard are viewed again, **Then** the ticket is no longer overdue and the dashboard counts update.

---

### Edge Cases

- **Exactly at the due time**: A ticket is not overdue at the exact due timestamp; overdue begins only after it.
- **Weekends, holidays, and nights**: All elapsed time counts against the SLA; there are no business-hours pauses or holiday exclusions.
- **Daylight saving changes**: Calculations use absolute UTC instants, so local daylight-saving transitions do not add or remove elapsed time.
- **Resolved after the due time**: The ticket is never marked overdue, but it is counted as resolved late and excluded from the within-SLA count.
- **Resolved exactly at the due time**: The resolution counts as on time and within SLA, consistent with the rule that a ticket is not overdue at the exact due timestamp.
- **Reopened ticket**: A reopened ticket keeps its original due time and becomes overdue immediately if that time has passed.
- **Priority changed before resolution**: The due date is recalculated from the original creation time using the new priority's window; the clock is not restarted.
- **Missing or unrecognized priority**: The ticket cannot receive an SLA due date. It is classified as `data_quality_exception` with reason `missing_or_invalid_priority`, exposed that way in API responses, counted in the dashboard data-quality exception total, and never silently counted as within SLA.
- **Statuses other than Resolved**: Every other status remains active for overdue evaluation. If the product introduces a Closed, Cancelled, or similar terminal status later, this rule must be revisited.
- **Missing resolution timestamp**: A resolved ticket without a trustworthy resolution timestamp cannot be classified as on time or resolved late. It is classified as `data_quality_exception` with reason `missing_resolution_timestamp`, exposed that way in API responses, counted in the dashboard data-quality exception total, and never counted as within SLA.
- **No tickets**: The dashboard shows zero counts and reports compliance as not applicable.
- **Very old unresolved tickets**: They remain overdue and continue to be counted until resolved.

## Requirements *(mandatory)*

### Functional Requirements

**SLA due date calculation**

- **FR-001**: The system MUST assign each ticket an SLA duration based on priority: Critical = 4 hours, High = 8 hours, Medium = 24 hours, Low = 48 hours.
- **FR-002**: The system MUST calculate a ticket's SLA due timestamp as the ticket creation timestamp plus its priority's SLA duration.
- **FR-003**: SLA durations MUST be measured in calendar hours, including weekends, holidays, and non-working hours.
- **FR-004**: The calculation MUST use the ticket creation timestamp as the sole anchor; later edits and status changes other than an explicit priority change MUST NOT shift the due timestamp.
- **FR-005**: All SLA calculations and stored timestamps MUST use UTC, and due timestamps MUST be exposed in an unambiguous UTC form.
- **FR-006**: If a ticket's priority changes, the system MUST recalculate the due timestamp from the original creation timestamp using the new priority's SLA duration.
- **FR-007**: A ticket with a missing or unrecognized priority MUST NOT receive an SLA due timestamp. It MUST be classified as `data_quality_exception` with reason `missing_or_invalid_priority`, exposed that way in machine-readable ticket responses, counted in the dashboard data-quality exception total, and never counted as within SLA. New ticket creation MUST continue to reject missing or unrecognized priorities.

**Overdue determination**

- **FR-008**: A ticket MUST be considered overdue only when its current status is not Resolved and the current time is strictly later than its SLA due timestamp.
- **FR-009**: A ticket whose status is Resolved MUST NEVER be marked overdue, regardless of whether it was resolved before or after its due timestamp.
- **FR-010**: A ticket MUST NOT be considered overdue at the exact SLA due timestamp.
- **FR-011**: Overdue status MUST be evaluated against the current time whenever ticket or dashboard data is viewed, so it cannot become stale between views.
- **FR-012**: If a resolved ticket is reopened, the system MUST re-evaluate its overdue status under its current status and existing due timestamp.
- **FR-013**: Only the Resolved status is exempt from overdue evaluation; every other status is treated as active regardless of its label.

**Per-ticket presentation**

- **FR-014**: Ticket list and ticket detail views MUST display the SLA due timestamp and the current SLA classification for each ticket, including an explicit no-SLA or data-quality state when a due timestamp is unavailable.
- **FR-015**: The SLA classification and overdue status MUST be conveyed with a text label or accessible description in addition to any color or icon treatment.
- **FR-016**: Machine-readable ticket data MUST expose the SLA due timestamp (nullable when priority is missing or unrecognized), the current overdue status, the SLA classification, and any data-quality reason so all clients present consistent values.

**Dashboard metrics**

- **FR-017**: The dashboard MUST display the total number of tickets in scope, including tickets in the Resolved status.
- **FR-018**: The dashboard MUST display the number of tickets within SLA. This count MUST include tickets classified as `within_sla` (unresolved and not past due) and `resolved_on_time` (resolved at or before the due timestamp).
- **FR-019**: The dashboard MUST display the number of currently overdue tickets, defined as tickets classified as `overdue`; resolved tickets MUST be excluded from this count.
- **FR-020**: The dashboard MUST display the number of tickets resolved late, defined as tickets classified as `resolved_late` whose resolution timestamp is later than their SLA due timestamp.
- **FR-021**: The dashboard MUST display the SLA compliance percentage, defined as the within-SLA count divided by total tickets, where total tickets includes resolved tickets and data-quality exceptions, expressed to one decimal place.
- **FR-022**: When no tickets exist, the dashboard MUST show zero for the count metrics and MUST show compliance as not applicable instead of 0%.
- **FR-023**: The dashboard metrics MUST be derived from the same ticket dataset and the same canonical SLA classification used for individual tickets. The within-SLA, overdue, resolved-late, and data-quality exception counts MUST sum to the total ticket count.
- **FR-024**: The dashboard MUST recompute its metrics from the current time and current ticket data each time it is loaded; persisted, manually refreshed, or historical metric snapshots are not required.

**Resolution data**

- **FR-025**: When a ticket enters the Resolved status, the system MUST record the timestamp of its most recent transition into Resolved in UTC for SLA classification. A resolved ticket without a trustworthy resolution timestamp MUST be classified as `data_quality_exception` with reason `missing_resolution_timestamp`, exposed that way in machine-readable ticket responses, counted in the dashboard data-quality exception total, and never treated as on time.

**Dashboard data quality**

- **FR-026**: The dashboard MUST display the number of tickets classified as `data_quality_exception`, derived from the same canonical SLA classification used for individual ticket responses.

### Key Entities *(include if data involved)*

- **Ticket**: A support request with an identifier, priority (Critical, High, Medium, or Low), status, creation timestamp in UTC, and, when resolved, a resolution timestamp in UTC. Its SLA due timestamp, SLA classification (`within_sla`, `overdue`, `resolved_on_time`, `resolved_late`, or `data_quality_exception`), data-quality reason, overdue state, and resolved-late state are derived values, not independent facts.
- **SLA Policy**: The fixed mapping from ticket priority to a calendar-hour commitment (4, 8, 24, or 48 hours). In this release the mapping is system-defined and not user-editable.
- **SLA Dashboard Summary**: A current-time view of total tickets, tickets within SLA, overdue tickets, resolved-late tickets, data-quality exceptions, and compliance percentage, computed from the same ticket population and canonical classification as the ticket-level views.

### Technical Constraints

These are project-mandated constraints carried from the feature request; they do not prescribe design decisions within the specification.

- **TC-001**: The backend MUST be implemented in Python with FastAPI.
- **TC-002**: The frontend MUST be implemented in React with TypeScript.
- **TC-003**: Backend automated tests MUST use pytest.
- **TC-004**: End-to-end automated tests MUST use Playwright.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: For every combination of the four priorities and representative creation times, including a Friday-to-weekend span, 100% of computed due timestamps equal creation time plus 4, 8, 24, or 48 calendar hours.
- **SC-002**: Across a dataset that includes tickets resolved before, exactly at, and after their due times, zero resolved tickets are reported as overdue, every ticket resolved after its due time is counted as resolved late, and none of those late resolutions is counted as within SLA.
- **SC-003**: A ticket transitions from not overdue to overdue at the first evaluation after its due timestamp with no ticket edits and no manual recalculation step.
- **SC-004**: For every test dataset, within-SLA, overdue, resolved-late, and data-quality exception counts sum to total tickets, and each dashboard count equals the number of individually classified tickets.
- **SC-005**: The displayed compliance percentage is within 0.1 percentage points of the value computed manually from the same ticket data, including the 0%, 100%, no-ticket, and late-resolution cases.
- **SC-006**: A support user can determine the current SLA compliance percentage from the dashboard within 10 seconds of opening it.
- **SC-007**: Legacy tickets with missing/unrecognized priority or a missing resolution timestamp are never reported as within SLA and are visible in the dashboard data-quality exception count.

## Out of Scope

- Business-hours calendars, holiday exclusions, and SLA pause clocks (for example, pausing while waiting on a customer).
- Notification or escalation workflows when a ticket approaches or breaches its SLA.
- Historical SLA trends, reporting periods, and saved dashboard snapshots.
- Per-customer, per-team, or per-category SLA overrides and self-service SLA policy editing.
- Filtering dashboard metrics by team, assignee, date range, or other dimension.
- Changing ticket creation, assignment, or resolution user workflows beyond capturing the resolution timestamp and the SLA fields described here.

## Assumptions

- **A1**: The existing system already stores tickets with a priority, a status, and a creation timestamp, and exposes them to the frontend. This feature extends that data rather than introducing a new ticket store.
- **A2**: Every new ticket is required to have one of the four defined priorities. Legacy or manually inserted tickets with missing or invalid priorities are data-quality exceptions handled as described in FR-007.
- **A3**: While a ticket remains resolved, a ticket resolved after its due time is never overdue, is counted as resolved late (a breach), and is excluded from within SLA. A resolution exactly at the due timestamp counts as on time.
- **A4**: Only the exact status Resolved is exempt from overdue evaluation; every other status, including any Closed or Cancelled label, is treated as active.
- **A5**: Priority changes recalculate the due timestamp from the original creation time using the new priority's window; no new SLA clock is started.
- **A6**: Reopening a resolved ticket re-exposes it to overdue evaluation using its original due timestamp; the clock is not restarted.
- **A7**: The dashboard reflects all tickets in the system with no team, assignee, or date filtering, and represents current state only.
- **A8**: The total-ticket count and the compliance percentage denominator include resolved tickets as well as open tickets. With zero tickets, compliance is displayed as not applicable.
- **A9**: Timestamps are stored and compared in UTC. The interface may localize display times, but localization must not affect SLA calculations.
- **A10**: Existing authentication and authorization apply; this feature introduces no new roles or permissions.
- **A11**: SLA targets are fixed for this release and require a code or configuration change to alter, not an in-product administration screen.
- **A12**: The technical stack constraints (TC-001 through TC-004) are mandatory and will be elaborated in the technical plan; this specification intentionally makes no decisions about API shape, data storage, component structure, or test organization.
- **A13**: The test environment can run the FastAPI backend, the React frontend, pytest, and Playwright in the project's continuous integration or local workflow.
- **A14**: The system records a resolution timestamp when a ticket enters the Resolved status, and that timestamp is available for SLA classification. Historical resolved tickets without one are data-quality exceptions, not automatically within SLA. **Requires review if historical data lacks resolution times.**
