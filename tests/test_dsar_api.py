import json
from datetime import date
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.main import app
from backend.modules.dsar_ops.repository import SQLiteDSARRepository
from backend.modules.dsar_ops.router import get_dsar_repository
from backend.modules.incidents.repository import SQLiteIncidentRepository
from backend.modules.incidents.router import get_incident_repository
from backend.modules.rat_grc.models import TreatmentActivity
from backend.modules.rat_grc.repository import SQLiteRATRepository
from backend.modules.rat_grc.router import get_rat_repository
from backend.modules.shadow_data.repository import SQLiteShadowDataRepository
from backend.modules.shadow_data.router import get_shadow_repository


@pytest.fixture
def dsar_client(tmp_path: Path):
    db_url = f"sqlite:///{(tmp_path / 'dsar_test.db').as_posix()}"
    rat_repo = SQLiteRATRepository(database_url=db_url)
    rat_repo.init_schema()
    rat_repo.upsert(
        TreatmentActivity(
            id="RAT-002",
            name="Nóminas",
            department="Recursos Humanos",
            purpose="Gestión laboral",
            legal_basis="Art. 6.1.b RGPD",
            data_categories=["Identificativos", "Financieros"],
            involves_financial_data=True,
            retention_period="4 años (LGT)",
            review_cycle_months=12,
            last_reviewed_at=date(2026, 9, 1),
        )
    )
    shadow_repo = SQLiteShadowDataRepository(database_url=db_url)
    shadow_repo.init_schema()
    inc_repo = SQLiteIncidentRepository(database_url=db_url)
    inc_repo.init_schema()
    dsar_repo = SQLiteDSARRepository(database_url=db_url)
    dsar_repo.init_schema()

    app.dependency_overrides[get_rat_repository] = lambda: rat_repo
    app.dependency_overrides[get_shadow_repository] = lambda: shadow_repo
    app.dependency_overrides[get_incident_repository] = lambda: inc_repo
    app.dependency_overrides[get_dsar_repository] = lambda: dsar_repo
    try:
        with TestClient(app) as client:
            yield client
    finally:
        app.dependency_overrides.clear()


def _payload(**overrides) -> dict:
    data = {
        "request_id": "DSAR-API-01",
        "requester_ref": "TIT-2026-0100",
        "right_type": "erasure",
        "department_assigned": "Recursos Humanos",
        "channel": "web_form",
        "received_at": "2026-12-01",
        "identity_status": "verified",
        "identity_verified_at": "2026-12-02",
        "status": "in_progress",
        "extended": False,
        "linked_rat_ids": ["RAT-002"],
        "lodge_lock_art32_lopdgdd": False,
        "summary_note": "Solicitud de supresión laboral.",
    }
    data.update(overrides)
    return data


def test_dsar_crud_lifecycle_and_cascade_events(dsar_client):
    create = dsar_client.post("/api/v1/dsar/requests", json=_payload())
    assert create.status_code == 200
    assert create.json()["status"] == "saved"
    assert any(a["rule_triggered"] == "R-DSAR-05" for a in create.json()["alerts"])

    listed = dsar_client.get("/api/v1/dsar/requests")
    assert listed.status_code == 200
    assert len(listed.json()["data"]) == 1

    bad_ev = dsar_client.post(
        "/api/v1/dsar/requests/DSAR-API-01/events",
        json={"event_id": "EV-1", "request_id": "DSAR-API-01", "actor": "DPO", "action": "note", "note": "corto"},
    )
    assert bad_ev.status_code == 422

    mismatch = dsar_client.post(
        "/api/v1/dsar/requests/DSAR-API-01/events",
        json={
            "event_id": "EV-1",
            "request_id": "OTRO",
            "actor": "DPO",
            "action": "lock_applied",
            "note": "Aplicado bloqueo Art. 32 LOPDGDD sobre nóminas.",
        },
    )
    assert mismatch.status_code == 422

    ok_ev = dsar_client.post(
        "/api/v1/dsar/requests/DSAR-API-01/events",
        json={
            "event_id": "EV-1",
            "request_id": "DSAR-API-01",
            "actor": "DPO Interno",
            "action": "lock_applied",
            "note": "Aplicado bloqueo Art. 32 LOPDGDD sobre nóminas.",
        },
    )
    assert ok_ev.status_code == 201

    detail = dsar_client.get("/api/v1/dsar/requests/DSAR-API-01")
    assert detail.status_code == 200
    assert len(detail.json()["data"]["events"]) == 1

    assert dsar_client.delete("/api/v1/dsar/requests/DSAR-API-01").status_code == 200
    assert dsar_client.delete("/api/v1/dsar/requests/DSAR-API-01").status_code == 404
    assert dsar_client.get("/api/v1/dsar/requests/DSAR-API-01").status_code == 404


def test_dsar_draft_response_uses_deterministic_fallback_when_ollama_disabled(dsar_client):
    dsar_client.post("/api/v1/dsar/requests", json=_payload(request_id="DSAR-DRF-01"))
    resp = dsar_client.post("/api/v1/dsar/requests/DSAR-DRF-01/draft-response")
    assert resp.status_code == 200
    body = resp.json()
    assert body["source"] == "deterministic_fallback"
    assert "TIT-2026-0100" in body["draft"]
    assert body["requires_human_review"] is True


def test_dsar_request_and_analytics_endpoints_and_exports_neutralize_formulas(dsar_client):
    dsar_client.post("/api/v1/dsar/requests", json=_payload(request_id="DSAR-EXP-01", requester_ref="=CMD|calc"))

    analytics = dsar_client.get("/api/v1/dsar/analytics")
    assert analytics.status_code == 200
    assert analytics.json()["data"]["rat_total_activities"] == 1
    assert analytics.json()["data"]["dsar_total_requests"] == 1

    csv_resp = dsar_client.get("/api/v1/dsar/requests/DSAR-EXP-01/export?format=csv")
    assert csv_resp.status_code == 200
    assert "text/csv" in csv_resp.headers["content-type"]
    assert csv_resp.text.startswith("\ufeff")
    assert "'=CMD" in csv_resp.text

    md_resp = dsar_client.get("/api/v1/dsar/requests/DSAR-EXP-01/export?format=markdown")
    assert md_resp.status_code == 200
    assert "DSAR-EXP-01" in md_resp.text

    json_resp = dsar_client.get("/api/v1/dsar/requests/DSAR-EXP-01/export?format=json")
    assert json_resp.status_code == 200
    assert json.loads(json_resp.text)["deterministic_engine"] is True

    assert dsar_client.get("/api/v1/dsar/requests/DSAR-EXP-01/export?format=xml").status_code == 422

    an_csv = dsar_client.get("/api/v1/dsar/analytics/export?format=csv")
    assert an_csv.status_code == 200 and an_csv.text.startswith("\ufeff")
    an_md = dsar_client.get("/api/v1/dsar/analytics/export?format=markdown")
    assert an_md.status_code == 200 and "Privacy Ops" in an_md.text
    an_json = dsar_client.get("/api/v1/dsar/analytics/export?format=json")
    assert an_json.status_code == 200 and json.loads(an_json.text)["module"] == "dsar_ops"
