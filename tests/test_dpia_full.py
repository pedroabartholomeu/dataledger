from pathlib import Path

from fastapi.testclient import TestClient

from backend.core.workspaces import WorkspaceManager, get_workspace_manager
from backend.main import app


def _make_client(tmp_path: Path) -> TestClient:
    manager = WorkspaceManager(base_dir=tmp_path / "workspaces")
    app.dependency_overrides[get_workspace_manager] = lambda: manager
    return TestClient(app)


def _create_rat(client: TestClient, act_id: str, special: bool = True) -> None:
    payload = {
        "id": act_id,
        "name": f"Tratamiento {act_id}",
        "department": "Clinica",
        "purpose": "Gestion asistencial",
        "legal_basis": "Art. 6.1.b RGPD",
        "has_special_categories": special,
        "special_category_basis": "Art. 9.2.h RGPD" if special else None,
        "data_subjects": ["Pacientes"],
        "data_categories": ["Salud"] if special else ["Contacto"],
        "retention_period": "5 anos",
        "last_reviewed_at": "2026-10-01",
    }
    assert client.post("/api/v1/rat/activities", json=payload).status_code == 200


def test_dpia_full_art36_decision_pdf_ledger_and_capa(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    try:
        client.post("/api/v1/workspaces", json={"name": "ws-dpia-full", "template": "empty"})
        client.post("/api/v1/workspaces/ws-dpia-full/activate")
        _create_rat(client, "RAT-DF-1", special=True)

        # Riesgo critico sin mitigacion suficiente -> Art. 36 obligatorio
        res = client.post(
            "/api/v1/rat/activities/RAT-DF-1/dpia-full",
            json={
                "purpose_necessity_justified": False,
                "confidentiality": {"probability": 4, "impact": 4},
                "integrity": {"probability": 2, "impact": 2},
                "rights_freedoms": {"probability": 4, "impact": 3},
                "mitigation_controls": ["encryption_at_rest", "mfa_enforced", "pseudonymization"],
            },
        )
        assert res.status_code == 201
        assessment = res.json()["assessment"]
        assert assessment["inherent_score"] == 16
        assert assessment["inherent_level"] == "critical"
        assert assessment["mitigation_reduction"] == 1  # R-DPIA-FULL-02 limita reduccion
        assert assessment["residual_score"] == 15
        assert assessment["prior_consultation_art36_required"] is True
        assert "R-DPIA-FULL-02" in assessment["triggered_rules"]
        assert "R-DPIA-FULL-03" in assessment["triggered_rules"]
        assert "R-DPIA-FULL-04" in assessment["triggered_rules"]
        assert assessment["requires_human_review"] is True

        aid = assessment["assessment_id"]
        # Decision DPO
        dec = client.post(
            f"/api/v1/rat/activities/RAT-DF-1/dpia-full/{aid}/decision",
            json={
                "dpo_decision": "consultation_aepd_initiated",
                "dpo_rationale": "Se inicia consulta previa Art. 36.",
                "decided_by": "DPO",
            },
        )
        assert dec.status_code == 200
        assert dec.json()["assessment"]["dpo_decision"] == "consultation_aepd_initiated"

        # Exportacion PDF
        pdf = client.get(f"/api/v1/rat/activities/RAT-DF-1/dpia-full/{aid}/export?format=pdf")
        assert pdf.status_code == 200
        assert pdf.content.startswith(b"%PDF-")

        # Sugerencia CAPA y KPI
        sug = client.get("/api/v1/capa/suggested").json()["data"]
        assert any(s["reason_code"] == "DPIA_ART36_CONSULTATION" for s in sug)
        kpis = client.get("/api/v1/dsar/analytics").json()["data"]
        assert kpis["rat_dpia_art36_required"] >= 1

        # Sellado en Libro Mayor SHA-256
        events = client.get("/api/v1/ledger/events?module=dpia").json()["data"]["events"]
        actions = [e["action"] for e in events]
        assert "dpia_full.created" in actions
        assert "dpia_full.decision_recorded" in actions
        assert client.get("/api/v1/ledger/verify").json()["data"]["status"] == "valid"

        # Evaluacion mitigada -> Art. 36 no requerido
        res_ok = client.post(
            "/api/v1/rat/activities/RAT-DF-1/dpia-full",
            json={
                "confidentiality": {"probability": 2, "impact": 2},
                "integrity": {"probability": 2, "impact": 2},
                "rights_freedoms": {"probability": 2, "impact": 2},
                "mitigation_controls": ["encryption_at_rest", "mfa_enforced"],
            },
        )
        assert res_ok.status_code == 201
        assert res_ok.json()["assessment"]["prior_consultation_art36_required"] is False
    finally:
        app.dependency_overrides.clear()
