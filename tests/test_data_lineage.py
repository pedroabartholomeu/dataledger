from datetime import date

import pytest
from fastapi.testclient import TestClient

from backend.core.workspaces import WorkspaceManager, get_workspace_manager
from backend.main import app
from backend.modules.lineage.builder import LINEAGE_RULES_VERSION, build_data_lineage_graph
from backend.modules.rat_grc.ai_act import AIActAssessmentInput
from backend.modules.rat_grc.ai_act_rules import evaluate_ai_act_assessment
from backend.modules.rat_grc.dpia import DPIAScreeningInput
from backend.modules.rat_grc.dpia_rules import evaluate_dpia_screening
from backend.modules.rat_grc.models import LegalBasisArt6, PurposeLegalBasis, TreatmentActivity
from backend.modules.vendors.models import Art28Checklist, SubprocessorItem, VendorProcessor
from backend.modules.vendors.tia import TIAAssessmentInput
from backend.modules.vendors.tia_rules import evaluate_vendor_tia


def _make_rat(rat_id: str, name: str, *, special: bool = False) -> TreatmentActivity:
    return TreatmentActivity(
        id=rat_id,
        name=name,
        department="Operaciones",
        purpose_bases=[
            PurposeLegalBasis(
                purpose="Finalidad de prueba de linaje determinista",
                legal_basis_code=LegalBasisArt6.CONTRACT,
            )
        ],
        data_categories=["datos identificativos"],
        has_special_categories=special,
        retention_period="12 meses",
        last_reviewed_at=date(2026, 10, 1),
    )


def _make_vendor(
    vendor_id: str,
    name: str,
    country: str,
    *,
    locations: list[str] | None = None,
    linked_rat_ids: list[str] | None = None,
    dpa_status: str = "signed",
    subprocessors: list[SubprocessorItem] | None = None,
    international_transfer: bool = False,
) -> VendorProcessor:
    return VendorProcessor(
        id=vendor_id,
        name=name,
        service_category="SaaS",
        country=country,
        processing_locations=locations or [country],
        linked_rat_ids=linked_rat_ids or [],
        dpa_status=dpa_status,  # type: ignore[arg-type]
        dpa_signed_at=date(2026, 2, 1) if dpa_status == "signed" else None,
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


def test_build_data_lineage_graph_columns_tiers_and_risk_propagation():
    rat_1 = _make_rat("RAT-001", "Historiales", special=True)
    rat_2 = _make_rat("RAT-002", "Marketing")
    rat_orphan = _make_rat("RAT-003", "Sin Proveedor")

    dpia_1 = evaluate_dpia_screening(rat_1, DPIAScreeningInput(large_scale=True))
    ai_1 = evaluate_ai_act_assessment(
        rat_1,
        AIActAssessmentInput(
            uses_ai_system=True,
            ai_system_name="Triaje IA",
            is_public_authority_or_public_service=True,
            high_risk_domain="essential_services_credit_insurance",
            profiling_natural_persons=True,
        ),
        latest_dpia=dpia_1,
    )

    vnd_eu = _make_vendor(
        "VND-001",
        "CloudEU",
        "IE",
        locations=["IE", "CH"],
        linked_rat_ids=["RAT-001"],
        subprocessors=[SubprocessorItem(name="BackupDE", country="DE", purpose="Backup")],
    )
    vnd_us_bad = _make_vendor(
        "VND-002",
        "MailUS",
        "US",
        locations=["US"],
        linked_rat_ids=["RAT-002"],
        dpa_status="missing",
        subprocessors=[SubprocessorItem(name="SupportIN", country="IN", purpose="Soporte")],
        international_transfer=True,
    )
    tia_blocked = evaluate_vendor_tia(
        vnd_us_bad,
        [rat_2],
        TIAAssessmentInput(transfer_mechanism="none", government_access_risk="high"),
    )

    graph = build_data_lineage_graph(
        activities=[rat_1, rat_2, rat_orphan],
        vendors=[vnd_eu, vnd_us_bad],
        dpia_by_activity={"RAT-001": dpia_1},
        ai_act_by_activity={"RAT-001": ai_1},
        tia_by_vendor={"VND-002": tia_blocked},
        reference_date=date(2026, 12, 1),
    )

    assert graph.rules_version == LINEAGE_RULES_VERSION
    assert graph.requires_human_review is True
    assert graph.summary.rat_count == 3
    assert graph.summary.vendor_count == 2
    assert graph.summary.subprocessor_count == 2
    assert graph.summary.country_count == 5  # CH, DE, IE, IN, US

    by_id = {n.id: n for n in graph.nodes}
    assert by_id["RAT-001"].column == 1
    assert by_id["RAT-003"].column == 1
    assert by_id["VND-001"].column == 2
    assert by_id["SUB-VND-002-01"].column == 3
    assert by_id["COUNTRY-IE"].metadata["tier"] == "eea"
    assert by_id["COUNTRY-DE"].metadata["tier"] == "eea"
    assert by_id["COUNTRY-CH"].metadata["tier"] == "adequate_or_dpf"
    assert by_id["COUNTRY-US"].metadata["tier"] == "non_adequate_third_country"
    assert by_id["COUNTRY-IN"].metadata["tier"] == "non_adequate_third_country"

    assert by_id["VND-002"].risk_level == "critical"
    rat2_to_vnd2 = [e for e in graph.edges if e.source == "RAT-002" and e.target == "VND-002"]
    assert len(rat2_to_vnd2) == 1
    assert rat2_to_vnd2[0].risk_level == "critical"

    sub_in_edge = [
        e for e in graph.edges if e.source == "SUB-VND-002-01" and e.target == "COUNTRY-IN"
    ]
    assert len(sub_in_edge) == 1
    assert sub_in_edge[0].is_international_transfer is True


def test_us_classified_adequate_only_when_all_vendors_have_dpf():
    vnd_us_dpf = _make_vendor("VND-DPF", "SafeUS", "US", international_transfer=True)
    tia_dpf = evaluate_vendor_tia(
        vnd_us_dpf,
        [],
        TIAAssessmentInput(transfer_mechanism="eu_us_dpf", eu_us_dpf_certified=True),
    )

    graph = build_data_lineage_graph(
        activities=[],
        vendors=[vnd_us_dpf],
        dpia_by_activity={},
        ai_act_by_activity={},
        tia_by_vendor={"VND-DPF": tia_dpf},
    )
    by_id = {n.id: n for n in graph.nodes}
    assert by_id["COUNTRY-US"].metadata["tier"] == "adequate_or_dpf"


@pytest.fixture()
def lineage_client(tmp_path):
    manager = WorkspaceManager(base_dir=tmp_path / "workspaces")
    app.dependency_overrides[get_workspace_manager] = lambda: manager
    try:
        with TestClient(app) as client:
            yield client
    finally:
        app.dependency_overrides.clear()


def test_lineage_api_and_workspace_isolation(lineage_client):
    client = lineage_client

    rat = _make_rat("RAT-LIN-1", "Tratamiento Linaje")
    assert client.post("/api/v1/rat/activities", json=rat.model_dump(mode="json")).status_code == 200
    vnd = _make_vendor(
        "VND-LIN-1",
        "Vendor Linaje",
        "ES",
        linked_rat_ids=["RAT-LIN-1"],
    )
    assert (
        client.post("/api/v1/vendors/processors", json=vnd.model_dump(mode="json")).status_code
        == 201
    )

    res = client.get("/api/v1/lineage/graph")
    assert res.status_code == 200
    payload = res.json()
    assert payload["module"] == "lineage"
    assert payload["deterministic_engine"] is True
    data = payload["data"]
    assert data["summary"]["rat_count"] >= 1
    assert data["summary"]["vendor_count"] >= 1
    assert any(n["id"] == "RAT-LIN-1" for n in data["nodes"])
    assert any(n["id"] == "VND-LIN-1" for n in data["nodes"])

    # Aislamiento en workspace vacío
    assert client.post("/api/v1/workspaces", json={"name": "cliente-vacio"}).status_code == 201
    assert client.post("/api/v1/workspaces/cliente-vacio/activate").status_code == 200
    empty_data = client.get("/api/v1/lineage/graph").json()["data"]
    assert empty_data["summary"]["rat_count"] == 0
    assert empty_data["summary"]["vendor_count"] == 0
    assert empty_data["nodes"] == []
    assert empty_data["edges"] == []
