import json
from datetime import date
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.core.workspaces import WorkspaceManager, get_workspace_manager
from backend.main import app
from backend.modules.rat_grc.models import LegalBasisArt6


@pytest.fixture
def vendor_client(tmp_path: Path):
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


def _rat_art9(rat_id: str = "RAT-001") -> dict:
    return {
        "id": rat_id,
        "name": "Historiales Clínicos",
        "department": "Dirección Médica",
        "controller_name": "Clínica Demo S.L.",
        "controller_contact": "privacidad@demo.invalid",
        "purpose_bases": [
            {"purpose": "Atención sanitaria", "legal_basis_code": LegalBasisArt6.CONTRACT.value}
        ],
        "data_subjects": ["Pacientes"],
        "data_categories": ["Identificativos", "Salud"],
        "has_special_categories": True,
        "special_category_basis": "Art. 9.2.h RGPD",
        "review_cycle_months": 12,
        "last_reviewed_at": date(2026, 9, 1).isoformat(),
    }


def _vendor_payload(**overrides) -> dict:
    data = {
        "id": "VND-API-01",
        "name": "CloudSalud EU S.L.",
        "service_category": "Infraestructura Cloud",
        "country": "IE",
        "processing_locations": ["IE", "ES"],
        "linked_rat_ids": ["RAT-001"],
        "dpa_status": "missing",
        "dpa_signed_at": None,
        "dpa_review_cycle_months": 12,
        "last_assessed_at": "2026-10-01",
        "subprocessors": [
            {"name": "Sub US Analytics", "country": "US", "purpose": "Telemetría de red"}
        ],
        "art28_clauses_checklist": {
            "documented_instructions": True,
            "confidentiality_commitment": True,
            "security_art32": True,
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
    data.update(overrides)
    return data


def test_vendor_crud_events_audit_and_analytics_five_pillars(vendor_client):
    client, _ = vendor_client

    # Seed RAT-001 in demo workspace
    rat_resp = client.post("/api/v1/rat/activities", json=_rat_art9("RAT-001"))
    assert rat_resp.status_code == 200

    # Create vendor
    created = client.post("/api/v1/vendors/processors", json=_vendor_payload())
    assert created.status_code == 201
    body = created.json()
    rules = {s["rule_triggered"] for s in body["signals"]}
    assert {"R-VND-01", "R-VND-02", "R-VND-03", "R-VND-05", "R-VND-06"}.issubset(rules)

    # List & get
    listed = client.get("/api/v1/vendors/processors")
    assert listed.status_code == 200
    assert len(listed.json()["data"]) == 1

    fetched = client.get("/api/v1/vendors/processors/VND-API-01")
    assert fetched.status_code == 200

    # Update via PUT
    updated_payload = _vendor_payload(dpa_status="signed", dpa_signed_at="2026-10-15")
    updated = client.put("/api/v1/vendors/processors/VND-API-01", json=updated_payload)
    assert updated.status_code == 200
    assert updated.json()["vendor"]["dpa_status"] == "signed"
    assert not any(s["rule_triggered"] == "R-VND-01" for s in updated.json()["signals"])

    # Events append-only validation
    bad_ev = client.post(
        "/api/v1/vendors/processors/VND-API-01/events",
        json={"event_id": "EV-1", "vendor_id": "VND-API-01", "actor": "DPO", "event_type": "dpa", "notes": "corto"},
    )
    assert bad_ev.status_code == 422

    mismatch = client.post(
        "/api/v1/vendors/processors/VND-API-01/events",
        json={
            "event_id": "EV-1",
            "vendor_id": "OTRO",
            "actor": "DPO",
            "event_type": "dpa_signed",
            "notes": "Firma DPA registrada y validada por DPO.",
        },
    )
    assert mismatch.status_code == 422

    ok_ev = client.post(
        "/api/v1/vendors/processors/VND-API-01/events",
        json={
            "event_id": "EV-1",
            "vendor_id": "VND-API-01",
            "actor": "DPO Interno",
            "event_type": "dpa_signed",
            "notes": "Firma DPA registrada y validada por DPO.",
        },
    )
    assert ok_ev.status_code == 201

    audit = client.get("/api/v1/vendors/processors/VND-API-01/audit")
    assert audit.status_code == 200
    assert len(audit.json()["data"]["events"]) == 1

    # Cross-phase 5-pillar analytics
    analytics = client.get("/api/v1/dsar/analytics").json()["data"]
    assert analytics["vendors_total"] == 1
    assert analytics["vendors_dpa_gaps"] == 0
    assert analytics["vendors_rat_impacted"] == 1

    # Delete cascades
    assert client.delete("/api/v1/vendors/processors/VND-API-01").status_code == 200
    assert client.get("/api/v1/vendors/processors/VND-API-01").status_code == 404
    assert client.delete("/api/v1/vendors/processors/VND-API-01").status_code == 404


def test_vendor_workspace_isolation_backup_and_sanitized_exports(vendor_client):
    client, _ = vendor_client

    assert client.post("/api/v1/workspaces", json={"name": "cliente-v5"}).status_code == 201
    assert client.post("/api/v1/workspaces/cliente-v5/activate").status_code == 200
    assert (
        client.post(
            "/api/v1/vendors/processors",
            json=_vendor_payload(id="VND-CLI-1", name="=CMD|calc"),
        ).status_code
        == 201
    )

    # Export CSV/Markdown/JSON with formula neutralization
    csv_resp = client.get("/api/v1/vendors/export?format=csv")
    assert csv_resp.status_code == 200
    assert csv_resp.text.startswith("\ufeff")
    assert "'=CMD" in csv_resp.text

    md_resp = client.get("/api/v1/vendors/export?format=markdown")
    assert md_resp.status_code == 200 and "VND-CLI-1" in md_resp.text

    json_resp = client.get("/api/v1/vendors/export?format=json")
    assert json_resp.status_code == 200 and json.loads(json_resp.text)["module"] == "vendors"

    # Switch back to demo -> vendor must NOT exist there
    assert client.post("/api/v1/workspaces/demo/activate").status_code == 200
    assert client.get("/api/v1/vendors/processors").json()["data"] == []

    # Backup/restore preserves vendor data
    bkp = client.get("/api/v1/workspaces/cliente-v5/backup")
    assert bkp.status_code == 200
    assert client.post("/api/v1/workspaces/cliente-v5/activate").status_code == 200
    assert client.delete("/api/v1/vendors/processors/VND-CLI-1").status_code == 200
    assert client.get("/api/v1/vendors/processors").json()["data"] == []

    restored = client.post(
        "/api/v1/workspaces/cliente-v5/restore",
        files={"file": ("cliente-v5.db", bkp.content, "application/x-sqlite3")},
    )
    assert restored.status_code == 200
    ids = [v["vendor"]["id"] for v in client.get("/api/v1/vendors/processors").json()["data"]]
    assert ids == ["VND-CLI-1"]
