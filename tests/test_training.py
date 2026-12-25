import hashlib
import io
import json
import zipfile
from datetime import date, timedelta
from pathlib import Path

from fastapi.testclient import TestClient

from backend.core.dossier_exporter import DATALEDGER_VERSION
from backend.core.workspaces import WorkspaceManager, get_workspace_manager
from backend.main import app
from backend.modules.training.models import TrainingSessionRecord
from backend.modules.training.rules import compute_completion_rate, evaluate_training_session


def _make_client(tmp_path: Path) -> TestClient:
    manager = WorkspaceManager(base_dir=tmp_path / "workspaces")
    app.dependency_overrides[get_workspace_manager] = lambda: manager
    return TestClient(app)


def test_training_rules_r_trn_01_to_03() -> None:
    ref = date(2026, 12, 25)
    assert compute_completion_rate(15, 20) == 75.0
    assert compute_completion_rate(25, 20) == 100.0

    expired = evaluate_training_session(
        TrainingSessionRecord(
            session_id="TRN-1",
            title="Test",
            target_group="IT",
            delivered_at_utc="2025-01-01",
            next_renewal_utc=(ref - timedelta(days=2)).isoformat(),
            attendee_count=6,
            target_headcount=10,
            completion_rate_pct=60.0,
        ),
        reference_date=ref,
    )
    assert expired.status == "expired"
    assert expired.low_completion_warning is True
    assert "R-TRN-01" in expired.triggered_rules
    assert "R-TRN-03" in expired.triggered_rules

    soon = evaluate_training_session(
        TrainingSessionRecord(
            session_id="TRN-2",
            title="Test",
            target_group="RRHH",
            delivered_at_utc="2026-01-10",
            next_renewal_utc=(ref + timedelta(days=15)).isoformat(),
            attendee_count=9,
            target_headcount=10,
            completion_rate_pct=90.0,
        ),
        reference_date=ref,
    )
    assert soon.status == "renewal_due_soon"
    assert soon.low_completion_warning is False
    assert soon.triggered_rules == ["R-TRN-02"]


def test_training_api_capa_ledger_dossier_and_isolation(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    try:
        client.post("/api/v1/workspaces", json={"name": "ws-trn-a", "template": "empty"})
        client.post("/api/v1/workspaces/ws-trn-a/activate")

        create_res = client.post(
            "/api/v1/training/sessions",
            json={
                "title": "RGPD Basico",
                "target_group": "Toda la plantilla",
                "regulatory_scope": "rgpd_lopdgdd",
                "delivered_at_utc": "2024-01-01",
                "next_renewal_utc": "2025-01-01",
                "attendee_count": 50,
                "target_headcount": 100,
                "evidence_reference": "LMS-001",
            },
        )
        assert create_res.status_code == 201
        data = create_res.json()["data"]
        assert data["session"]["session_id"] == "TRN-001"
        assert data["session"]["completion_rate_pct"] == 50.0
        assert data["evaluation"]["status"] == "expired"

        # PATCH para elevar cobertura y renovar
        upd = client.patch(
            "/api/v1/training/sessions/TRN-001",
            json={"attendee_count": 90, "next_renewal_utc": "2028-01-01"},
        )
        assert upd.status_code == 200
        assert upd.json()["data"]["session"]["completion_rate_pct"] == 90.0
        assert upd.json()["data"]["evaluation"]["status"] == "valid"

        # Segunda sesion vencida para probar KPI y sugerencia CAPA
        client.post(
            "/api/v1/training/sessions",
            json={
                "title": "Phishing SOC",
                "target_group": "IT / SOC",
                "regulatory_scope": "ciberseguridad_phishing",
                "delivered_at_utc": "2024-01-01",
                "next_renewal_utc": "2025-01-01",
                "attendee_count": 10,
                "target_headcount": 10,
            },
        )
        kpis = client.get("/api/v1/dsar/analytics").json()["data"]
        assert kpis["training_expired_count"] == 1
        assert kpis["training_avg_completion_pct"] == 95.0

        sug = client.get("/api/v1/capa/suggested").json()["data"]
        assert any(s["reason_code"] == "TRAINING_EXPIRED" for s in sug)

        # Exportacion CSV y PDF
        csv_res = client.get("/api/v1/training/export?format=csv")
        assert csv_res.status_code == 200
        assert csv_res.content.startswith(b"\xef\xbb\xbf")
        pdf_res = client.get("/api/v1/training/export?format=pdf")
        assert pdf_res.status_code == 200
        assert pdf_res.content.startswith(b"%PDF-")

        # Dossier ZIP incluye 07_Formacion_Art39/ con SHA-256 valido
        zip_res = client.post("/api/v1/dossier/export")
        assert zip_res.status_code == 200
        with zipfile.ZipFile(io.BytesIO(zip_res.content), "r") as zf:
            names = set(zf.namelist())
            assert "07_Formacion_Art39/formacion_concienciacion.pdf" in names
            assert "07_Formacion_Art39/formacion.csv" in names
            manifest = json.loads(zf.read("manifest.json").decode("utf-8"))
            assert manifest["version"] == DATALEDGER_VERSION
            for entry in manifest["files"]:
                assert hashlib.sha256(zf.read(entry["path"])).hexdigest() == entry["sha256"]

        # Ledger valido
        events = client.get("/api/v1/ledger/events?module=training").json()["data"]["events"]
        assert any(e["action"] == "training.session_recorded" for e in events)
        assert any(e["action"] == "training.session_updated" for e in events)
        assert client.get("/api/v1/ledger/verify").json()["data"]["status"] == "valid"

        # Aislamiento entre workspaces
        client.post("/api/v1/workspaces", json={"name": "ws-trn-b", "template": "empty"})
        client.post("/api/v1/workspaces/ws-trn-b/activate")
        assert client.get("/api/v1/training/sessions").json()["data"] == []
    finally:
        app.dependency_overrides.clear()
