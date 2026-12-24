import json
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.main import app
from backend.modules.incidents.repository import SQLiteIncidentRepository
from backend.modules.incidents.router import get_incident_repository
from backend.modules.rat_grc.models import TreatmentActivity
from backend.modules.rat_grc.repository import SQLiteRATRepository
from backend.modules.rat_grc.router import get_rat_repository


@pytest.fixture
def incident_client(tmp_path: Path):
    db_url = f"sqlite:///{(tmp_path / 'inc_test.db').as_posix()}"
    rat_repo = SQLiteRATRepository(database_url=db_url)
    rat_repo.init_schema()
    rat_repo.upsert(
        TreatmentActivity(
            id="RAT-001",
            name="Historiales Clínicos",
            department="Dirección Médica",
            purpose="Asistencia sanitaria",
            legal_basis="Art. 6.1.b RGPD",
            special_category_basis="Art. 9.2.h RGPD",
            data_categories=["Identificativos", "Salud"],
            has_special_categories=True,
            retention_period="5 años (Ley 41/2002)",
            review_cycle_months=6,
            last_reviewed_at=date(2026, 10, 15),
            implemented_controls=["CTRL-RBAC", "CTRL-BACKUP", "CTRL-ENC-TRANSIT", "CTRL-AUDIT-LOG"],
        )
    )

    inc_repo = SQLiteIncidentRepository(database_url=db_url)
    inc_repo.init_schema()

    app.dependency_overrides[get_rat_repository] = lambda: rat_repo
    app.dependency_overrides[get_incident_repository] = lambda: inc_repo
    try:
        with TestClient(app) as client:
            yield client
    finally:
        app.dependency_overrides.clear()


def _payload(**overrides) -> dict:
    detected = datetime.now(UTC) - timedelta(hours=10)
    data = {
        "incident_id": "INC-API-01",
        "title": "Ransomware en nodo clínico",
        "source_system": "EDR",
        "detected_at_utc": detected.isoformat(),
        "controller_awareness_at_utc": (detected + timedelta(hours=2)).isoformat(),
        "nis2_significant_awareness_at_utc": (detected + timedelta(hours=2)).isoformat(),
        "entity_in_nis2_scope": True,
        "is_significant_service_disruption": True,
        "affects_personal_data": True,
        "linked_rat_ids": ["RAT-001"],
        "affected_data_categories": ["Identificativos", "Salud"],
        "has_special_categories_art9": True,
        "involves_minors": True,
        "involves_financial_data": False,
        "estimated_affected_subjects": 1200,
        "cia_impact": {
            "confidentiality": True,
            "integrity": True,
            "availability": True,
            "encryption_at_rest_intact": False,
            "backup_recovery_verified": False,
        },
        "malicious_intent": True,
        "containment_status": "investigating",
        "technical_summary": "Incidente técnico agregado sin PII.",
    }
    data.update(overrides)
    return data


def test_incidents_crud_lifecycle_with_enisa_risk_deadlines_and_rat_cross_check(incident_client):
    create = incident_client.post("/api/v1/incidents/tickets", json=_payload())
    assert create.status_code == 200
    body = create.json()
    assert body["status"] == "saved"
    assert body["risk_breakdown"]["risk_level"] == "very_high"
    assert any(c["rat_id"] == "RAT-001" and "CTRL-ENC-REST" in c["missing_controls"] for c in body["rat_cross_checks"])

    listed = incident_client.get("/api/v1/incidents/tickets")
    assert listed.status_code == 200
    assert len(listed.json()["data"]) == 1

    detail = incident_client.get("/api/v1/incidents/tickets/INC-API-01")
    assert detail.status_code == 200
    assert detail.json()["data"]["decisions"] == []

    deleted = incident_client.delete("/api/v1/incidents/tickets/INC-API-01")
    assert deleted.status_code == 200
    assert incident_client.delete("/api/v1/incidents/tickets/INC-API-01").status_code == 404
    assert incident_client.get("/api/v1/incidents/tickets/INC-API-01").status_code == 404


def test_decisions_append_only_validation_and_cascade_delete(incident_client):
    incident_client.post("/api/v1/incidents/tickets", json=_payload(incident_id="INC-DEC-01"))

    dec_payload = {
        "decision_id": "DEC-001",
        "incident_id": "INC-DEC-01",
        "decided_by": "DPO Interno",
        "role": "Joint_SOC_DPO",
        "notify_aepd": True,
        "notify_csirt_nis2": True,
        "notify_data_subjects": True,
        "phased_delivery_art33_4": True,
        "rationale": "Se inicia notificación temprana 24h CSIRT y entrega por fases AEPD.",
        "rules_version": "1.0.0",
    }
    bad_note = incident_client.post(
        "/api/v1/incidents/tickets/INC-DEC-01/decisions",
        json=dict(dec_payload, rationale="muy corto"),
    )
    assert bad_note.status_code == 422

    mismatch = incident_client.post(
        "/api/v1/incidents/tickets/INC-DEC-01/decisions",
        json=dict(dec_payload, incident_id="OTRO-ID"),
    )
    assert mismatch.status_code == 422

    ok = incident_client.post("/api/v1/incidents/tickets/INC-DEC-01/decisions", json=dec_payload)
    assert ok.status_code == 201

    detail = incident_client.get("/api/v1/incidents/tickets/INC-DEC-01").json()["data"]
    assert len(detail["decisions"]) == 1

    assert incident_client.post("/api/v1/incidents/tickets/MISSING/decisions", json=dec_payload).status_code == 404
    assert incident_client.delete("/api/v1/incidents/tickets/INC-DEC-01").status_code == 200


def test_export_incident_csv_markdown_json_and_formula_neutralization(incident_client):
    incident_client.post("/api/v1/incidents/tickets", json=_payload(incident_id="INC-EXP-01", title="=CMD|calc"))

    csv_resp = incident_client.get("/api/v1/incidents/tickets/INC-EXP-01/export?format=csv")
    assert csv_resp.status_code == 200
    assert "text/csv" in csv_resp.headers["content-type"]
    assert csv_resp.text.startswith("\ufeff")
    assert "'=CMD" in csv_resp.text

    md_resp = incident_client.get("/api/v1/incidents/tickets/INC-EXP-01/export?format=markdown")
    assert md_resp.status_code == 200
    assert "ENISA" in md_resp.text
    assert "RAT-001" in md_resp.text

    json_resp = incident_client.get("/api/v1/incidents/tickets/INC-EXP-01/export?format=json")
    assert json_resp.status_code == 200
    assert json.loads(json_resp.text)["deterministic_engine"] is True

    assert incident_client.get("/api/v1/incidents/tickets/INC-EXP-01/export?format=xml").status_code == 422


def test_draft_summary_uses_deterministic_fallback_when_ollama_disabled(incident_client):
    incident_client.post("/api/v1/incidents/tickets", json=_payload(incident_id="INC-DRF-01"))
    resp = incident_client.post("/api/v1/incidents/tickets/INC-DRF-01/draft-summary")
    assert resp.status_code == 200
    body = resp.json()
    assert body["source"] == "deterministic_fallback"
    assert "INC-DRF-01" in body["draft"]
    assert "very_high" in body["draft"]
