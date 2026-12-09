from datetime import timedelta

from fastapi.testclient import TestClient


def test_empty_dashboard(client: TestClient, clock):
    response = client.get("/api/dashboard/sla")
    assert response.status_code == 200
    body = response.json()
    assert body["total_tickets"] == 0
    assert body["within_sla"] == 0
    assert body["overdue"] == 0
    assert body["resolved_late"] == 0
    assert body["data_quality_exceptions"] == 0
    assert body["compliance_percentage"] is None
    assert body["generated_at"] == clock.now.isoformat().replace("+00:00", "Z")


def test_mixed_dashboard_and_reconciliation(client: TestClient, clock, insert_legacy):
    client.post("/api/tickets", json={"subject": "Overdue", "priority": "critical"})
    clock.set(clock.now + timedelta(hours=10))
    client.post("/api/tickets", json={"subject": "Resolved late", "priority": "critical"})
    # Move clock forward, then resolve the third ticket late.
    clock.set(clock.now + timedelta(hours=5))
    late_id = client.get("/api/tickets").json()[0]["id"]
    client.patch(f"/api/tickets/{late_id}", json={"status": "resolved"})

    # Created now, so still within its 4h critical window.
    client.post("/api/tickets", json={"subject": "Within", "priority": "critical"})

    insert_legacy(
        subject="Legacy",
        priority=None,
        status="open",
        created_at=clock.now,
        resolved_at=None,
    )

    body = client.get("/api/dashboard/sla").json()
    assert body["total_tickets"] == 4
    assert body["overdue"] == 1
    assert body["resolved_late"] == 1
    assert body["data_quality_exceptions"] == 1
    assert body["within_sla"] == 1
    assert body["compliance_percentage"] == 25.0
    assert (
        body["within_sla"]
        + body["overdue"]
        + body["resolved_late"]
        + body["data_quality_exceptions"]
        == body["total_tickets"]
    )


def test_dashboard_metrics_change_with_clock_without_edits(client: TestClient, clock):
    client.post("/api/tickets", json={"subject": "Critical", "priority": "critical"})
    first = client.get("/api/dashboard/sla").json()
    assert first["overdue"] == 0

    clock.set(clock.now + timedelta(hours=4, seconds=1))
    second = client.get("/api/dashboard/sla").json()
    assert second["overdue"] == 1
    assert second["generated_at"] == clock.now.isoformat().replace("+00:00", "Z")
