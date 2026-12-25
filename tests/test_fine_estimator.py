from datetime import UTC, datetime
from pathlib import Path

from fastapi.testclient import TestClient

from backend.core.workspaces import WorkspaceManager, get_workspace_manager
from backend.main import app
from backend.modules.fine_estimator.models import (
    AggravatingFactors,
    FineSimulationInput,
    MitigatingFactors,
)
from backend.modules.fine_estimator.rules import evaluate_edpb_fine


def _make_client(tmp_path: Path) -> TestClient:
    manager = WorkspaceManager(base_dir=tmp_path / "ws")
    app.dependency_overrides[get_workspace_manager] = lambda: manager
    return TestClient(app)


def test_edpb_7_turnover_brackets_and_caps():
    samples = [
        (1_000_000, "≤ 2 M€"),
        (5_000_000, "2–10 M€"),
        (25_000_000, "10–50 M€"),
        (75_000_000, "50–100 M€"),
        (180_000_000, "100–250 M€"),
        (400_000_000, "250–500 M€"),
        (1_200_000_000, "> 500 M€"),
    ]
    for turnover, expected_label in samples:
        res = evaluate_edpb_fine(
            FineSimulationInput(
                infringement_tier="art_83_5",
                annual_turnover_eur=turnover,
                seriousness_level="medium",
            )
        )
        assert res.turnover_bracket_label == expected_label
        assert res.legal_max_eur == max(20_000_000.0, turnover * 0.04)
        assert res.estimated_max_eur <= res.legal_max_eur
        assert len(res.step_breakdown) == 5
        assert res.requires_human_review is True


def test_art_83_4_cap_and_mitigating_floor():
    res = evaluate_edpb_fine(
        FineSimulationInput(
            infringement_tier="art_83_4",
            annual_turnover_eur=50_000_000,
            seriousness_level="low",
            mitigating=MitigatingFactors(
                prompt_mitigation_and_containment=True,
                proactive_voluntary_notification=True,
                certified_toms_and_encryption=True,
                full_cooperation_with_aepd=True,
                adherence_to_codes_or_certifications=True,
            ),
        )
    )
    assert res.legal_max_eur == 10_000_000.0
    assert res.adjustment_multiplier == 0.45  # 1 - (0.15+0.10+0.15+0.10+0.05)


def test_aggravating_clamps_to_legal_cap():
    res = evaluate_edpb_fine(
        FineSimulationInput(
            infringement_tier="art_83_5",
            annual_turnover_eur=1_000_000_000,
            seriousness_level="high",
            aggravating=AggravatingFactors(
                intentional_or_gross_negligence=True,
                previous_infringements=True,
                delayed_or_omitted_aepd_notification=True,
                lack_of_dpa_or_invalid_transfer=True,
                affects_special_categories_or_minors=True,
                lack_of_cooperation=True,
            ),
        )
    )
    assert res.legal_max_eur == 40_000_000.0
    assert res.adjustment_multiplier == 2.0
    assert res.estimated_max_eur == 40_000_000.0


def test_api_simulate_prefill_persist_pdf_and_ledger(tmp_path: Path):
    client = _make_client(tmp_path)
    try:
        # Crear incidente real para probar prefill
        inc_res = client.post(
            "/api/v1/incidents/tickets",
            json={
                "incident_id": "INC-T1",
                "title": "Fuga datos clinicos",
                "source_system": "SIEM",
                "detected_at_utc": datetime.now(UTC).isoformat(),
                "has_special_categories_art9": True,
                "containment_status": "contained",
            },
        )
        assert inc_res.status_code == 200

        prefill = client.get("/api/v1/fine-estimator/prefill?source_incident_id=INC-T1")
        assert prefill.status_code == 200
        pf = prefill.json()["data"]
        assert pf["aggravating"]["affects_special_categories_or_minors"] is True
        assert pf["mitigating"]["prompt_mitigation_and_containment"] is True

        sim = client.post(
            "/api/v1/fine-estimator/simulate",
            json={
                "scenario_name": "Simulación rápida",
                "infringement_tier": "art_83_5",
                "annual_turnover_eur": 18_000_000,
                "seriousness_level": "medium",
            },
        )
        assert sim.status_code == 200
        assert sim.json()["data"]["estimation_id"] is None

        saved = client.post(
            "/api/v1/fine-estimator/assessments",
            json={
                "scenario_name": "Escenario INC-T1",
                "infringement_tier": "art_83_5",
                "annual_turnover_eur": 18_000_000,
                "seriousness_level": "high",
                "source_incident_id": "INC-T1",
            },
        )
        assert saved.status_code == 201
        est_id = saved.json()["data"]["estimation_id"]
        assert est_id == "FINE-001"

        pdf = client.get(f"/api/v1/fine-estimator/assessments/{est_id}/export?format=pdf")
        assert pdf.status_code == 200
        assert pdf.headers["content-type"] == "application/pdf"
        assert pdf.content.startswith(b"%PDF-")

        ledger = client.get("/api/v1/ledger/events?module=fine_estimator")
        assert ledger.status_code == 200
        assert any(e["action"] == "fine_estimator.recorded" for e in ledger.json()["data"]["events"])
    finally:
        app.dependency_overrides.clear()
