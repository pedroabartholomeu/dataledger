from datetime import UTC, date, datetime
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.core.workspaces import WorkspaceManager, get_workspace_manager
from backend.main import app
from backend.modules.rat_grc.models import LegalBasisArt6


@pytest.fixture
def pdf_client(tmp_path: Path):
    manager = WorkspaceManager(
        base_dir=tmp_path / "workspaces",
        legacy_demo_db=tmp_path / "no_legacy.db",
    )
    app.dependency_overrides[get_workspace_manager] = lambda: manager
    try:
        with TestClient(app) as client:
            yield client, manager
    finally:
        app.dependency_overrides.clear()


def _seed_rich_workspace(client: TestClient, suffix: str = "áéíóú ñ ü ¿¡ <test> & SOC ↔ DPO") -> None:
    rat_payload = {
        "id": "RAT-001",
        "name": f"Historiales Clínicos {suffix}",
        "department": "Dirección Médica",
        "controller_name": "Clínica Demo S.L.",
        "controller_contact": "privacidad@demo.invalid",
        "purpose_bases": [
            {"purpose": f"Asistencia sanitaria {suffix}", "legal_basis_code": LegalBasisArt6.CONTRACT.value}
        ],
        "data_subjects": ["Pacientes"],
        "data_categories": ["Identificativos", "Salud"],
        "has_special_categories": True,
        "special_category_basis": "Art. 9.2.h RGPD",
        "review_cycle_months": 12,
        "last_reviewed_at": date(2026, 9, 1).isoformat(),
    }
    assert client.post("/api/v1/rat/activities", json=rat_payload).status_code == 200
    assert (
        client.post(
            "/api/v1/rat/activities/RAT-001/dpia-screening",
            json={"large_scale": True, "justification_notes": f"Notas {suffix}"},
        ).status_code
        == 201
    )

    vendor_payload = {
        "id": "VND-001",
        "name": f"CloudSalud España & Co <{suffix}>",
        "service_category": "Infraestructura Cloud",
        "country": "US",
        "processing_locations": ["US"],
        "linked_rat_ids": ["RAT-001"],
        "dpa_status": "missing",
        "dpa_signed_at": None,
        "dpa_review_cycle_months": 12,
        "last_assessed_at": "2026-08-01",
        "subprocessors": [{"name": "Sub US", "country": "US", "purpose": "Analítica"}],
        "art28_clauses_checklist": {
            "documented_instructions": True,
            "confidentiality_commitment": True,
            "security_art32": False,
            "subprocessor_authorization": False,
            "dsar_and_breach_assistance": True,
            "breach_notification_hours": 72,
            "deletion_or_return_on_exit": True,
            "audit_rights": True,
        },
        "international_transfer": True,
        "transfer_safeguard": None,
        "transfer_documentation_ref": None,
        "criticality": "high",
    }
    assert client.post("/api/v1/vendors/processors", json=vendor_payload).status_code == 201

    inc_payload = {
        "incident_id": "INC-001",
        "title": f"Ransomware clínica {suffix}",
        "source_system": "EDR",
        "detected_at_utc": datetime(2026, 12, 20, 8, 0, tzinfo=UTC).isoformat(),
        "controller_awareness_at_utc": datetime(2026, 12, 20, 10, 0, tzinfo=UTC).isoformat(),
        "entity_in_nis2_scope": True,
        "is_significant_service_disruption": True,
        "affects_personal_data": True,
        "linked_rat_ids": ["RAT-001"],
        "affected_data_categories": ["Identificativos", "Salud"],
        "has_special_categories_art9": True,
        "involves_minors": False,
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
        "technical_summary": f"Resumen técnico {suffix}",
    }
    assert client.post("/api/v1/incidents/tickets", json=inc_payload).status_code == 200
    assert (
        client.post(
            "/api/v1/incidents/tickets/INC-001/decisions",
            json={
                "decision_id": "DEC-1",
                "incident_id": "INC-001",
                "decided_by": "DPO Interno",
                "role": "DPO",
                "notify_aepd": True,
                "notify_csirt_nis2": True,
                "notify_data_subjects": False,
                "phased_delivery_art33_4": True,
                "rationale": f"Notificación inicial en curso {suffix}",
            },
        ).status_code
        == 201
    )

    dsar_payload = {
        "request_id": "DSAR-001",
        "requester_ref": "TIT-2026-0041",
        "right_type": "access",
        "department_assigned": "Atención al Cliente",
        "channel": "web_form",
        "received_at": "2026-12-01",
        "identity_status": "verified",
        "identity_verified_at": "2026-12-02",
        "status": "in_progress",
        "extended": False,
        "linked_rat_ids": ["RAT-001"],
        "lodge_lock_art32_lopdgdd": False,
        "summary_note": f"Acceso a copia de datos {suffix}",
    }
    assert client.post("/api/v1/dsar/requests", json=dsar_payload).status_code == 200
    assert (
        client.post(
            "/api/v1/dsar/requests/DSAR-001/events",
            json={
                "event_id": "EVT-1",
                "request_id": "DSAR-001",
                "actor": "DPO Interno",
                "action": "verificacion",
                "note": f"Identidad verificada correctamente {suffix}",
            },
        ).status_code
        == 201
    )


def _assert_valid_pdf(resp, expected_filename: str) -> bytes:
    assert resp.status_code == 200, resp.text
    assert "application/pdf" in resp.headers["content-type"]
    assert expected_filename in resp.headers.get("content-disposition", "")
    assert resp.content.startswith(b"%PDF-")
    assert len(resp.content) > 1000
    return resp.content


def test_all_five_pdf_exports_handle_spanish_chars_and_404(pdf_client):
    client, _ = pdf_client
    _seed_rich_workspace(client)

    rat_pdf = _assert_valid_pdf(client.get("/api/v1/rat/export?format=pdf"), "rat_art30_export.pdf")
    vnd_pdf = _assert_valid_pdf(client.get("/api/v1/vendors/export?format=pdf"), "encargados_art28.pdf")
    inc_pdf = _assert_valid_pdf(
        client.get("/api/v1/incidents/tickets/INC-001/export?format=pdf"), "incident_INC-001.pdf"
    )
    dsar_pdf = _assert_valid_pdf(
        client.get("/api/v1/dsar/requests/DSAR-001/export?format=pdf"), "dsar_DSAR-001.pdf"
    )
    exec_pdf = _assert_valid_pdf(
        client.get("/api/v1/dsar/analytics/export?format=pdf"), "privacy_ops_analytics.pdf"
    )
    assert all(len(blob) > 1000 for blob in (rat_pdf, vnd_pdf, inc_pdf, dsar_pdf, exec_pdf))

    assert client.get("/api/v1/incidents/tickets/NO-EXISTE/export?format=pdf").status_code == 404
    assert client.get("/api/v1/dsar/requests/NO-EXISTE/export?format=pdf").status_code == 404


def test_pdf_export_is_isolated_by_workspace(pdf_client):
    client, _ = pdf_client
    _seed_rich_workspace(client, suffix="demo")
    demo_pdf = _assert_valid_pdf(client.get("/api/v1/rat/export?format=pdf"), "rat_art30_export.pdf")

    assert client.post("/api/v1/workspaces", json={"name": "cliente-pdf"}).status_code == 201
    assert client.post("/api/v1/workspaces/cliente-pdf/activate").status_code == 200
    empty_pdf = _assert_valid_pdf(client.get("/api/v1/rat/export?format=pdf"), "rat_art30_export.pdf")

    assert demo_pdf != empty_pdf
