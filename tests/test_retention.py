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
from backend.modules.retention.models import RetentionScheduleRecord
from backend.modules.retention.rules import evaluate_retention_schedule


def _make_client(tmp_path: Path) -> TestClient:
    manager = WorkspaceManager(base_dir=tmp_path / "workspaces")
    app.dependency_overrides[get_workspace_manager] = lambda: manager
    return TestClient(app)


def test_retention_rules_r_ret_01_to_04() -> None:
    ref = date(2026, 12, 25)

    r1 = evaluate_retention_schedule(
        RetentionScheduleRecord(
            activity_id="RAT-1",
            lifecycle_state="active",
            next_block_review_utc=(ref - timedelta(days=5)).isoformat(),
        ),
        reference_date=ref,
    )
    assert r1.rule_triggered == "R-RET-01"
    assert r1.alert_status == "block_overdue"
    assert r1.severity == "critical"

    r2 = evaluate_retention_schedule(
        RetentionScheduleRecord(
            activity_id="RAT-2",
            lifecycle_state="active",
            next_block_review_utc=(ref + timedelta(days=10)).isoformat(),
        ),
        reference_date=ref,
    )
    assert r2.rule_triggered == "R-RET-02"
    assert r2.alert_status == "block_due_soon"

    r3 = evaluate_retention_schedule(
        RetentionScheduleRecord(
            activity_id="RAT-3",
            lifecycle_state="blocked_art32",
            scheduled_deletion_utc=(ref - timedelta(days=2)).isoformat(),
        ),
        reference_date=ref,
    )
    assert r3.rule_triggered == "R-RET-03"
    assert r3.alert_status == "deletion_overdue"

    r4 = evaluate_retention_schedule(
        RetentionScheduleRecord(
            activity_id="RAT-4",
            lifecycle_state="blocked_art32",
            scheduled_deletion_utc=(ref + timedelta(days=20)).isoformat(),
        ),
        reference_date=ref,
    )
    assert r4.rule_triggered == "R-RET-04"
    assert r4.alert_status == "deletion_due_soon"


def test_retention_api_certificates_capa_ledger_and_dossier(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    try:
        client.post("/api/v1/workspaces", json={"name": "ws-ret", "template": "empty"})
        client.post("/api/v1/workspaces/ws-ret/activate")

        rat_payload = {
            "id": "RAT-RET-1",
            "name": "Campanas Comerciales",
            "department": "Marketing",
            "purpose": "Envio de boletines",
            "legal_basis": "Art. 6.1.a RGPD",
            "data_subjects": ["Suscriptores"],
            "data_categories": ["Email"],
            "retention_period": "Hasta revocacion",
            "last_reviewed_at": "2026-10-01",
        }
        assert client.post("/api/v1/rat/activities", json=rat_payload).status_code == 200

        # Guardar calendario con hito de bloqueo vencido
        put_res = client.put(
            "/api/v1/retention/schedules/RAT-RET-1",
            json={
                "active_period_label": "Hasta baja",
                "next_block_review_utc": "2020-01-01",
                "prescription_basis": "fiscal_4y",
                "prescription_years": 4,
                "scheduled_deletion_utc": "2030-01-01",
                "lifecycle_state": "active",
                "custodian_role": "Legal",
            },
        )
        assert put_res.status_code == 200
        assert put_res.json()["evaluation"]["alert_status"] == "block_overdue"

        # KPI y sugerencia CAPA
        kpis = client.get("/api/v1/dsar/analytics").json()["data"]
        assert kpis["retention_overdue_count"] == 1
        sug = client.get("/api/v1/capa/suggested").json()["data"]
        assert any(s["reason_code"] == "RETENTION_BLOCK_OVERDUE" for s in sug)

        # Emitir acta de bloqueo Art. 32 -> transiciona a blocked_art32
        cert_res = client.post(
            "/api/v1/retention/schedules/RAT-RET-1/certificates",
            json={
                "cert_type": "block_art32",
                "executed_by_role": "Legal",
                "technical_method": "Aislamiento logico restringido",
                "scope_summary": "Base de suscriptores inactivos",
            },
        )
        assert cert_res.status_code == 201
        cert_id = cert_res.json()["certificate"]["cert_id"]
        assert cert_id == "RET-CERT-001"
        assert cert_res.json()["schedule"]["lifecycle_state"] == "blocked_art32"

        # PDF del acta y calendario CSV/PDF
        cert_pdf = client.get(f"/api/v1/retention/certificates/{cert_id}/export?format=pdf")
        assert cert_pdf.status_code == 200
        assert cert_pdf.content.startswith(b"%PDF-")

        csv_res = client.get("/api/v1/retention/export?format=csv")
        assert csv_res.status_code == 200
        assert csv_res.content.startswith(b"\xef\xbb\xbf")

        pdf_res = client.get("/api/v1/retention/export?format=pdf")
        assert pdf_res.status_code == 200
        assert pdf_res.content.startswith(b"%PDF-")

        # Dossier AEPD incluye 06_Retencion_y_Bloqueo/ con SHA-256 valido
        zip_res = client.post("/api/v1/dossier/export")
        assert zip_res.status_code == 200
        with zipfile.ZipFile(io.BytesIO(zip_res.content), "r") as zf:
            names = set(zf.namelist())
            assert "06_Retencion_y_Bloqueo/calendario_retencion.pdf" in names
            assert "06_Retencion_y_Bloqueo/retencion.csv" in names
            manifest = json.loads(zf.read("manifest.json").decode("utf-8"))
            assert manifest["version"] == DATALEDGER_VERSION
            for entry in manifest["files"]:
                assert hashlib.sha256(zf.read(entry["path"])).hexdigest() == entry["sha256"]

        # Ledger SHA-256 valido e incluye eventos de retencion
        events = client.get("/api/v1/ledger/events?module=retention").json()["data"]["events"]
        actions = {e["action"] for e in events}
        assert "retention.schedule_saved" in actions
        assert "retention.block_certified" in actions
        assert client.get("/api/v1/ledger/verify").json()["data"]["status"] == "valid"
    finally:
        app.dependency_overrides.clear()
