from fastapi.testclient import TestClient

from aiops.api.app import app


def test_api_health_returns_ok() -> None:
    client = TestClient(app)
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_investigate_get_and_approve_flow() -> None:
    client = TestClient(app)

    create_resp = client.post("/api/investigate", json={"alert": "High 5xx rate on checkout"})
    assert create_resp.status_code == 200
    report_id = create_resp.json()["id"]
    assert isinstance(report_id, str) and report_id

    get_resp = client.get(f"/api/reports/{report_id}")
    assert get_resp.status_code == 200
    report = get_resp.json()
    assert report["id"] == report_id
    assert report["alert"] == "High 5xx rate on checkout"
    assert report["status"] == "pending"
    assert isinstance(report["evidence"], list) and len(report["evidence"]) >= 1
    assert isinstance(report["proposed_actions"], list) and len(report["proposed_actions"]) >= 1
    assert isinstance(report["confidence"], float)

    approve_resp = client.post(f"/api/reports/{report_id}/approve")
    assert approve_resp.status_code == 200
    assert approve_resp.json()["status"] == "approved"

    get_after = client.get(f"/api/reports/{report_id}")
    assert get_after.status_code == 200
    assert get_after.json()["status"] == "approved"


def test_report_routes_return_404_for_missing_id() -> None:
    client = TestClient(app)
    assert client.get("/api/reports/does-not-exist").status_code == 404
    assert client.post("/api/reports/does-not-exist/approve").status_code == 404
