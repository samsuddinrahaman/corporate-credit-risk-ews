"""Additional integration tests for Alert Lifecycle, Scenario Execution, and ML Pipeline."""

from fastapi.testclient import TestClient

from api.main import app
from src.data_generation.generator import generate_synthetic_dataset
from src.machine_learning.pipeline import train_and_evaluate_models

client = TestClient(app)


def _login(username: str, password: str) -> dict[str, str]:
    resp = client.post("/api/v1/auth/login", json={"username": username, "password": password})
    assert resp.status_code == 200
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


def test_alert_lifecycle_and_notes_api():
    crm_headers = _login("crm_demo", "CrmDemo@123")
    al_resp = client.get("/api/v1/alerts?status=New Alert&page_size=5", headers=crm_headers)
    assert al_resp.status_code == 200
    items = al_resp.json()["items"]
    assert len(items) > 0
    alert_id = items[0]["alert_id"]

    # Assign
    assign = client.post(f"/api/v1/alerts/{alert_id}/assign", headers=crm_headers, json={"assigned_to": "analyst_demo"})
    assert assign.status_code == 200
    assert assign.json()["status"] == "Assigned"

    # Transition Assigned -> Under Review -> Resolved
    t1 = client.post(f"/api/v1/alerts/{alert_id}/transition", headers=crm_headers, json={"next_status": "Under Review", "comment": "Reviewing financials"})
    assert t1.status_code == 200
    t2 = client.post(f"/api/v1/alerts/{alert_id}/transition", headers=crm_headers, json={"next_status": "Resolved", "comment": "Rectification confirmed"})
    assert t2.status_code == 200

    # Add investigation note
    note = client.post(f"/api/v1/alerts/{alert_id}/notes", headers=crm_headers, json={"note_text": "Verified escrow inflows"})
    assert note.status_code == 200


def test_scenario_execution_and_industry_exposure_api():
    crm_headers = _login("crm_demo", "CrmDemo@123")
    ind = client.get("/api/v1/portfolio/industry-exposure", headers=crm_headers)
    assert ind.status_code == 200
    assert len(ind.json()) == 12

    scen = client.post(
        "/api/v1/portfolio/scenarios/run",
        headers=crm_headers,
        json={"scenario_name": "Pytest Moderate Stress", "revenue_shock_pct": -0.10, "interest_rate_shock_bps": 150},
    )
    assert scen.status_code == 200
    assert scen.json()["summary"]["stressed_ecl_inr"] >= scen.json()["summary"]["baseline_ecl_inr"]


def test_ml_pipeline_training_and_evaluation():
    datasets = generate_synthetic_dataset(profile="dev", export_files=False)
    out = train_and_evaluate_models(datasets, random_seed=42, save_artifacts=False)
    assert out["summary"]["champion_model"] in {"LogisticRegression", "RandomForest", "GradientBoosting"}
    assert out["summary"]["models"][out["summary"]["champion_model"]]["roc_auc"] > 0.70
