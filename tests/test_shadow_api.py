import io
import json
from datetime import date
from pathlib import Path

import openpyxl
import pytest
from fastapi.testclient import TestClient

from backend.main import app
from backend.modules.rat_grc.models import TreatmentActivity
from backend.modules.rat_grc.repository import SQLiteRATRepository
from backend.modules.rat_grc.router import get_rat_repository
from backend.modules.shadow_data.repository import SQLiteShadowDataRepository
from backend.modules.shadow_data.router import get_shadow_repository


@pytest.fixture
def shadow_env(tmp_path: Path):
    db_file = tmp_path / "shadow_test.db"
    db_url = f"sqlite:///{db_file.as_posix()}"

    rat_repo = SQLiteRATRepository(database_url=db_url)
    rat_repo.init_schema()
    rat_repo.upsert(
        TreatmentActivity(
            id="RAT-003",
            name="Newsletter",
            department="Marketing",
            purpose="Envío comercial",
            legal_basis="Art. 6.1.a RGPD",
            data_categories=["Identificativos", "Contacto"],
            has_special_categories=False,
            involves_minors=False,
            involves_financial_data=False,
            retention_period="2 años",
            review_cycle_months=12,
            last_reviewed_at=date(2026, 10, 1),
        )
    )

    shadow_repo = SQLiteShadowDataRepository(database_url=db_url)
    shadow_repo.init_schema()

    app.dependency_overrides[get_rat_repository] = lambda: rat_repo
    app.dependency_overrides[get_shadow_repository] = lambda: shadow_repo
    try:
        with TestClient(app) as client:
            yield client, db_file
    finally:
        app.dependency_overrides.clear()


def _make_xlsx_upload() -> bytes:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Contactos"
    ws.append(["email", "telefono"])
    ws.append(["demo@ejemplo.invalid", "612345678"])
    buf = io.BytesIO()
    wb.save(buf)
    wb.close()
    return buf.getvalue()


def test_scan_csv_detects_shadow_data_and_stores_zero_raw_pii_in_sqlite(shadow_env):
    client, db_file = shadow_env
    csv_bytes = (
        b"dni,iban,email,diagnostico\n"
        b"12345678Z,ES9121000418450200051332,paciente@demo.invalid,Diabetes Tipo 2\n"
    )

    resp = client.post(
        "/api/v1/shadow-data/scan",
        files={"file": ("riesgo.csv", csv_bytes, "text/csv")},
        data={"department_declared": "Ventas"},
    )
    assert resp.status_code == 201
    record = resp.json()
    rules = {f["rule_triggered"] for f in record["shadow_findings"]}
    assert "R-SHD-01" in rules
    assert "R-SHD-02" in rules
    assert "R-SHD-04" in rules

    raw_db_bytes = db_file.read_bytes()
    for secret in (b"12345678Z", b"ES9121000418450200051332", b"paciente@demo.invalid", b"Diabetes Tipo 2"):
        assert secret not in raw_db_bytes


def test_scan_xlsx_valid_and_rejects_xlsm_415_and_corrupt_422(shadow_env):
    client, _ = shadow_env

    ok_resp = client.post(
        "/api/v1/shadow-data/scan",
        files={"file": ("contactos.xlsx", _make_xlsx_upload(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
        data={"linked_rat_id": "RAT-003"},
    )
    assert ok_resp.status_code == 201
    assert ok_resp.json()["file_format"] == "xlsx"

    xlsm_resp = client.post(
        "/api/v1/shadow-data/scan",
        files={"file": ("macro.xlsm", b"dummy", "application/octet-stream")},
    )
    assert xlsm_resp.status_code == 415

    bad_xlsx = client.post(
        "/api/v1/shadow-data/scan",
        files={"file": ("corrupto.xlsx", b"not-a-zip", "application/octet-stream")},
    )
    assert bad_xlsx.status_code == 422


def test_list_get_and_404_on_missing_scan(shadow_env):
    client, _ = shadow_env
    assert client.get("/api/v1/shadow-data/scans/MISSING").status_code == 404

    csv_bytes = b"email\nalguien@demo.invalid\n"
    created = client.post(
        "/api/v1/shadow-data/scan",
        files={"file": ("lista.csv", csv_bytes, "text/csv")},
        data={"linked_rat_id": "RAT-003"},
    ).json()
    scan_id = created["scan_id"]

    listed = client.get("/api/v1/shadow-data/scans")
    assert listed.status_code == 200
    assert len(listed.json()["data"]) == 1

    fetched = client.get(f"/api/v1/shadow-data/scans/{scan_id}")
    assert fetched.status_code == 200
    assert fetched.json()["data"]["scan_id"] == scan_id


def test_record_dpo_disposition_updates_scan_and_validates_note(shadow_env):
    client, _ = shadow_env
    created = client.post(
        "/api/v1/shadow-data/scan",
        files={"file": ("disp.csv", b"email\ndemo@ejemplo.invalid\n", "text/csv")},
    ).json()
    scan_id = created["scan_id"]

    bad_note = client.post(
        f"/api/v1/shadow-data/scans/{scan_id}/disposition",
        json={"dpo_disposition": "confirmed_shadow_data", "reviewed_by": "DPO", "review_note": "corto"},
    )
    assert bad_note.status_code == 422

    ok_disp = client.post(
        f"/api/v1/shadow-data/scans/{scan_id}/disposition",
        json={
            "dpo_disposition": "confirmed_shadow_data",
            "reviewed_by": "DPO Interno",
            "review_note": "Confirmado archivo no declarado en Marketing; se abre alta en RAT.",
        },
    )
    assert ok_disp.status_code == 200
    assert ok_disp.json()["dpo_disposition"] == "confirmed_shadow_data"

    missing = client.post(
        "/api/v1/shadow-data/scans/MISSING/disposition",
        json={
            "dpo_disposition": "false_positive",
            "reviewed_by": "DPO Interno",
            "review_note": "Escaneo no existente en base de datos.",
        },
    )
    assert missing.status_code == 404


def test_export_shadow_scan_csv_markdown_json_and_formula_neutralization(shadow_env):
    client, _ = shadow_env
    csv_bytes = b"=CMD|email,telefono\n1,612345678\n"
    created = client.post(
        "/api/v1/shadow-data/scan",
        files={"file": ("formula.csv", csv_bytes, "text/csv")},
    ).json()
    scan_id = created["scan_id"]

    csv_resp = client.get(f"/api/v1/shadow-data/scans/{scan_id}/export?format=csv")
    assert csv_resp.status_code == 200
    assert "text/csv" in csv_resp.headers["content-type"]
    assert csv_resp.text.startswith("\ufeff")
    assert "'=CMD" in csv_resp.text

    md_resp = client.get(f"/api/v1/shadow-data/scans/{scan_id}/export?format=markdown")
    assert md_resp.status_code == 200
    assert "text/markdown" in md_resp.headers["content-type"]
    assert scan_id in md_resp.text

    json_resp = client.get(f"/api/v1/shadow-data/scans/{scan_id}/export?format=json")
    assert json_resp.status_code == 200
    assert "application/json" in json_resp.headers["content-type"]
    parsed = json.loads(json_resp.text)
    assert parsed["deterministic_engine"] is True

    bad_fmt = client.get(f"/api/v1/shadow-data/scans/{scan_id}/export?format=xml")
    assert bad_fmt.status_code == 422
