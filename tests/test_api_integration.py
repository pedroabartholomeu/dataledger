from datetime import date
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.main import app
from backend.modules.rat_grc.repository import SQLiteRATRepository
from backend.modules.rat_grc.router import get_rat_repository
from backend.modules.rat_grc.rules import RULES_VERSION


@pytest.fixture
def api_client(tmp_path: Path):
    db_file = tmp_path / "api_test.db"
    repo = SQLiteRATRepository(database_url=f"sqlite:///{db_file.as_posix()}")
    repo.init_schema()
    app.dependency_overrides[get_rat_repository] = lambda: repo
    try:
        with TestClient(app) as client:
            yield client
    finally:
        app.dependency_overrides.clear()


def _sample_art9_payload(**overrides) -> dict:
    payload = {
        "id": "API-HEALTH-01",
        "name": "Telemedicina Urgencias",
        "department": "Dirección Médica",
        "purpose": "Atención sanitaria remota",
        "legal_basis": "Art. 6.1.b RGPD",
        "special_category_basis": None,
        "data_subjects": ["Pacientes"],
        "data_categories": ["Identificativos", "Salud"],
        "has_special_categories": True,
        "involves_minors": False,
        "involves_financial_data": False,
        "international_transfers": False,
        "retention_period": "5 años (Ley 41/2002)",
        "review_cycle_months": 6,
        "last_reviewed_at": "2026-11-01",
        "implemented_controls": ["CTRL-RBAC", "CTRL-BACKUP"],
    }
    payload.update(overrides)
    return payload


def test_health_endpoint_confirms_local_first_without_telemetry(api_client: TestClient):
    resp = api_client.get("/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["telemetry_enabled"] is False


def test_controls_catalog_returns_art32_iso_ens_entries(api_client: TestClient):
    resp = api_client.get("/api/v1/rat/controls")
    assert resp.status_code == 200
    controls = resp.json()["data"]
    expected_ids = {
        "CTRL-RBAC",
        "CTRL-BACKUP",
        "CTRL-MFA",
        "CTRL-ENC-REST",
        "CTRL-ENC-TRANSIT",
        "CTRL-AUDIT-LOG",
    }
    assert expected_ids.issubset(set(controls.keys()))
    for ctrl in controls.values():
        assert "gdpr_ref" in ctrl
        assert "iso27001_ref" in ctrl
        assert "ens_ref" in ctrl


def test_list_activities_empty_returns_audit_envelope(api_client: TestClient):
    resp = api_client.get("/api/v1/rat/activities")
    assert resp.status_code == 200
    body = resp.json()
    assert body["module"] == "rat_grc"
    assert body["rules_version"] == RULES_VERSION
    assert body["deterministic_engine"] is True
    assert body["data"] == []


def test_activities_crud_lifecycle_and_deterministic_findings(api_client: TestClient):
    payload = _sample_art9_payload()

    create_resp = api_client.post("/api/v1/rat/activities", json=payload)
    assert create_resp.status_code == 200
    created = create_resp.json()
    assert created["status"] == "saved"
    rules = {f["rule_triggered"] for f in created["findings"]}
    assert "R-RAT-01" in rules
    assert "R-RAT-03" in rules

    list_resp = api_client.get("/api/v1/rat/activities")
    assert list_resp.status_code == 200
    entries = list_resp.json()["data"]
    assert len(entries) == 1
    assert entries[0]["activity"]["id"] == "API-HEALTH-01"
    assert entries[0]["findings_count"] >= 2

    audit_resp = api_client.get("/api/v1/rat/activities/API-HEALTH-01/audit")
    assert audit_resp.status_code == 200
    audit_data = audit_resp.json()["data"]
    assert audit_data["activity"]["id"] == "API-HEALTH-01"
    assert audit_data["reviews"] == []

    del_resp = api_client.delete("/api/v1/rat/activities/API-HEALTH-01")
    assert del_resp.status_code == 200
    assert del_resp.json()["status"] == "deleted"

    assert api_client.delete("/api/v1/rat/activities/API-HEALTH-01").status_code == 404
    assert api_client.get("/api/v1/rat/activities/API-HEALTH-01/audit").status_code == 404


def test_post_invalid_activity_returns_422(api_client: TestClient):
    bad_transfer = _sample_art9_payload(
        id="API-BAD-01",
        international_transfers=True,
        transfer_destinations=[],
        transfer_mechanism=None,
    )
    assert api_client.post("/api/v1/rat/activities", json=bad_transfer).status_code == 422

    bad_control = _sample_art9_payload(
        id="API-BAD-02",
        implemented_controls=["CTRL-NO-EXISTE"],
    )
    assert api_client.post("/api/v1/rat/activities", json=bad_control).status_code == 422


def test_reviews_endpoints_append_and_list_dpo_reviews(api_client: TestClient):
    assert api_client.get("/api/v1/rat/activities/MISSING/reviews").status_code == 404

    api_client.post("/api/v1/rat/activities", json=_sample_art9_payload(id="API-REV-01"))

    review_payload = {
        "review_id": "REV-API-001",
        "activity_id": "API-REV-01",
        "reviewer": "DPO Interno",
        "rules_version": RULES_VERSION,
        "decision": "remediation_required",
        "rationale": "Faltan controles críticos Art. 32 para datos de salud.",
        "covered_signal_ids": ["R-RAT-01", "R-RAT-03"],
    }
    post_rev = api_client.post("/api/v1/rat/activities/API-REV-01/reviews", json=review_payload)
    assert post_rev.status_code == 201
    assert post_rev.json()["review"]["review_id"] == "REV-API-001"

    list_rev = api_client.get("/api/v1/rat/activities/API-REV-01/reviews")
    assert list_rev.status_code == 200
    assert len(list_rev.json()["data"]) == 1

    mismatch = dict(review_payload, review_id="REV-API-002", activity_id="OTRA-ID")
    assert api_client.post("/api/v1/rat/activities/API-REV-01/reviews", json=mismatch).status_code == 422

    assert api_client.post("/api/v1/rat/activities/MISSING/reviews", json=mismatch).status_code == 404
    assert date.today() is not None
