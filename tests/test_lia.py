from pathlib import Path

from fastapi.testclient import TestClient

from backend.core.workspaces import WorkspaceManager, get_workspace_manager
from backend.main import app


def _make_client(tmp_path: Path) -> TestClient:
    manager = WorkspaceManager(base_dir=tmp_path / "workspaces")
    app.dependency_overrides[get_workspace_manager] = lambda: manager
    return TestClient(app)


def _create_li_rat(client: TestClient, act_id: str, special: bool = False) -> None:
    payload = {
        "id": act_id,
        "name": f"Tratamiento LI {act_id}",
        "department": "Marketing",
        "purpose_bases": [
            {
                "purpose": "Fidelizacion clientes",
                "legal_basis_code": "art_6_1_f",
                "legal_basis_detail": "Art. 6.1.f RGPD",
            }
        ],
        "has_special_categories": special,
        "special_category_basis": None,
        "data_subjects": ["Clientes"],
        "data_categories": ["Identificativos"],
        "retention_period": "2 anos",
        "last_reviewed_at": "2026-10-01",
    }
    assert client.post("/api/v1/rat/activities", json=payload).status_code == 200


def test_lia_rules_pdf_ledger_and_capa(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    try:
        client.post("/api/v1/workspaces", json={"name": "ws-lia", "template": "empty"})
        client.post("/api/v1/workspaces/ws-lia/activate")
        _create_li_rat(client, "RAT-LI-1")

        # Antes de hacer LIA debe disparar sugerencia CAPA y KPI
        sug0 = client.get("/api/v1/capa/suggested").json()["data"]
        assert any(
            s["reason_code"] == "LIA_MISSING_OR_FAILED" and s["source_entity_id"] == "RAT-LI-1"
            for s in sug0
        )

        # Fallo por alternativa menos intrusiva (R-LIA-01)
        fail = client.post(
            "/api/v1/rat/activities/RAT-LI-1/lia",
            json={
                "legitimate_interest_specific_and_real": True,
                "strictly_necessary": True,
                "less_intrusive_alternative_exists": True,
            },
        )
        assert fail.status_code == 201
        assert fail.json()["lia"]["outcome"] == "lia_failed_rely_on_other_basis"
        assert "R-LIA-01" in fail.json()["lia"]["triggered_rules"]

        # Agravante sin salvaguardas -> R-LIA-02
        fail2 = client.post(
            "/api/v1/rat/activities/RAT-LI-1/lia",
            json={
                "reasonable_expectation_by_subject": False,
                "clear_opt_out_mechanism": True,
                "additional_safeguards_applied": False,
            },
        )
        assert fail2.json()["lia"]["outcome"] == "lia_failed_rely_on_other_basis"
        assert "R-LIA-02" in fail2.json()["lia"]["triggered_rules"]

        # Agravante con salvaguardas + opt-out -> R-LIA-03
        ok_sg = client.post(
            "/api/v1/rat/activities/RAT-LI-1/lia",
            json={
                "reasonable_expectation_by_subject": False,
                "clear_opt_out_mechanism": True,
                "additional_safeguards_applied": True,
            },
        )
        lia_id = ok_sg.json()["lia"]["lia_id"]
        assert ok_sg.json()["lia"]["outcome"] == "lia_passed_with_safeguards"
        assert "R-LIA-03" in ok_sg.json()["lia"]["triggered_rules"]

        # Decision DPO + PDF
        dec = client.post(
            f"/api/v1/rat/activities/RAT-LI-1/lia/{lia_id}/decision",
            json={"dpo_decision": "approved", "dpo_rationale": "Conforme.", "decided_by": "DPO"},
        )
        assert dec.status_code == 200
        pdf = client.get(f"/api/v1/rat/activities/RAT-LI-1/lia/{lia_id}/export?format=pdf")
        assert pdf.status_code == 200
        assert pdf.content.startswith(b"%PDF-")

        # Superada limpia -> R-LIA-04
        ok_clean = client.post(
            "/api/v1/rat/activities/RAT-LI-1/lia",
            json={"reasonable_expectation_by_subject": True},
        )
        assert ok_clean.json()["lia"]["outcome"] == "lia_passed"
        assert "R-LIA-04" in ok_clean.json()["lia"]["triggered_rules"]

        # Ya no debe haber sugerencia LIA pendiente para RAT-LI-1
        sug_after = client.get("/api/v1/capa/suggested").json()["data"]
        assert not any(
            s["reason_code"] == "LIA_MISSING_OR_FAILED" and s["source_entity_id"] == "RAT-LI-1"
            for s in sug_after
        )

        # Ledger
        events = client.get("/api/v1/ledger/events?module=lia").json()["data"]["events"]
        assert any(e["action"] == "lia.created" for e in events)
        assert any(e["action"] == "lia.decision_recorded" for e in events)
    finally:
        app.dependency_overrides.clear()
