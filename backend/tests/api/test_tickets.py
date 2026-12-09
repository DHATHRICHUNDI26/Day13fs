from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient

BASE = datetime(2026, 1, 5, 12, 0, tzinfo=timezone.utc)


def create(client: TestClient, priority="critical", subject="Ticket"):
    response = client.post("/api/tickets", json={"subject": subject, "priority": priority})
    assert response.status_code == 201, response.text
    return response.json()


def test_create_ticket_sets_location_and_derived_fields(client: TestClient):
    response = client.post(
        "/api/tickets",
        json={"subject": "Printer offline", "description": "Floor 2", "priority": "critical"},
    )
    assert response.status_code == 201
    body = response.json()
    assert response.headers["Location"] == f"/api/tickets/{body['id']}"
    assert body["status"] == "open"
    assert body["sla_due_at"] == (BASE + timedelta(hours=4)).isoformat().replace("+00:00", "Z")
    assert body["sla_classification"] == "within_sla"
    assert body["data_quality_reason"] is None
    assert body["is_overdue"] is False
    assert body["is_resolved_late"] is False


def test_list_orders_by_created_at_descending(client: TestClient, clock):
    clock.set(BASE)
    first = create(client, subject="First")
    clock.set(BASE + timedelta(minutes=1))
    second = create(client, subject="Second")
    response = client.get("/api/tickets")
    assert response.status_code == 200
    ids = [ticket["id"] for ticket in response.json()]
    assert ids == [second["id"], first["id"]]


def test_get_and_patch_missing_ticket_returns_404(client: TestClient):
    assert client.get("/api/tickets/9999").status_code == 404
    assert client.patch("/api/tickets/9999", json={"subject": "Nope"}).status_code == 404


def test_create_validation_rejects_missing_or_invalid_priority(client: TestClient):
    assert client.post("/api/tickets", json={"subject": "No priority"}).status_code == 422
    assert client.post("/api/tickets", json={"subject": "Bad", "priority": "urgent"}).status_code == 422


def test_create_rejects_blank_subject(client: TestClient):
    response = client.post("/api/tickets", json={"subject": "   ", "priority": "high"})
    assert response.status_code == 422


def test_patch_requires_at_least_one_editable_field(client: TestClient):
    ticket = create(client)
    response = client.patch(f"/api/tickets/{ticket['id']}", json={})
    assert response.status_code == 422


def test_patch_rejects_null_for_non_nullable_fields(client: TestClient):
    ticket = create(client)
    for payload in ({"subject": None}, {"priority": None}, {"status": None}):
        response = client.patch(f"/api/tickets/{ticket['id']}", json=payload)
        assert response.status_code == 422, payload


def test_patch_trims_subject(client: TestClient):
    ticket = create(client)
    response = client.patch(f"/api/tickets/{ticket['id']}", json={"subject": "  Renamed  "})
    assert response.status_code == 200
    assert response.json()["subject"] == "Renamed"


def test_priority_change_recalculates_due_from_creation(client: TestClient):
    ticket = create(client, priority="medium")
    assert ticket["sla_due_at"] == (BASE + timedelta(hours=24)).isoformat().replace("+00:00", "Z")
    response = client.patch(f"/api/tickets/{ticket['id']}", json={"priority": "critical"})
    assert response.status_code == 200
    assert response.json()["sla_due_at"] == (BASE + timedelta(hours=4)).isoformat().replace("+00:00", "Z")


def test_non_priority_edit_preserves_due(client: TestClient):
    ticket = create(client)
    original_due = ticket["sla_due_at"]
    response = client.patch(f"/api/tickets/{ticket['id']}", json={"subject": "Renamed"})
    assert response.status_code == 200
    assert response.json()["sla_due_at"] == original_due


def test_resolve_and_reopen_retains_original_due(client: TestClient, clock):
    ticket = create(client)
    original_due = ticket["sla_due_at"]

    clock.set(BASE + timedelta(hours=1))
    resolved = client.patch(f"/api/tickets/{ticket['id']}", json={"status": "resolved"}).json()
    assert resolved["resolved_at"] is not None
    assert resolved["sla_classification"] == "resolved_on_time"
    assert resolved["sla_due_at"] == original_due

    clock.set(BASE + timedelta(hours=10))
    reopened = client.patch(f"/api/tickets/{ticket['id']}", json={"status": "in_progress"}).json()
    assert reopened["resolved_at"] is None
    assert reopened["sla_due_at"] == original_due
    assert reopened["sla_classification"] == "overdue"
    assert reopened["is_overdue"] is True


def test_resolved_late_is_not_overdue(client: TestClient, clock):
    ticket = create(client)
    clock.set(BASE + timedelta(hours=5))
    late = client.patch(f"/api/tickets/{ticket['id']}", json={"status": "resolved"}).json()
    assert late["sla_classification"] == "resolved_late"
    assert late["is_overdue"] is False
    assert late["is_resolved_late"] is True


def test_legacy_data_quality_rows(client: TestClient, insert_legacy):
    missing_priority = insert_legacy(
        subject="Legacy priority",
        priority=None,
        status="open",
        created_at=BASE,
        resolved_at=None,
    )
    missing_resolution = insert_legacy(
        subject="Legacy resolution",
        priority="high",
        status="resolved",
        created_at=BASE,
        resolved_at=None,
    )
    invalid_priority = insert_legacy(
        subject="Legacy invalid",
        priority="urgent",
        status="open",
        created_at=BASE,
        resolved_at=None,
    )

    one = client.get(f"/api/tickets/{missing_priority.id}").json()
    assert one["priority"] is None
    assert one["sla_due_at"] is None
    assert one["sla_classification"] == "data_quality_exception"
    assert one["data_quality_reason"] == "missing_or_invalid_priority"
    assert one["is_overdue"] is False
    assert one["is_resolved_late"] is False

    two = client.get(f"/api/tickets/{missing_resolution.id}").json()
    assert two["sla_due_at"] is not None
    assert two["sla_classification"] == "data_quality_exception"
    assert two["data_quality_reason"] == "missing_resolution_timestamp"

    three = client.get(f"/api/tickets/{invalid_priority.id}").json()
    assert three["priority"] is None
    assert three["data_quality_reason"] == "missing_or_invalid_priority"


def test_sla_classification_changes_with_clock_without_edits(client: TestClient, clock):
    ticket = create(client)

    clock.set(BASE + timedelta(hours=3, minutes=59))
    assert client.get(f"/api/tickets/{ticket['id']}").json()["sla_classification"] == "within_sla"

    clock.set(BASE + timedelta(hours=4))
    assert client.get(f"/api/tickets/{ticket['id']}").json()["sla_classification"] == "within_sla"

    clock.set(BASE + timedelta(hours=4, seconds=1))
    body = client.get(f"/api/tickets/{ticket['id']}").json()
    assert body["sla_classification"] == "overdue"
    assert body["is_overdue"] is True
