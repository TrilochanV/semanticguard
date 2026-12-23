from fastapi.testclient import TestClient

from app.main import app
from app.resilience import run_simulation

client = TestClient(app)

def test_health_reports_demo_mode():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["mode"] == "demo"

def test_dataset_catalog_is_synthetic():
    response = client.get("/api/v1/datasets")
    assert response.status_code == 200
    assert response.json()
    assert all(item["synthetic"] is True for item in response.json())

def test_unit_drift_inverse_restores_baseline():
    rows = [{"temperature": 20.0}, {"temperature": 30.0}]
    result = run_simulation("test", rows, "unit_drift", "temperature", True)
    assert result["correction_checks"][0]["passed"] is True
    assert result["baseline_summary"]["average"] == 25.0
    assert result["corrected_summary"]["average"] == 25.0

def test_status_mapping_is_detected_and_reversed():
    rows = [{"status": "RUN"}, {"status": "IDLE"}]
    result = run_simulation("test", rows, "status_mapping_drift", "status", True)
    assert result["detector_findings"][0]["code"] == "ENUM_SEMANTICS_CHANGED"
    assert result["correction_checks"][0]["passed"] is True

def test_timestamp_role_drift_requires_ingestion_field():
    rows = [{"event_time": "10:00", "ingestion_time": "10:03"}]
    result = run_simulation("test", rows, "timestamp_role_drift", "event_time", True)
    assert result["correction_checks"][0]["passed"] is True

def test_aggregation_drift_compares_average_and_sum():
    rows = [{"amount": 2}, {"amount": 4}, {"amount": 6}]
    result = run_simulation("test", rows, "aggregation_drift", "amount", True)
    assert result["baseline_summary"]["downstream_aggregation"]["value"] == 4
    assert result["faulty_summary"]["downstream_aggregation"]["value"] == 12

def test_unknown_dataset_returns_404():
    assert client.get("/api/v1/datasets/nope").status_code == 404
