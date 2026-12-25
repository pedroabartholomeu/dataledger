from datetime import date

import pytest
from fastapi.testclient import TestClient

from backend.core.workspaces import WorkspaceManager, get_workspace_manager
from backend.main import app
from backend.modules.rat_grc.ai_act import AIActAssessmentInput
from backend.modules.rat_grc.ai_act_rules import AI_ACT_RULES_VERSION, evaluate_ai_act_assessment
from backend.modules.rat_grc.dpia import DPIAScreeningInput
from backend.modules.rat_grc.dpia_rules import evaluate_dpia_screening
from backend.modules.rat_grc.models import LegalBasisArt6, PurposeLegalBasis, TreatmentActivity


def _make_rat(rat_id: str, *, special: bool = False, minors: bool = False) -> TreatmentActivity:
    return TreatmentActivity(
        id=rat_id,
        name=f"Tratamiento {rat_id}",
        department="Operaciones",
        purpose_bases=[
            PurposeLegalBasis(
                purpose="Finalidad de prueba determinista EU AI Act",
                legal_basis_code=LegalBasisArt6.CONTRACT,
            )
        ],
        data_categories=["datos identificativos"],
        has_special_categories=special,
        involves_minors=minors,
        retention_period="12 meses",
        last_reviewed_at=date(2026, 10, 1),
    )


def test_r_aia_01_not_applicable_when_no_ai():
    act = _make_rat("RAT-NO-AI")
    res = evaluate_ai_act_assessment(act, AIActAssessmentInput(uses_ai_system=False))
    assert res.risk_tier == "not_applicable"
    assert res.triggered_rules == ["R-AIA-01"]
    assert res.fria_required is False
    assert res.dpia_linkage_warning is False
    assert res.obligations_checklist == []
    assert res.rules_version == AI_ACT_RULES_VERSION
    assert res.requires_human_review is True


@pytest.mark.parametrize(
    "flag",
    [
        "subliminal_or_manipulative_harm",
        "exploits_vulnerability",
        "social_scoring",
        "biometric_categorization_sensitive",
        "emotion_recognition_workplace_education",
        "untargeted_facial_scraping",
    ],
)
def test_r_aia_02_art5_prohibited_practices(flag: str):
    act = _make_rat("RAT-PROH")
    res = evaluate_ai_act_assessment(
        act,
        AIActAssessmentInput(
            uses_ai_system=True,
            ai_system_name="Sistema Prohibido",
            **{flag: True},
        ),
    )
    assert res.risk_tier == "prohibited"
    assert res.triggered_rules == ["R-AIA-02"]
    assert res.obligations_checklist
    assert res.requires_human_review is True


def test_r_aia_03_high_risk_art6_3_exception_and_fria_art27():
    act = _make_rat("RAT-HR", special=True)

    # Alto riesgo privado RRHH -> sin FRIA
    res_hr = evaluate_ai_act_assessment(
        act,
        AIActAssessmentInput(
            uses_ai_system=True,
            ai_system_name="FiltroCV IA",
            high_risk_domain="employment_hr_recruitment",
            is_public_authority_or_public_service=False,
        ),
    )
    assert res_hr.risk_tier == "high_risk"
    assert res_hr.fria_required is False
    assert "R-AIA-03" in res_hr.triggered_rules
    assert res_hr.dpia_linkage_warning is True
    assert "R-AIA-05" in res_hr.triggered_rules

    # Excepción Art. 6.3 bloqueada cuando hay perfilado
    res_overridden = evaluate_ai_act_assessment(
        act,
        AIActAssessmentInput(
            uses_ai_system=True,
            ai_system_name="Scoring Crédito",
            high_risk_domain="essential_services_credit_insurance",
            art6_3_exception_claimed=True,
            profiling_natural_persons=True,
        ),
    )
    assert res_overridden.risk_tier == "high_risk"
    assert res_overridden.art6_3_exception_overridden is True
    assert res_overridden.fria_required is True

    # Entidad pública -> dispara FRIA Art. 27
    res_public = evaluate_ai_act_assessment(
        act,
        AIActAssessmentInput(
            uses_ai_system=True,
            ai_system_name="Triaje Público",
            high_risk_domain="education_vocational",
            is_public_authority_or_public_service=True,
        ),
    )
    assert res_public.fria_required is True

    # Excepción Art. 6.3 válida sin perfilado -> cae en R-AIA-04 con obligación Art. 6.4
    res_exempt = evaluate_ai_act_assessment(
        act,
        AIActAssessmentInput(
            uses_ai_system=True,
            ai_system_name="Clasificador Auxiliar",
            high_risk_domain="employment_hr_recruitment",
            art6_3_exception_claimed=True,
            profiling_natural_persons=False,
        ),
    )
    assert res_exempt.risk_tier == "minimal_risk"
    assert res_exempt.art6_3_exception_overridden is False
    assert "R-AIA-04" in res_exempt.triggered_rules
    assert any("Art. 6.4" in ob for ob in res_exempt.obligations_checklist)


def test_r_aia_04_limited_and_minimal_risk():
    act = _make_rat("RAT-LIM")
    res_chat = evaluate_ai_act_assessment(
        act,
        AIActAssessmentInput(
            uses_ai_system=True,
            ai_system_name="Asistente Web",
            direct_human_interaction_chatbot=True,
        ),
    )
    assert res_chat.risk_tier == "limited_risk"
    assert res_chat.triggered_rules == ["R-AIA-04"]

    res_deepfake = evaluate_ai_act_assessment(
        act,
        AIActAssessmentInput(
            uses_ai_system=True,
            ai_system_name="Generador Vídeo",
            generates_synthetic_content_or_deepfakes=True,
        ),
    )
    assert res_deepfake.risk_tier == "limited_risk"

    res_min = evaluate_ai_act_assessment(
        act,
        AIActAssessmentInput(uses_ai_system=True, ai_system_name="Filtro Spam"),
    )
    assert res_min.risk_tier == "minimal_risk"
    assert res_min.triggered_rules == ["R-AIA-04"]


def test_r_aia_05_dpia_linkage_cleared_when_dpia_required():
    act = _make_rat("RAT-LINK", special=True)
    dpia_req = evaluate_dpia_screening(act, DPIAScreeningInput(large_scale=True))
    assert dpia_req.outcome == "dpia_required"

    res = evaluate_ai_act_assessment(
        act,
        AIActAssessmentInput(
            uses_ai_system=True,
            ai_system_name="Triaje Clínico",
            high_risk_domain="essential_services_credit_insurance",
            profiling_natural_persons=True,
        ),
        latest_dpia=dpia_req,
    )
    assert res.risk_tier == "high_risk"
    assert res.dpia_linkage_warning is False
    assert "R-AIA-05" not in res.triggered_rules


@pytest.fixture()
def ai_act_client(tmp_path):
    manager = WorkspaceManager(base_dir=tmp_path / "workspaces")
    app.dependency_overrides[get_workspace_manager] = lambda: manager
    try:
        with TestClient(app) as client:
            yield client
    finally:
        app.dependency_overrides.clear()


def test_ai_act_api_dpia_linkage_isolation_analytics_and_pdf(ai_act_client):
    client = ai_act_client

    rat = _make_rat("RAT-AI-1", special=True)
    assert client.post("/api/v1/rat/activities", json=rat.model_dump(mode="json")).status_code == 200

    # Sin EIPD previa -> dpia_linkage_warning=True
    r1 = client.post(
        "/api/v1/rat/activities/RAT-AI-1/ai-act",
        json={
            "uses_ai_system": True,
            "ai_system_name": "Triaje IA",
            "ai_role": "deployer",
            "is_public_authority_or_public_service": True,
            "high_risk_domain": "essential_services_credit_insurance",
            "profiling_natural_persons": True,
            "fria_completed": False,
        },
    )
    assert r1.status_code == 201
    aia1 = r1.json()["assessment"]
    assert aia1["risk_tier"] == "high_risk"
    assert aia1["fria_required"] is True
    assert aia1["dpia_linkage_warning"] is True

    # Ahora creamos EIPD requerida y re-evaluamos -> dpia_linkage_warning=False
    assert (
        client.post(
            "/api/v1/rat/activities/RAT-AI-1/dpia-screening",
            json={"large_scale": True},
        ).status_code
        == 201
    )
    r2 = client.post(
        "/api/v1/rat/activities/RAT-AI-1/ai-act",
        json={
            "uses_ai_system": True,
            "ai_system_name": "Triaje IA v2",
            "ai_role": "deployer",
            "is_public_authority_or_public_service": True,
            "high_risk_domain": "essential_services_credit_insurance",
            "profiling_natural_persons": True,
            "fria_completed": False,
        },
    )
    assert r2.status_code == 201
    aia2_id = r2.json()["assessment"]["assessment_id"]
    assert r2.json()["assessment"]["dpia_linkage_warning"] is False

    # Validación 422 y decisión válida
    assert (
        client.post(
            f"/api/v1/rat/activities/RAT-AI-1/ai-act/{aia2_id}/decision",
            json={"dpo_decision": "approved_with_controls", "dpo_rationale": "Corta"},
        ).status_code
        == 422
    )
    ok_dec = client.post(
        f"/api/v1/rat/activities/RAT-AI-1/ai-act/{aia2_id}/decision",
        json={
            "dpo_decision": "approved_with_controls",
            "dpo_rationale": "Aprobado con supervisión humana Art. 14 y FRIA Art. 27 en curso.",
            "decided_by": "DPO Interno",
        },
    )
    assert ok_dec.status_code == 200
    assert ok_dec.json()["assessment"]["dpo_decision"] == "approved_with_controls"

    # 404 para inexistentes
    assert client.get("/api/v1/rat/activities/NO-EXISTE/ai-act").status_code == 404
    assert (
        client.post(
            "/api/v1/rat/activities/RAT-AI-1/ai-act/NO-EXISTE/decision",
            json={
                "dpo_decision": "blocked_or_escalated",
                "dpo_rationale": "Motivación válida suficiente para prueba.",
            },
        ).status_code
        == 404
    )

    # Listado y auditoría
    acts = client.get("/api/v1/rat/activities").json()["data"]
    by_id = {item["activity"]["id"]: item for item in acts}
    assert by_id["RAT-AI-1"]["latest_ai_act_assessment"]["assessment_id"] == aia2_id
    audit = client.get("/api/v1/rat/activities/RAT-AI-1/audit").json()["data"]
    assert len(audit["ai_act_assessments"]) == 2

    # Analítica y PDF
    analytics = client.get("/api/v1/dsar/analytics").json()["data"]
    assert analytics["rat_ai_act_high_risk"] == 1
    assert analytics["rat_ai_act_fria_pending"] == 1

    rat_pdf = client.get("/api/v1/rat/export?format=pdf")
    assert rat_pdf.status_code == 200
    assert rat_pdf.headers["content-type"].startswith("application/pdf")
    assert rat_pdf.content.startswith(b"%PDF-")

    exec_pdf = client.get("/api/v1/dsar/analytics/export?format=pdf")
    assert exec_pdf.status_code == 200
    assert exec_pdf.content.startswith(b"%PDF-")

    # Backup + aislamiento por workspace
    backup = client.get("/api/v1/workspaces/demo/backup")
    assert backup.status_code == 200
    assert client.post("/api/v1/workspaces", json={"name": "cliente-aia"}).status_code == 201
    assert client.post("/api/v1/workspaces/cliente-aia/activate").status_code == 200
    assert client.get("/api/v1/rat/activities").json()["data"] == []

    assert (
        client.post(
            "/api/v1/workspaces/cliente-aia/restore",
            files={"file": ("demo.db", backup.content, "application/octet-stream")},
        ).status_code
        == 200
    )
    restored = client.get("/api/v1/rat/activities/RAT-AI-1/ai-act").json()["data"]
    assert len(restored) == 2
