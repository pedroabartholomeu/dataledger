import csv
import io
import json
from datetime import UTC, datetime
from typing import Any

CSV_FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")

RAT_CSV_HEADERS = [
    "id",
    "name",
    "department",
    "controller_name",
    "purpose",
    "legal_basis",
    "special_category_basis",
    "data_subjects",
    "data_categories",
    "recipients",
    "international_transfers",
    "transfer_destinations",
    "transfer_mechanism",
    "retention_period",
    "review_cycle_months",
    "last_reviewed_at",
    "implemented_controls",
    "dpo_validated",
    "findings_count",
    "critical_findings",
    "triggered_rules",
    "rules_version",
]


def build_audit_json_payload(module: str, rules_version: str, data: Any) -> dict[str, Any]:
    """Envuelve cualquier exportación con metadatos de trazabilidad y reproducibilidad."""
    return {
        "exported_at_utc": datetime.now(UTC).isoformat(),
        "module": module,
        "rules_version": rules_version,
        "deterministic_engine": True,
        "data": data,
    }


def export_to_json_str(module: str, rules_version: str, data: Any) -> str:
    payload = build_audit_json_payload(module, rules_version, data)
    return json.dumps(payload, ensure_ascii=False, indent=2, default=str)


def sanitize_csv_cell(value: Any) -> str:
    """Normaliza valores y neutraliza CSV Formula Injection para hojas de cálculo."""
    if value is None:
        return ""
    if isinstance(value, bool):
        return "Sí" if value else "No"
    if isinstance(value, list):
        text = "; ".join(str(item) for item in value)
    else:
        text = str(value)
    if text.startswith(CSV_FORMULA_PREFIXES):
        return f"'{text}"
    return text


def _escape_md_cell(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return "Sí" if value else "No"
    if isinstance(value, list):
        text = ", ".join(str(item) for item in value)
    else:
        text = str(value)
    return text.replace("\r\n", "\n").replace("\n", "<br>").replace("|", r"\|")


def export_rat_to_csv(evaluated_entries: list[dict[str, Any]], rules_version: str) -> str:
    """Exporta la tabla oficial del RAT (Art. 30) y señales Art. 32 en CSV UTF-8 con BOM."""
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=RAT_CSV_HEADERS, lineterminator="\n")
    writer.writeheader()

    for entry in evaluated_entries:
        act = entry.get("activity", {})
        findings = entry.get("findings", [])
        critical_count = sum(1 for f in findings if f.get("severity") == "critical")
        triggered_rules = sorted({f.get("rule_triggered", "") for f in findings if f.get("rule_triggered")})

        row = {
            "id": act.get("id", ""),
            "name": act.get("name", ""),
            "department": act.get("department", ""),
            "controller_name": act.get("controller_name", ""),
            "purpose": act.get("purpose", ""),
            "legal_basis": act.get("legal_basis", ""),
            "special_category_basis": act.get("special_category_basis", ""),
            "data_subjects": act.get("data_subjects", []),
            "data_categories": act.get("data_categories", []),
            "recipients": act.get("recipients", []),
            "international_transfers": act.get("international_transfers", False),
            "transfer_destinations": act.get("transfer_destinations", []),
            "transfer_mechanism": act.get("transfer_mechanism", ""),
            "retention_period": act.get("retention_period", ""),
            "review_cycle_months": act.get("review_cycle_months", ""),
            "last_reviewed_at": act.get("last_reviewed_at", ""),
            "implemented_controls": act.get("implemented_controls", []),
            "dpo_validated": act.get("dpo_validated", False),
            "findings_count": len(findings),
            "critical_findings": critical_count,
            "triggered_rules": triggered_rules,
            "rules_version": rules_version,
        }
        writer.writerow({k: sanitize_csv_cell(v) for k, v in row.items()})

    return "\ufeff" + buffer.getvalue()


def export_rat_to_markdown(
    evaluated_entries: list[dict[str, Any]],
    rules_version: str,
    exported_at_utc: str | None = None,
) -> str:
    """Genera informe auditable del RAT (Art. 30 RGPD) y anexo de señales Art. 32 / ISO / ENS."""
    timestamp = exported_at_utc or datetime.now(UTC).isoformat()
    all_findings = [f for entry in evaluated_entries for f in entry.get("findings", [])]
    critical_total = sum(1 for f in all_findings if f.get("severity") == "critical")

    lines = [
        "# Registro de Actividades de Tratamiento (RAT — Art. 30 RGPD)",
        "",
        f"- **Exportado (UTC):** `{timestamp}`",
        "- **Módulo:** `rat_grc`",
        f"- **Versión de reglas:** `{rules_version}`",
        "- **Motor determinista:** `true`",
        f"- **Total tratamientos:** `{len(evaluated_entries)}`",
        f"- **Total señales / brechas:** `{len(all_findings)}` (críticas: `{critical_total}`)",
        "",
        "## 1. Inventario Oficial (Art. 30 RGPD)",
        "",
    ]

    if not evaluated_entries:
        lines.append("_No hay actividades de tratamiento registradas._")
    else:
        lines.extend(
            [
                "| ID | Tratamiento | Departamento | Finalidad | Base Legitimadora | Cat. Especiales | Conservación | Últ. Revisión | Señales | Validado DPO |",
                "| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | ---: | :--- |",
            ]
        )
        for entry in evaluated_entries:
            act = entry.get("activity", {})
            findings = entry.get("findings", [])
            special = "Sí" if act.get("has_special_categories") else "No"
            if act.get("special_category_basis"):
                special = f"Sí ({act['special_category_basis']})"
            lines.append(
                "| "
                + " | ".join(
                    [
                        _escape_md_cell(act.get("id", "")),
                        _escape_md_cell(act.get("name", "")),
                        _escape_md_cell(act.get("department", "")),
                        _escape_md_cell(act.get("purpose", "")),
                        _escape_md_cell(act.get("legal_basis", "")),
                        _escape_md_cell(special),
                        _escape_md_cell(act.get("retention_period", "")),
                        _escape_md_cell(act.get("last_reviewed_at", "")),
                        str(len(findings)),
                        _escape_md_cell(bool(act.get("dpo_validated", False))),
                    ]
                )
                + " |"
            )

    lines.extend(
        [
            "",
            "## 2. Anexo de Señales y Brechas Técnicas (Art. 32 RGPD / ISO 27001 / ENS)",
            "",
        ]
    )

    if not all_findings:
        lines.append("_Sin señales ni brechas detectadas por el motor determinista._")
    else:
        lines.extend(
            [
                "| Tratamiento | Regla | Severidad | Control | Referencia Normativa | Explicación | Validación Humana |",
                "| :--- | :--- | :--- | :--- | :--- | :--- | :--- |",
            ]
        )
        for finding in all_findings:
            human_review = "Requerida" if finding.get("requires_human_review", True) else "Opcional"
            lines.append(
                "| "
                + " | ".join(
                    [
                        _escape_md_cell(finding.get("treatment_id", "")),
                        _escape_md_cell(finding.get("rule_triggered", "")),
                        _escape_md_cell(finding.get("severity", "")),
                        _escape_md_cell(finding.get("control_id") or "—"),
                        _escape_md_cell(finding.get("legal_ref", "")),
                        _escape_md_cell(finding.get("explanation", "")),
                        human_review,
                    ]
                )
                + " |"
            )

    lines.append("")
    return "\n".join(lines)
