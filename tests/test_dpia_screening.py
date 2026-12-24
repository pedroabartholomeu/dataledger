from datetime import date
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from backend.core.workspaces import WorkspaceManager, get_workspace_manager
from backend.main import app
from backend.modules.rat_grc.dpia import DPIADecisionRequest, DPIAScreeningInput
from backend.modules.rat_grc.dpia_rules import evaluate_dpia_screening
from backend.modules.rat_grc.models import LegalBasisArt6, TreatmentActivity


def _make_rat(
    rat_id: str = "RAT-DPIA-1",
    has_special: bool = False,
    minors: bool = False,
    financial: bool = False,
    intl_transfer: bool = False,
) -> TreatmentActivity:
    return TreatmentActivity(
        id=rat_id,
        name=f"Tratamiento {rat_id}",
        department="Operaciones",
        purpose="Finalidad de prueba EIPD",
        legal_basis="Art. 6.1.b RGPD",
        special_category_basis="Art. 9.2.h RGPD" if has_special else None,
        data_categories=["Identificativos", "Salud"] if has_special else ["Identificativos"],
        has_special_categories=has_special,
        involves_minors=minors,
        involves_financial_data=financial,
        international_transfers=intl_transfer,
        transfer_destinations=["US"] if intl_transfer else [],
        transfer_mechanism="SCC 2021/914" if intl_transfer else None,
        retention_period="5 años",
        review_cycle_months=12,
        last_reviewed_at=date(2026, 9, 1),
    )


def test_r_dpia_03_zero_criteria_and_payroll_not_required():
    payroll = _make_rat("RAT-002", financial=True)
    res = evaluate_dpia_screening(payroll, DPIAScreeningInput())
    assert res.criteria_count == 0
    assert res.mandatory_aepd_trigger is False
    assert res.rule_triggered == "R-DPIA-03"
    assert res.outcome == "dpia_not_required"
    assert res.requires_human_review is True


def test_r_dpia_02_single_wp248_criterion_is_recommended():
    act = _make_rat("RAT-SINGLE")
    res = evaluate_dpia_screening(act, DPIAScreeningInput(innovative_tech_or_ai=True))
    assert res.criteria_count == 1
    assert res.mandatory_aepd_trigger is False
    assert res.rule_triggered == "R-DPIA-02"
    assert res.outcome == "dpia_recommended"
    assert any(c.code == "WP248-08" for c in res.matched_criteria)


def test_r_dpia_01_two_criteria_and_rat_inheritance():
    act = _make_rat("RAT-001", has_special=True, minors=True, intl_transfer=True)
    res = evaluate_dpia_screening(act, DPIAScreeningInput())
    codes = {c.code for c in res.matched_criteria}
    assert "WP248-04" in codes
    assert "WP248-07" in codes
    assert res.criteria_count == 2
    assert res.rule_triggered == "R-DPIA-01"
    assert res.outcome == "dpia_required"
    assert any("internacional" in sig.lower() for sig in res.inherited_rat_signals)


@pytest.mark.parametrize(
    ("rat_kwargs", "input_kwargs", "expected_aepd_code"),
    [
        (
            {},
            {"automated_decision_legal_effect": True, "evaluation_or_scoring": True},
            "AEPD-01",
        ),
        (
            {},
            {"biometric_or_genetic_identification": True, "large_scale": True},
            "AEPD-02",
        ),
        (
            {},
            {"geolocation_tracking": True, "systematic_monitoring": True},
            "AEPD-03",
        ),
        (
            {"has_special": True},
            {"large_scale": True},
            "AEPD-04",
        ),
    ],
)
def test_r_dpia_01_mandatory_aepd_triggers(rat_kwargs, input_kwargs, expected_aepd_code):
    act = _make_rat("RAT-AEPD", **rat_kwargs)
    res = evaluate_dpia_screening(act, DPIAScreeningInput(**input_kwargs))
    assert res.mandatory_aepd_trigger is True
    assert res.outcome == "dpia_required"
    assert res.rule_triggered == "R-DPIA-01"
    assert any(c.code == expected_aepd_code for c in res.matched_criteria)


def test_decision_request_requires_rationale_for_exemption():
    with pytest.raises(ValidationError):
        DPIADecisionRequest(dpo_decision="exempted_with_rationale", dpo_rationale="muy corto")
    valid = DPIADecisionRequest(
        dpo_decision="exempted_with_rationale",
        dpo_rationale="No existe gran escala ni perfilado automatizado en la operativa actual.",
        decided_by="DPO Interno",
    )
    assert valid.dpo_decision == "exempted_with_rationale"


@pytest.fixture
def dpia_client(tmp_path: Path):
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


def _rat_api_payload(rat_id: str, has_special: bool = True) -> dict:
    return {
        "id": rat_id,
        "name": f"Tratamiento {rat_id}",
        "department": "Dirección Médica",
        "controller_name": "Clínica Demo S.L.",
        "controller_contact": "privacidad@demo.invalid",
        "purpose_bases": [
            {"purpose": "Atención sanitaria", "legal_basis_code": LegalBasisArt6.CONTRACT.value}
        ],
        "data_subjects": ["Pacientes"],
        "data_categories": ["Identificativos", "Salud"] if has_special else ["Identificativos"],
        "has_special_categories": has_special,
        "special_category_basis": "Art. 9.2.h RGPD" if has_special else None,
        "review_cycle_months": 12,
        "last_reviewed_at": date(2026, 9, 1).isoformat(),
    }


def test_dpia_api_lifecycle_analytics_workspace_isolation_and_backup(dpia_client):
    client, _ = dpia_client
    assert client.post("/api/v1/rat/activities", json=_rat_api_payload("RAT-001")).status_code == 200

    # Missing activity -> 404
    assert client.post("/api/v1/rat/activities/NO-EXISTE/dpia-screening", json={}).status_code == 404

    # Create screening -> 201 (AEPD-04 mandatory trigger)
    created = client.post(
        "/api/v1/rat/activities/RAT-001/dpia-screening",
        json={"large_scale": True, "justification_notes": "Cribado inicial."},
    )
    assert created.status_code == 201
    screening = created.json()["screening"]
    screening_id = screening["screening_id"]
    assert screening["outcome"] == "dpia_required"
    assert screening["mandatory_aepd_trigger"] is True

    # Appears in list & audit
    acts = client.get("/api/v1/rat/activities").json()["data"]
    assert acts[0]["latest_dpia_screening"]["screening_id"] == screening_id

    audit = client.get("/api/v1/rat/activities/RAT-001/audit").json()["data"]
    assert len(audit["dpia_screenings"]) == 1

    # Analytics reflects required & pending
    an1 = client.get("/api/v1/dsar/analytics").json()["data"]
    assert an1["rat_dpia_required"] == 1
    assert an1["rat_dpia_pending_decisions"] == 1

    # Short exemption rationale -> 422
    bad_dec = client.post(
        f"/api/v1/rat/activities/RAT-001/dpia-screenings/{screening_id}/decision",
        json={"dpo_decision": "exempted_with_rationale", "dpo_rationale": "corto"},
    )
    assert bad_dec.status_code == 422

    # Valid exemption -> updates analytics counts
    ok_dec = client.post(
        f"/api/v1/rat/activities/RAT-001/dpia-screenings/{screening_id}/decision",
        json={
            "dpo_decision": "exempted_with_rationale",
            "dpo_rationale": "Tratamiento cubierto por EIPD sectorial previa vigente en 2026.",
            "decided_by": "DPO Interno",
        },
    )
    assert ok_dec.status_code == 200
    assert ok_dec.json()["screening"]["dpo_decision"] == "exempted_with_rationale"

    an2 = client.get("/api/v1/dsar/analytics").json()["data"]
    assert an2["rat_dpia_required"] == 0
    assert an2["rat_dpia_pending_decisions"] == 0

    # Workspace isolation
    assert client.post("/api/v1/workspaces", json={"name": "cliente-dpia"}).status_code == 201
    assert client.post("/api/v1/workspaces/cliente-dpia/activate").status_code == 200
    assert client.get("/api/v1/rat/activities").json()["data"] == []

    # Backup/restore preserves rat_dpia_screenings
    assert client.post("/api/v1/workspaces/demo/activate").status_code == 200
    bkp = client.get("/api/v1/workspaces/demo/backup")
    assert bkp.status_code == 200
    assert client.post("/api/v1/rat/activities/RAT-001/dpia-screening", json={}).status_code == 201
    assert len(client.get("/api/v1/rat/activities/RAT-001/dpia-screenings").json()["data"]) == 2

    restored = client.post(
        "/api/v1/workspaces/demo/restore",
        files={"file": ("demo.db", bkp.content, "application/x-sqlite3")},
    )
    assert restored.status_code == 200
    assert len(client.get("/api/v1/rat/activities/RAT-001/dpia-screenings").json()["data"]) == 1
