from datetime import date

import pytest
from fastapi.testclient import TestClient

from backend.core.workspaces import WorkspaceManager, get_workspace_manager
from backend.main import app
from backend.modules.rat_grc.models import LegalBasisArt6, PurposeLegalBasis, TreatmentActivity
from backend.modules.vendors.models import Art28Checklist, SubprocessorItem, VendorProcessor
from backend.modules.vendors.tia import (
    ADEQUACY_COUNTRY_CODES,
    SupplementaryContractualMeasures,
    SupplementaryTechnicalMeasures,
    TIAAssessmentInput,
)
from backend.modules.vendors.tia_rules import TIA_RULES_VERSION, evaluate_vendor_tia


def _make_rat(
    rat_id: str,
    *,
    special: bool = False,
    minors: bool = False,
) -> TreatmentActivity:
    return TreatmentActivity(
        id=rat_id,
        name=f"Tratamiento {rat_id}",
        department="Operaciones",
        purpose_bases=[
            PurposeLegalBasis(
                purpose="Finalidad de prueba determinista para evaluación TIA",
                legal_basis_code=LegalBasisArt6.CONTRACT,
            )
        ],
        data_categories=["datos identificativos"],
        has_special_categories=special,
        involves_minors=minors,
        retention_period="12 meses",
        last_reviewed_at=date(2026, 10, 1),
    )


def _make_vendor(
    vendor_id: str,
    country: str = "ES",
    *,
    locations: list[str] | None = None,
    subprocessors: list[SubprocessorItem] | None = None,
    linked_rat_ids: list[str] | None = None,
    international_transfer: bool = False,
) -> VendorProcessor:
    return VendorProcessor(
        id=vendor_id,
        name=f"Proveedor {vendor_id}",
        service_category="Cloud SaaS",
        country=country,
        processing_locations=locations or [country],
        linked_rat_ids=linked_rat_ids or [],
        dpa_status="signed",
        dpa_signed_at=date(2026, 1, 10),
        last_assessed_at=date(2026, 10, 1),
        subprocessors=subprocessors or [],
        art28_clauses_checklist=Art28Checklist(
            documented_instructions=True,
            confidentiality_commitment=True,
            security_art32=True,
            subprocessor_authorization=True,
            dsar_and_breach_assistance=True,
            breach_notification_hours=24,
            deletion_or_return_on_exit=True,
            audit_rights=True,
        ),
        international_transfer=international_transfer,
    )


def test_r_tia_01_eea_only_and_adequacy_countries():
    assert len(ADEQUACY_COUNTRY_CODES) == 14
    assert "US" not in ADEQUACY_COUNTRY_CODES

    eea_vendor = _make_vendor("V-EEA", "IE", locations=["IE", "ES", "DE"])
    eea_res = evaluate_vendor_tia(eea_vendor, [], TIAAssessmentInput())
    assert eea_res.outcome == "transfer_allowed_adequate"
    assert eea_res.triggered_rules == ["R-TIA-01"]
    assert eea_res.non_eea_countries == []
    assert eea_res.rules_version == TIA_RULES_VERSION
    assert eea_res.requires_human_review is True

    for code in ("CH", "JP", "GB"):
        vendor = _make_vendor(f"V-{code}", code, international_transfer=True)
        res = evaluate_vendor_tia(
            vendor,
            [],
            TIAAssessmentInput(transfer_mechanism="adequacy_art_45"),
        )
        assert res.outcome == "transfer_allowed_adequate"
        assert res.triggered_rules == ["R-TIA-01"]
        assert res.adequate_countries == [code]
        assert res.non_adequate_countries == []


def test_r_tia_01_us_allowed_only_with_dpf_certification():
    vendor = _make_vendor("V-US", "US", international_transfer=True)

    certified = evaluate_vendor_tia(
        vendor,
        [],
        TIAAssessmentInput(transfer_mechanism="eu_us_dpf", eu_us_dpf_certified=True),
    )
    assert certified.outcome == "transfer_allowed_adequate"
    assert certified.triggered_rules == ["R-TIA-01"]
    assert certified.adequate_countries == ["US"]

    uncertified = evaluate_vendor_tia(
        vendor,
        [],
        TIAAssessmentInput(transfer_mechanism="eu_us_dpf", eu_us_dpf_certified=False),
    )
    assert uncertified.outcome == "transfer_blocked_unmitigated"
    assert uncertified.triggered_rules == ["R-TIA-02"]
    assert uncertified.non_adequate_countries == ["US"]


def test_r_tia_02_blocked_without_mechanism_or_invalid_adequacy():
    us_vendor = _make_vendor("V-NONE", "US", international_transfer=True)
    res_none = evaluate_vendor_tia(
        us_vendor,
        [],
        TIAAssessmentInput(transfer_mechanism="none", government_access_risk="high"),
    )
    assert res_none.outcome == "transfer_blocked_unmitigated"
    assert res_none.triggered_rules == ["R-TIA-02"]

    sub_in = _make_vendor(
        "V-SUB-IN",
        "US",
        subprocessors=[SubprocessorItem(name="Ops India", country="IN", purpose="Soporte")],
        international_transfer=True,
    )
    res_sub = evaluate_vendor_tia(
        sub_in,
        [],
        TIAAssessmentInput(transfer_mechanism="adequacy_art_45", eu_us_dpf_certified=True),
    )
    assert res_sub.outcome == "transfer_blocked_unmitigated"
    assert res_sub.triggered_rules == ["R-TIA-02"]
    assert res_sub.non_eea_countries == ["IN", "US"]
    assert res_sub.adequate_countries == ["US"]
    assert res_sub.non_adequate_countries == ["IN"]


def test_r_tia_03_high_risk_sensitive_rat_missing_contractual_and_derogation():
    vendor_high = _make_vendor("V-HIGH", "US", international_transfer=True)
    res_high = evaluate_vendor_tia(
        vendor_high,
        [],
        TIAAssessmentInput(
            transfer_mechanism="scc_art_46",
            government_access_risk="high",
            supplementary_technical_measures=SupplementaryTechnicalMeasures(
                split_processing=True
            ),
            supplementary_contractual_measures=SupplementaryContractualMeasures(
                transparency_report_commitment=True
            ),
        ),
    )
    assert res_high.outcome == "transfer_high_risk_action_required"
    assert res_high.triggered_rules == ["R-TIA-03"]

    rat_art9 = _make_rat("RAT-001", special=True)
    vendor_art9 = _make_vendor(
        "V-ART9",
        "US",
        linked_rat_ids=["RAT-001"],
        international_transfer=True,
    )
    res_art9 = evaluate_vendor_tia(
        vendor_art9,
        [rat_art9],
        TIAAssessmentInput(
            transfer_mechanism="scc_art_46",
            government_access_risk="low",
            supplementary_technical_measures=SupplementaryTechnicalMeasures(
                split_processing=True
            ),
            supplementary_contractual_measures=SupplementaryContractualMeasures(
                challenge_unlawful_requests=True
            ),
        ),
    )
    assert res_art9.outcome == "transfer_high_risk_action_required"
    assert res_art9.inherited_sensitive_rat_ids == ["RAT-001"]

    res_no_contract = evaluate_vendor_tia(
        vendor_high,
        [],
        TIAAssessmentInput(
            transfer_mechanism="scc_art_46",
            government_access_risk="low",
            supplementary_technical_measures=SupplementaryTechnicalMeasures(
                e2e_encryption_eu_keys=True
            ),
        ),
    )
    assert res_no_contract.outcome == "transfer_high_risk_action_required"

    res_derogation = evaluate_vendor_tia(
        vendor_high,
        [],
        TIAAssessmentInput(
            transfer_mechanism="derogation_art_49",
            government_access_risk="low",
            supplementary_technical_measures=SupplementaryTechnicalMeasures(
                e2e_encryption_eu_keys=True
            ),
            supplementary_contractual_measures=SupplementaryContractualMeasures(
                notify_subject_if_permitted=True
            ),
        ),
    )
    assert res_derogation.outcome == "transfer_high_risk_action_required"
    assert res_derogation.triggered_rules == ["R-TIA-03"]


def test_r_tia_04_allowed_with_sufficient_technical_and_contractual_measures():
    rat_minors = _make_rat("RAT-009", minors=True)
    vendor = _make_vendor(
        "V-OK",
        "US",
        linked_rat_ids=["RAT-009"],
        international_transfer=True,
    )

    res_e2e = evaluate_vendor_tia(
        vendor,
        [rat_minors],
        TIAAssessmentInput(
            transfer_mechanism="scc_art_46",
            government_access_risk="high",
            supplementary_technical_measures=SupplementaryTechnicalMeasures(
                e2e_encryption_eu_keys=True
            ),
            supplementary_contractual_measures=SupplementaryContractualMeasures(
                challenge_unlawful_requests=True
            ),
        ),
    )
    assert res_e2e.outcome == "transfer_allowed_with_measures"
    assert res_e2e.triggered_rules == ["R-TIA-04"]

    res_pseudo = evaluate_vendor_tia(
        vendor,
        [rat_minors],
        TIAAssessmentInput(
            transfer_mechanism="bcr_art_47",
            government_access_risk="high",
            supplementary_technical_measures=SupplementaryTechnicalMeasures(
                pseudonymization_pre_transfer=True
            ),
            supplementary_contractual_measures=SupplementaryContractualMeasures(
                transparency_report_commitment=True
            ),
        ),
    )
    assert res_pseudo.outcome == "transfer_allowed_with_measures"
    assert res_pseudo.triggered_rules == ["R-TIA-04"]

    vendor_non_sens = _make_vendor("V-LOW", "US", international_transfer=True)
    res_split = evaluate_vendor_tia(
        vendor_non_sens,
        [],
        TIAAssessmentInput(
            transfer_mechanism="scc_art_46",
            government_access_risk="medium",
            supplementary_technical_measures=SupplementaryTechnicalMeasures(
                split_processing=True
            ),
            supplementary_contractual_measures=SupplementaryContractualMeasures(
                notify_subject_if_permitted=True
            ),
        ),
    )
    assert res_split.outcome == "transfer_allowed_with_measures"
    assert res_split.triggered_rules == ["R-TIA-04"]


@pytest.fixture()
def tia_client(tmp_path):
    manager = WorkspaceManager(base_dir=tmp_path / "workspaces")
    app.dependency_overrides[get_workspace_manager] = lambda: manager
    try:
        with TestClient(app) as client:
            yield client, manager
    finally:
        app.dependency_overrides.clear()


def test_tia_api_workflow_isolation_backup_analytics_and_pdf(tia_client):
    client, _manager = tia_client

    rat = _make_rat("RAT-001", special=True)
    assert client.post("/api/v1/rat/activities", json=rat.model_dump(mode="json")).status_code == 200

    vendor_us = _make_vendor(
        "VND-US-1",
        "US",
        linked_rat_ids=["RAT-001"],
        international_transfer=True,
    )
    assert (
        client.post("/api/v1/vendors/processors", json=vendor_us.model_dump(mode="json")).status_code
        == 201
    )

    vendor_hr = _make_vendor("VND-US-2", "US", international_transfer=True)
    assert (
        client.post("/api/v1/vendors/processors", json=vendor_hr.model_dump(mode="json")).status_code
        == 201
    )

    # Evaluación bloqueada (R-TIA-02)
    r_block = client.post(
        "/api/v1/vendors/processors/VND-US-1/tia",
        json={
            "transfer_mechanism": "none",
            "eu_us_dpf_certified": False,
            "government_access_risk": "high",
            "notes": "Sin salvaguardas válidas",
        },
    )
    assert r_block.status_code == 201
    tia_blocked_id = r_block.json()["tia"]["tia_id"]
    assert r_block.json()["tia"]["outcome"] == "transfer_blocked_unmitigated"

    # Evaluación de alto riesgo (R-TIA-03)
    r_hr = client.post(
        "/api/v1/vendors/processors/VND-US-2/tia",
        json={
            "transfer_mechanism": "scc_art_46",
            "government_access_risk": "high",
            "supplementary_technical_measures": {"split_processing": True},
            "supplementary_contractual_measures": {"transparency_report_commitment": True},
        },
    )
    assert r_hr.status_code == 201
    assert r_hr.json()["tia"]["outcome"] == "transfer_high_risk_action_required"

    # Validación 422 si la motivación es corta
    bad_dec = client.post(
        f"/api/v1/vendors/processors/VND-US-1/tias/{tia_blocked_id}/decision",
        json={"dpo_decision": "suspended", "dpo_rationale": "Corta"},
    )
    assert bad_dec.status_code == 422

    # Decisión válida
    ok_dec = client.post(
        f"/api/v1/vendors/processors/VND-US-1/tias/{tia_blocked_id}/decision",
        json={
            "dpo_decision": "suspended",
            "dpo_rationale": "Transferencia suspendida hasta firma de SCC y cifrado E2E en UE.",
            "decided_by": "DPO Corporativo",
        },
    )
    assert ok_dec.status_code == 200
    assert ok_dec.json()["tia"]["dpo_decision"] == "suspended"

    # 404 para vendor o TIA inexistentes
    assert client.get("/api/v1/vendors/processors/NO-EXISTE/tias").status_code == 404
    assert (
        client.post(
            "/api/v1/vendors/processors/VND-US-1/tias/NO-EXISTE/decision",
            json={
                "dpo_decision": "suspended",
                "dpo_rationale": "Motivación válida suficiente para prueba.",
            },
        ).status_code
        == 404
    )

    # Listado y auditoría incluyen latest_tia y tia_assessments
    list_data = client.get("/api/v1/vendors/processors").json()["data"]
    by_id = {item["vendor"]["id"]: item for item in list_data}
    assert by_id["VND-US-1"]["latest_tia"]["tia_id"] == tia_blocked_id

    audit_data = client.get("/api/v1/vendors/processors/VND-US-1/audit").json()["data"]
    assert len(audit_data["tia_assessments"]) == 1

    # Analítica y PDF
    analytics = client.get("/api/v1/dsar/analytics").json()["data"]
    assert analytics["vendors_tia_blocked"] == 1
    assert analytics["vendors_tia_high_risk"] == 1

    vnd_pdf = client.get("/api/v1/vendors/export?format=pdf")
    assert vnd_pdf.status_code == 200
    assert vnd_pdf.headers["content-type"].startswith("application/pdf")
    assert vnd_pdf.content.startswith(b"%PDF-")

    exec_pdf = client.get("/api/v1/dsar/analytics/export?format=pdf")
    assert exec_pdf.status_code == 200
    assert exec_pdf.headers["content-type"].startswith("application/pdf")
    assert exec_pdf.content.startswith(b"%PDF-")

    # Backup + aislamiento de workspace
    backup = client.get("/api/v1/workspaces/demo/backup")
    assert backup.status_code == 200
    assert client.post("/api/v1/workspaces", json={"name": "cliente-tia"}).status_code == 201
    assert client.post("/api/v1/workspaces/cliente-tia/activate").status_code == 200
    assert client.get("/api/v1/vendors/processors").json()["data"] == []

    restore = client.post(
        "/api/v1/workspaces/cliente-tia/restore",
        files={"file": ("demo.db", backup.content, "application/octet-stream")},
    )
    assert restore.status_code == 200
    restored_tias = client.get("/api/v1/vendors/processors/VND-US-1/tias").json()["data"]
    assert len(restored_tias) == 1
    assert restored_tias[0]["tia_id"] == tia_blocked_id
