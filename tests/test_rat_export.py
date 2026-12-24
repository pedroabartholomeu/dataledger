import csv
import io
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.core.exporters import export_rat_to_csv, export_rat_to_markdown
from backend.main import app
from backend.modules.rat_grc.repository import SQLiteRATRepository
from backend.modules.rat_grc.router import get_rat_repository
from backend.modules.rat_grc.rules import RULES_VERSION


@pytest.fixture
def export_client(tmp_path: Path):
    db_file = tmp_path / "export_test.db"
    repo = SQLiteRATRepository(database_url=f"sqlite:///{db_file.as_posix()}")
    repo.init_schema()
    app.dependency_overrides[get_rat_repository] = lambda: repo
    try:
        with TestClient(app) as client:
            yield client
    finally:
        app.dependency_overrides.clear()


def _sample_evaluated_entries() -> list[dict]:
    return [
        {
            "activity": {
                "id": "EXP-001",
                "name": "=CMD|' /C calc'!A0",
                "department": "Médico",
                "controller_name": "Clínica Demo S.L.",
                "purpose": "Atención clínica | teleconsulta rápida",
                "legal_basis": "Art. 6.1.b RGPD",
                "special_category_basis": None,
                "data_subjects": ["Pacientes"],
                "data_categories": ["Identificativos", "Salud"],
                "recipients": ["Personal sanitario"],
                "international_transfers": False,
                "transfer_destinations": [],
                "transfer_mechanism": None,
                "retention_period": "5 años (Ley 41/2002)",
                "review_cycle_months": 6,
                "last_reviewed_at": "2026-11-01",
                "implemented_controls": ["CTRL-RBAC", "CTRL-BACKUP"],
                "dpo_validated": False,
            },
            "findings_count": 2,
            "findings": [
                {
                    "treatment_id": "EXP-001",
                    "rule_triggered": "R-RAT-01",
                    "severity": "critical",
                    "control_id": None,
                    "legal_ref": "Art. 9.2 RGPD",
                    "explanation": "Falta excepción Art. 9.2 RGPD.",
                    "requires_human_review": True,
                },
                {
                    "treatment_id": "EXP-001",
                    "rule_triggered": "R-RAT-03",
                    "severity": "critical",
                    "control_id": "CTRL-ENC-REST",
                    "legal_ref": "Art. 32.1.a RGPD | ISO A.8.24 | ENS mp.si.2",
                    "explanation": "Falta cifrado en reposo.",
                    "requires_human_review": True,
                },
            ],
        }
    ]


def test_export_csv_empty_rat_returns_headers_only():
    content = export_rat_to_csv([], RULES_VERSION)
    assert content.startswith("\ufeff")
    rows = list(csv.DictReader(io.StringIO(content.removeprefix("\ufeff"))))
    assert rows == []
    header = content.removeprefix("\ufeff").splitlines()[0]
    assert "id,name,department" in header
    assert "findings_count,critical_findings,triggered_rules,rules_version" in header


def test_export_csv_contains_art30_fields_findings_and_neutralizes_formula_injection():
    content = export_rat_to_csv(_sample_evaluated_entries(), RULES_VERSION)
    assert content.startswith("\ufeff")
    rows = list(csv.DictReader(io.StringIO(content.removeprefix("\ufeff"))))
    assert len(rows) == 1
    row = rows[0]
    assert row["id"] == "EXP-001"
    assert row["name"].startswith("'=CMD")
    assert "clínica" in row["purpose"]
    assert row["findings_count"] == "2"
    assert row["critical_findings"] == "2"
    assert "R-RAT-01" in row["triggered_rules"]
    assert "R-RAT-03" in row["triggered_rules"]
    assert row["rules_version"] == RULES_VERSION


def test_export_markdown_renders_art30_table_and_art32_annex():
    md = export_rat_to_markdown(
        _sample_evaluated_entries(),
        RULES_VERSION,
        exported_at_utc="2026-12-24T17:00:00+00:00",
    )
    assert f"`{RULES_VERSION}`" in md
    assert "2026-12-24T17:00:00+00:00" in md
    assert r"Atención clínica \| teleconsulta rápida" in md
    assert "R-RAT-01" in md
    assert "R-RAT-03" in md
    assert "Art. 32.1.a RGPD" in md
    assert "Requerida" in md


def test_export_markdown_empty_rat_renders_explicit_empty_notice():
    md = export_rat_to_markdown([], RULES_VERSION, exported_at_utc="2026-12-24T17:00:00+00:00")
    assert "No hay actividades de tratamiento registradas." in md
    assert "Sin señales ni brechas detectadas" in md


def test_export_endpoint_csv_markdown_json_headers_and_content(export_client: TestClient):
    payload = {
        "id": "API-EXP-01",
        "name": "Gestión de Nóminas",
        "department": "RRHH",
        "purpose": "Pago mensual de nóminas",
        "legal_basis": "Art. 6.1.b RGPD",
        "data_subjects": ["Empleados"],
        "data_categories": ["Identificativos", "Financieros"],
        "involves_financial_data": True,
        "retention_period": "4 años (LGT)",
        "review_cycle_months": 12,
        "last_reviewed_at": "2026-10-01",
        "implemented_controls": ["CTRL-RBAC", "CTRL-BACKUP"],
    }
    assert export_client.post("/api/v1/rat/activities", json=payload).status_code == 200

    csv_resp = export_client.get("/api/v1/rat/export?format=csv")
    assert csv_resp.status_code == 200
    assert "text/csv" in csv_resp.headers["content-type"]
    assert 'attachment; filename="rat_art30_export.csv"' in csv_resp.headers["content-disposition"]
    assert "API-EXP-01" in csv_resp.text
    assert csv_resp.text.startswith("\ufeff")

    md_resp = export_client.get("/api/v1/rat/export?format=markdown")
    assert md_resp.status_code == 200
    assert "text/markdown" in md_resp.headers["content-type"]
    assert 'attachment; filename="rat_art30_export.md"' in md_resp.headers["content-disposition"]
    assert "API-EXP-01" in md_resp.text
    assert "R-RAT-04" in md_resp.text

    json_resp = export_client.get("/api/v1/rat/export?format=json")
    assert json_resp.status_code == 200
    assert "application/json" in json_resp.headers["content-type"]
    assert 'attachment; filename="rat_art30_export.json"' in json_resp.headers["content-disposition"]
    parsed = json.loads(json_resp.text)
    assert parsed["rules_version"] == RULES_VERSION
    assert parsed["deterministic_engine"] is True
    assert len(parsed["data"]) == 1


def test_export_endpoint_rejects_unsupported_format_with_422(export_client: TestClient):
    resp = export_client.get("/api/v1/rat/export?format=xml")
    assert resp.status_code == 422
