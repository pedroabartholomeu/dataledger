from pathlib import Path

from fastapi.testclient import TestClient

from backend.core.workspaces import WorkspaceManager, get_workspace_manager
from backend.main import app


def _make_client(tmp_path: Path) -> TestClient:
    manager = WorkspaceManager(base_dir=tmp_path / "workspaces")
    app.dependency_overrides[get_workspace_manager] = lambda: manager
    return TestClient(app)


def test_art34_exemption_and_notification_blocks(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    try:
        client.post("/api/v1/workspaces", json={"name": "ws-art34", "template": "empty"})
        client.post("/api/v1/workspaces/ws-art34/activate")

        ticket = {
            "incident_id": "INC-EX-1",
            "title": "Ransomware en servidor de ficheros",
            "source_system": "EDR-SOC",
            "detected_at_utc": "2026-12-20T10:00:00Z",
            "controller_awareness_at_utc": "2026-12-20T12:00:00Z",
            "entity_in_nis2_scope": True,
            "is_significant_service_disruption": True,
            "affects_personal_data": True,
            "affected_data_categories": ["Identificativos"],
            "estimated_affected_subjects": 250,
            "cia_impact": {"confidentiality": True, "integrity": False, "availability": True},
            "malicious_intent": True,
            "containment_status": "contained",
            "technical_summary": "Equipo aislado por SOC.",
        }
        assert client.post("/api/v1/incidents/tickets", json=ticket).status_code == 200

        # R-EX34-01 + R-EX34-02 (cifrado fuerte sin claves comprometidas pero sin copia limpia)
        r1 = client.post(
            "/api/v1/incidents/tickets/INC-EX-1/art34-exemption",
            json={
                "data_encrypted": True,
                "encryption_strength": "strong_aes256_or_equivalent",
                "keys_or_credentials_compromised": False,
                "plaintext_exfiltration_possible": False,
                "ransomware_clean_backup_available": False,
            },
        )
        assert r1.status_code == 201
        ex1 = r1.json()["exemption"]
        assert ex1["outcome"] == "exempt_art34_3_a_encryption"
        assert ex1["availability_impact_warning"] is True
        assert "R-EX34-01" in ex1["triggered_rules"]
        assert "R-EX34-02" in ex1["triggered_rules"]
        eval_id = ex1["eval_id"]

        # Decision DPO
        dec = client.post(
            f"/api/v1/incidents/tickets/INC-EX-1/art34-exemption/{eval_id}/decision",
            json={
                "dpo_decision": "confirmed_exempt",
                "dpo_rationale": "Se acredita cifrado AES-256 sin compromiso de claves.",
                "decided_by": "DPO",
            },
        )
        assert dec.status_code == 200
        assert dec.json()["exemption"]["dpo_decision"] == "confirmed_exempt"

        # R-EX34-03 (medidas ulteriores eliminan alto riesgo)
        r2 = client.post(
            "/api/v1/incidents/tickets/INC-EX-1/art34-exemption",
            json={
                "data_encrypted": True,
                "encryption_strength": "strong_aes256_or_equivalent",
                "keys_or_credentials_compromised": True,
                "subsequent_measures_eliminate_high_risk": True,
                "ransomware_clean_backup_available": True,
            },
        )
        assert r2.json()["exemption"]["outcome"] == "exempt_art34_3_b_subsequent_measures"
        assert "R-EX34-03" in r2.json()["exemption"]["triggered_rules"]

        # R-EX34-04 (requiere comunicacion Art. 34)
        r3 = client.post(
            "/api/v1/incidents/tickets/INC-EX-1/art34-exemption",
            json={"data_encrypted": False, "encryption_strength": "none"},
        )
        assert r3.json()["exemption"]["outcome"] == "communication_required_art34"
        assert "R-EX34-04" in r3.json()["exemption"]["triggered_rules"]

        # Bloques Sede AEPD (5) e INCIBE 24h (4) en JSON, MD y PDF
        nb_json = client.get("/api/v1/incidents/tickets/INC-EX-1/notification-blocks?format=json")
        assert nb_json.status_code == 200
        nb = nb_json.json()["data"]
        assert len(nb["aepd_72h"]) == 5
        assert len(nb["incibe_nis2_24h"]) == 4
        assert nb["requires_human_review"] is True

        nb_md = client.get("/api/v1/incidents/tickets/INC-EX-1/notification-blocks?format=md")
        assert nb_md.status_code == 200
        assert "Sede Electrónica AEPD" in nb_md.text
        assert "INCIBE-CERT" in nb_md.text

        nb_pdf = client.get("/api/v1/incidents/tickets/INC-EX-1/notification-blocks?format=pdf")
        assert nb_pdf.status_code == 200
        assert nb_pdf.content.startswith(b"%PDF-")

        # PDF del ticket actualizado con seccion Art. 34
        inc_pdf = client.get("/api/v1/incidents/tickets/INC-EX-1/export?format=pdf")
        assert inc_pdf.status_code == 200
        assert inc_pdf.content.startswith(b"%PDF-")

        # Ledger SHA-256 valido
        events = client.get("/api/v1/ledger/events?module=incidents").json()["data"]["events"]
        actions = {e["action"] for e in events}
        assert "incident.art34_exemption_evaluated" in actions
        assert "incident.art34_decision_recorded" in actions
        assert "incident.notification_blocks_exported" in actions
        assert client.get("/api/v1/ledger/verify").json()["data"]["status"] == "valid"
    finally:
        app.dependency_overrides.clear()
