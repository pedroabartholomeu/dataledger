from pathlib import Path

from fastapi.testclient import TestClient

from backend.core.workspaces import WorkspaceManager, get_workspace_manager
from backend.main import app
from backend.modules.privacy_gate.models import PrivacyGateInput
from backend.modules.privacy_gate.rules import evaluate_privacy_gate


def _make_client(tmp_path: Path) -> TestClient:
    manager = WorkspaceManager(base_dir=tmp_path / "ws")
    app.dependency_overrides[get_workspace_manager] = lambda: manager
    return TestClient(app)


def test_rules_fast_track_when_no_personal_data():
    verdict, obs, rules = evaluate_privacy_gate(
        PrivacyGateInput(
            project_name="Panel de métricas agregadas",
            business_area="Operaciones",
            processes_personal_data=False,
        )
    )
    assert verdict == "fast_track_low_risk"
    assert obs == []
    assert rules == ["R-PG-01"]


def test_rules_conditional_for_eea_vendor_without_blockers():
    verdict, obs, rules = evaluate_privacy_gate(
        PrivacyGateInput(
            project_name="Gestión de proveedores EU",
            business_area="Compras",
            processes_personal_data=True,
            legal_basis_candidate="contract",
            uses_external_vendor_or_saas=True,
            vendor_name_candidate="Proveedor EU S.L.",
            vendor_country_code="DE",
        )
    )
    assert verdict == "conditional_approval_controls_required"
    codes = {o.code for o in obs}
    assert {"rat_registration", "layered_notice_art11", "toms_art32_review", "dpa_art28"} <= codes
    assert "tia_schrems_ii" not in codes
    assert "R-PG-02" in rules and "R-PG-03" in rules


def test_rules_hold_for_us_ai_legitimate_interest_and_critical_service():
    verdict, obs, rules = evaluate_privacy_gate(
        PrivacyGateInput(
            project_name="Chatbot IA CRM US",
            business_area="Soporte",
            processes_personal_data=True,
            involves_special_categories_or_minors=True,
            legal_basis_candidate="legitimate_interest",
            uses_external_vendor_or_saas=True,
            vendor_country_code="US",
            uses_ai_or_automated_decisions=True,
            long_term_data_retention=True,
            handles_critical_operational_service=True,
        )
    )
    assert verdict == "hold_mandatory_assessments_before_launch"
    codes = {o.code for o in obs}
    assert {
        "tia_schrems_ii",
        "dpia_screening_and_full",
        "lia_art6_1_f",
        "ai_act_classification",
        "retention_art32_schedule",
    } <= codes
    toms = next(o for o in obs if o.code == "toms_art32_review")
    assert toms.blocking is True
    assert {"R-PG-02", "R-PG-03", "R-PG-04", "R-PG-05", "R-PG-06", "R-PG-07"} <= set(rules)


def test_api_lifecycle_idempotent_provision_pdf_and_workspace_isolation(tmp_path: Path):
    client = _make_client(tmp_path)
    try:
        res = client.post(
            "/api/v1/privacy-gate/assessments",
            json={
                "project_name": "Asistente IA Soporte",
                "business_area": "Atención",
                "summary": "Triaje de tickets con CRM externo",
                "processes_personal_data": True,
                "legal_basis_candidate": "legitimate_interest",
                "uses_external_vendor_or_saas": True,
                "vendor_name_candidate": "CloudUS Corp",
                "vendor_country_code": "US",
                "uses_ai_or_automated_decisions": True,
                "long_term_data_retention": True,
            },
        )
        assert res.status_code == 201
        created = res.json()["data"]
        gate_id = created["gate_id"]
        assert gate_id == "PG-001"
        assert created["gate_verdict"] == "hold_mandatory_assessments_before_launch"

        # Provisión en 1 clic
        prov1 = client.post(f"/api/v1/privacy-gate/assessments/{gate_id}/provision")
        assert prov1.status_code == 200
        p1 = prov1.json()["data"]
        assert p1["already_provisioned"] is False
        assert p1["rat_activity_id"].startswith("RAT-PG-")
        assert p1["vendor_id"].startswith("VND-PG-")
        assert p1["retention_activity_id"] == p1["rat_activity_id"]
        assert len(p1["capa_ids"]) >= 3

        # Idempotencia en segunda llamada
        prov2 = client.post(f"/api/v1/privacy-gate/assessments/{gate_id}/provision")
        assert prov2.status_code == 200
        p2 = prov2.json()["data"]
        assert p2["already_provisioned"] is True
        assert p2["rat_activity_id"] == p1["rat_activity_id"]
        assert p2["capa_ids"] == p1["capa_ids"]

        # Decisión DPO
        dec = client.post(
            f"/api/v1/privacy-gate/assessments/{gate_id}/decision",
            json={
                "decision": "blocked_pending_remediation",
                "rationale": "Falta TIA Schrems II y clasificación EU AI Act.",
                "actor": "dpo",
            },
        )
        assert dec.status_code == 200
        assert dec.json()["data"]["dpo_decision"] == "blocked_pending_remediation"

        # Exportación PDF
        pdf = client.get(f"/api/v1/privacy-gate/assessments/{gate_id}/export?format=pdf")
        assert pdf.status_code == 200
        assert pdf.headers["content-type"] == "application/pdf"
        assert pdf.content.startswith(b"%PDF-")

        # Sellado en Libro Mayor SHA-256
        ledger = client.get("/api/v1/ledger/events?module=privacy_gate")
        assert ledger.status_code == 200
        actions = {e["action"] for e in ledger.json()["data"]["events"]}
        assert {
            "privacy_gate.evaluated",
            "privacy_gate.provisioned",
            "privacy_gate.decision_recorded",
        } <= actions

        # Aislamiento en otro workspace
        ws2 = client.post("/api/v1/workspaces", json={"name": "cliente-pg", "template": "empty"})
        assert ws2.status_code == 201
        assert client.post("/api/v1/workspaces/cliente-pg/activate").status_code == 200
        empty_list = client.get("/api/v1/privacy-gate/assessments")
        assert empty_list.status_code == 200
        assert empty_list.json()["data"]["total"] == 0
    finally:
        app.dependency_overrides.clear()
