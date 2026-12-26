from datetime import UTC, date, datetime, timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.core.config import settings
from backend.core.local_auth import clear_auth_manager_cache
from backend.core.workspaces import WorkspaceManager, get_workspace_manager
from backend.main import app


def _make_client(tmp_path: Path) -> TestClient:
    manager = WorkspaceManager(base_dir=tmp_path / "ws")
    app.dependency_overrides[get_workspace_manager] = lambda: manager
    return TestClient(app)


def test_starter_kit_templates_csv_import_and_ledger_integrity(tmp_path: Path):
    client = _make_client(tmp_path)
    try:
        # 1. Catálogo de plantillas
        tpl = client.get("/api/v1/productivity/templates")
        assert tpl.status_code == 200
        assert len(tpl.json()["data"]["rat_templates"]) == 5
        assert len(tpl.json()["data"]["vendor_templates"]) == 5

        # 2. Starter Kit (Clínica + SaaS fuera EEE + IA)
        sk = client.post(
            "/api/v1/productivity/starter-kit/apply",
            json={
                "profile": "clinic",
                "has_employees": True,
                "has_web_newsletter": True,
                "has_cctv": True,
                "has_health_art9": True,
                "has_non_eea_saas": True,
                "uses_ai": True,
            },
        )
        assert sk.status_code == 201
        sk_data = sk.json()["data"]
        assert len(sk_data["created_rat_ids"]) >= 4
        assert len(sk_data["created_retention_ids"]) == len(sk_data["created_rat_ids"])
        assert len(sk_data["created_vendor_ids"]) == 1
        assert len(sk_data["created_capa_ids"]) >= 3

        # 3. Clonado 1 clic de plantillas
        c_rat = client.post("/api/v1/productivity/templates/rat/tpl-payroll")
        assert c_rat.status_code == 201
        assert c_rat.json()["data"]["id"].startswith("RAT-TPL-")

        c_vnd = client.post("/api/v1/productivity/templates/vendor/tpl-mailchimp")
        assert c_vnd.status_code == 201
        assert c_vnd.json()["data"]["id"].startswith("VND-TPL-")

        # 4. Importador CSV con fila válida y fila inválida
        imp_rat = client.post(
            "/api/v1/productivity/import/rat",
            json={
                "rows": [
                    {"name": "Gestión de Flotas", "department": "Operaciones", "legal_basis_code": "contrato"},
                    {"name": "X", "department": ""},
                ]
            },
        )
        assert imp_rat.status_code == 200
        assert imp_rat.json()["data"]["imported_count"] == 1
        assert imp_rat.json()["data"]["skipped_count"] == 1

        imp_vnd = client.post(
            "/api/v1/productivity/import/vendors",
            json={
                "rows": [
                    {"name": "Logística Iberia", "country": "ES", "dpa_status": "signed", "criticality": "low"},
                    {"name": "A", "country": "X"},
                ]
            },
        )
        assert imp_vnd.status_code == 200
        assert imp_vnd.json()["data"]["imported_count"] == 1
        assert imp_vnd.json()["data"]["skipped_count"] == 1

        # 5. Integridad SHA-256 tras todas las operaciones
        ver = client.get("/api/v1/ledger/verify")
        assert ver.status_code == 200
        assert ver.json()["data"]["status"] == "valid"

        events = client.get("/api/v1/ledger/events?module=productivity").json()["data"]["events"]
        actions = {e["action"] for e in events}
        assert {"starter_kit.applied", "template.cloned", "csv_import.rat", "csv_import.vendors"} <= actions
    finally:
        app.dependency_overrides.clear()


def test_dsar_response_templates_radar_ics_and_pre_inspection(tmp_path: Path):
    client = _make_client(tmp_path)
    try:
        # Crear DSAR próxima a vencer + formación vencida + incidente
        rec_date = (date.today() - timedelta(days=20)).isoformat()
        assert (
            client.post(
                "/api/v1/dsar/requests",
                json={
                    "request_id": "DSAR-V72",
                    "requester_ref": "TIT-V72",
                    "right_type": "erasure",
                    "received_at": rec_date,
                    "department_assigned": "Legal",
                },
            ).status_code
            == 200
        )

        # 4 plantillas deterministas de respuesta DSAR
        for tpl_id in ("ack", "grant", "extension_2m", "partial_denial_block_art32"):
            r = client.get(f"/api/v1/dsar/requests/DSAR-V72/response-template?template={tpl_id}&format=json")
            assert r.status_code == 200
            body = r.json()["data"]
            assert body["requires_human_review"] is True
            assert "DSAR-V72" in body["body_text"]

        md = client.get("/api/v1/dsar/requests/DSAR-V72/response-template?template=partial_denial_block_art32&format=markdown")
        assert md.status_code == 200
        assert "Art. 32" in md.text

        pdf = client.get("/api/v1/dsar/requests/DSAR-V72/response-template?template=extension_2m&format=pdf")
        assert pdf.status_code == 200
        assert pdf.content.startswith(b"%PDF-")

        # Añadir incidente reciente y formación próxima a renovar
        assert (
            client.post(
                "/api/v1/incidents/tickets",
                json={
                    "incident_id": "INC-V72",
                    "title": "Fuga prueba",
                    "source_system": "SIEM",
                    "detected_at_utc": datetime.now(UTC).isoformat(),
                    "controller_awareness_at_utc": datetime.now(UTC).isoformat(),
                },
            ).status_code
            == 200
        )
        assert (
            client.post(
                "/api/v1/training/sessions",
                json={
                    "title": "RGPD Anual",
                    "target_group": "Plantilla",
                    "regulatory_scope": "rgpd_lopdgdd",
                    "delivered_at_utc": (date.today() - timedelta(days=360)).isoformat(),
                    "renewal_period_months": 12,
                    "next_renewal_utc": (date.today() + timedelta(days=5)).isoformat(),
                    "attendee_count": 10,
                    "target_headcount": 12,
                },
            ).status_code
            == 201
        )

        # Radar de 30 días + .ics RFC 5545
        radar = client.get("/api/v1/productivity/radar?days=30")
        assert radar.status_code == 200
        items = radar.json()["data"]["items"]
        sources = {i["source"] for i in items}
        assert {"dsar", "training"} <= sources

        ics = client.get("/api/v1/productivity/radar/export.ics?days=30")
        assert ics.status_code == 200
        assert "text/calendar" in ics.headers["content-type"]
        assert "BEGIN:VCALENDAR" in ics.text
        assert "BEGIN:VEVENT" in ics.text
        assert "END:VCALENDAR" in ics.text

        # Semáforo Pre-Inspección (5 checks)
        pi = client.get("/api/v1/dossier/pre-inspection")
        assert pi.status_code == 200
        pi_data = pi.json()["data"]
        assert pi_data["total_checks"] == 5
        assert len(pi_data["checks"]) == 5

        # Cadena SHA-256 intacta
        assert client.get("/api/v1/ledger/verify").json()["data"]["status"] == "valid"
    finally:
        app.dependency_overrides.clear()


@pytest.mark.auth_strict
def test_new_v72_endpoints_require_local_auth(tmp_path: Path, monkeypatch):
    monkeypatch.setattr(settings, "auth_enabled", True)
    clear_auth_manager_cache()
    manager = WorkspaceManager(base_dir=tmp_path / "ws")
    app.dependency_overrides[get_workspace_manager] = lambda: manager
    client = TestClient(app)
    try:
        assert client.get("/api/v1/productivity/templates").status_code == 401
        assert client.get("/api/v1/productivity/radar").status_code == 401
        assert client.get("/api/v1/productivity/radar/export.ics").status_code == 401
        assert client.get("/api/v1/dossier/pre-inspection").status_code == 401
        assert client.post("/api/v1/productivity/starter-kit/apply", json={}).status_code == 401
    finally:
        app.dependency_overrides.clear()
        clear_auth_manager_cache()
