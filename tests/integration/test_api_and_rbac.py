"""Integration tests for FastAPI endpoints, RBAC enforcement, and workflows."""

from fastapi.testclient import TestClient

from api.main import app

client = TestClient(app)


def _get_token(username: str, password: str) -> str:
    resp = client.post("/api/v1/auth/login", json={"username": username, "password": password})
    assert resp.status_code == 200
    return resp.json()["access_token"]


def test_health_and_auth():
    assert client.get("/api/v1/health").status_code == 200
    assert client.get("/api/v1/borrowers").status_code == 401
    bad = client.post("/api/v1/auth/login", json={"username": "analyst_demo", "password": "wrong"})
    assert bad.status_code == 401


def test_rbac_enforcement():
    rm_token = _get_token("rm_demo", "RmDemo@123")
    # RM cannot run stress scenarios or configure rules
    r_scen = client.post(
        "/api/v1/portfolio/scenarios/run",
        headers={"Authorization": f"Bearer {rm_token}"},
        json={"scenario_name": "Unauthorized Test"},
    )
    assert r_scen.status_code == 403

    r_rule = client.put(
        "/api/v1/admin/rules/EWS-001",
        headers={"Authorization": f"Bearer {rm_token}"},
        json={"new_threshold": 20, "change_reason": "Attempted unauthorized change"},
    )
    assert r_rule.status_code == 403


def test_borrower_360_portfolio_and_exports():
    token = _get_token("analyst_demo", "Analyst@123")
    headers = {"Authorization": f"Bearer {token}"}

    summary = client.get("/api/v1/portfolio/summary", headers=headers)
    assert summary.status_code == 200
    assert summary.json()["total_borrowers"] == 1000

    b_list = client.get("/api/v1/borrowers?page=1&page_size=5", headers=headers)
    assert b_list.status_code == 200
    first_id = b_list.json()["items"][0]["borrower_id"]

    b360 = client.get(f"/api/v1/borrowers/{first_id}", headers=headers)
    assert b360.status_code == 200
    assert b360.json()["profile"]["borrower_id"] == first_id

    csv_exp = client.get("/api/v1/portfolio/reports/export?fmt=csv", headers=headers)
    assert csv_exp.status_code == 200
    assert "Borrower ID" in csv_exp.text

    xlsx_exp = client.get("/api/v1/portfolio/reports/export?fmt=xlsx", headers=headers)
    assert xlsx_exp.status_code == 200
    assert len(xlsx_exp.content) > 500


def test_admin_maker_checker_and_audit_logs():
    admin_token = _get_token("admin_demo", "Admin@123")
    headers = {"Authorization": f"Bearer {admin_token}"}

    # Maker == Checker must fail
    bad_mc = client.put(
        "/api/v1/admin/rules/EWS-005",
        headers=headers,
        json={"new_threshold": 0.92, "change_reason": "Calibration test", "approved_by": "admin_demo"},
    )
    assert bad_mc.status_code == 400

    ok_mc = client.put(
        "/api/v1/admin/rules/EWS-005",
        headers=headers,
        json={"new_threshold": 0.90, "change_reason": "Calibration verified", "approved_by": "crm_demo"},
    )
    assert ok_mc.status_code == 200

    logs = client.get("/api/v1/admin/audit-logs?limit=10", headers=headers)
    assert logs.status_code == 200
    assert len(logs.json()) > 0
