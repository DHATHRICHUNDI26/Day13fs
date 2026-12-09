from fastapi.testclient import TestClient


def seed_payload(**overrides):
    record = {
        "subject": "Seed ticket",
        "priority": "critical",
        "status": "open",
        "created_at": "2026-01-05T09:00:00Z",
        "resolved_at": None,
    }
    record.update(overrides)
    return [record]


def test_reset_deletes_all_tickets(client: TestClient):
    client.post("/api/tickets", json={"subject": "Existing", "priority": "high"})
    assert len(client.get("/api/tickets").json()) == 1

    response = client.post("/api/testing/reset")
    assert response.status_code == 204
    assert client.get("/api/tickets").json() == []


def test_seed_returns_201_with_created_count(client: TestClient):
    payload = [
        {
            "subject": "One",
            "priority": "critical",
            "status": "open",
            "created_at": "2026-01-05T09:00:00Z",
            "resolved_at": None,
        },
        {
            "subject": "Two",
            "priority": "high",
            "status": "resolved",
            "created_at": "2026-01-05T09:00:00Z",
            "resolved_at": "2026-01-05T18:00:00Z",
        },
    ]
    response = client.post("/api/testing/seed", json=payload)
    assert response.status_code == 201
    assert response.json() == {"created": 2}
    assert len(client.get("/api/tickets").json()) == 2


def test_seed_resolved_requires_resolved_at(client: TestClient):
    response = client.post("/api/testing/seed", json=seed_payload(status="resolved", resolved_at=None))
    assert response.status_code == 422


def test_seed_non_resolved_forbids_resolved_at(client: TestClient):
    response = client.post(
        "/api/testing/seed",
        json=seed_payload(status="open", resolved_at="2026-01-05T10:00:00Z"),
    )
    assert response.status_code == 422


def test_seed_resolved_at_cannot_precede_created_at(client: TestClient):
    response = client.post(
        "/api/testing/seed",
        json=seed_payload(
            status="resolved",
            created_at="2026-01-05T09:00:00Z",
            resolved_at="2026-01-05T08:00:00Z",
        ),
    )
    assert response.status_code == 422


def test_seed_rejects_unknown_fields(client: TestClient):
    response = client.post("/api/testing/seed", json=seed_payload(extra_field="nope"))
    assert response.status_code == 422


def test_seed_rejects_invalid_priority(client: TestClient):
    response = client.post("/api/testing/seed", json=seed_payload(priority="urgent"))
    assert response.status_code == 422


def test_seed_rejects_invalid_status(client: TestClient):
    response = client.post("/api/testing/seed", json=seed_payload(status="closed"))
    assert response.status_code == 422


def test_fixture_routes_are_unavailable_outside_test_mode(client_without_testing: TestClient):
    assert client_without_testing.post("/api/testing/reset").status_code == 404
    assert client_without_testing.post("/api/testing/seed", json=seed_payload()).status_code == 404
