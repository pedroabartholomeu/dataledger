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


SHADOW_CSV_HEADERS = [
    "scan_id",
    "filename_sanitized",
    "file_format",
    "sheet_name",
    "column_name",
    "detected_pii_types",
    "inferred_rat_category",
    "detection_method",
    "match_ratio",
    "sample_hits_count",
    "is_special_category_art9",
    "confidence",
    "rules_version",
]


def export_shadow_scan_to_csv(record: dict[str, Any]) -> str:
    """Exporta hallazgos agregados de Shadow Data (sin PII cruda) en CSV UTF-8 con BOM."""
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=SHADOW_CSV_HEADERS, lineterminator="\n")
    writer.writeheader()

    for col in record.get("column_findings", []):
        row = {
            "scan_id": record.get("scan_id", ""),
            "filename_sanitized": record.get("filename_sanitized", ""),
            "file_format": record.get("file_format", ""),
            "sheet_name": col.get("sheet_name", ""),
            "column_name": col.get("column_name", ""),
            "detected_pii_types": col.get("detected_pii_types", []),
            "inferred_rat_category": col.get("inferred_rat_category", ""),
            "detection_method": col.get("detection_method", ""),
            "match_ratio": col.get("match_ratio", 0.0),
            "sample_hits_count": col.get("sample_hits_count", 0),
            "is_special_category_art9": col.get("is_special_category_art9", False),
            "confidence": col.get("confidence", ""),
            "rules_version": record.get("rules_version", ""),
        }
        writer.writerow({k: sanitize_csv_cell(v) for k, v in row.items()})

    return "\ufeff" + buffer.getvalue()


def export_shadow_scan_to_markdown(record: dict[str, Any]) -> str:
    """Genera informe auditable de un escaneo de Shadow Data (cero valores crudos)."""
    col_findings = record.get("column_findings", [])
    shd_findings = record.get("shadow_findings", [])

    lines = [
        f"# Informe Shadow Data — `{record.get('scan_id', '')}`",
        "",
        f"- **Archivo (saneado):** `{record.get('filename_sanitized', '')}` ({record.get('file_format', '')})",
        f"- **SHA-256:** `{record.get('file_sha256', '')}`",
        f"- **Fecha (UTC):** `{record.get('scanned_at_utc', '')}`",
        f"- **Filas muestreadas / columnas:** `{record.get('rows_sampled', 0)}` / `{record.get('columns_analyzed', 0)}`",
        f"- **Departamento / RAT vinculado:** `{record.get('department_declared') or '—'}` / `{record.get('linked_rat_id') or '—'}`",
        f"- **Versión de reglas:** `{record.get('rules_version', '')}`",
        f"- **Disposición DPO:** `{record.get('dpo_disposition', 'pending')}`",
        "",
        "## 1. Columnas con Indicios PII (solo metadatos agregados)",
        "",
    ]

    if not col_findings:
        lines.append("_No se detectaron columnas con indicios de datos personales._")
    else:
        lines.extend(
            [
                "| Hoja | Columna | Tipos PII | Categoría RAT | Método | Ratio | Art. 9 | Confianza |",
                "| :--- | :--- | :--- | :--- | :--- | ---: | :--- | :--- |",
            ]
        )
        for col in col_findings:
            lines.append(
                "| "
                + " | ".join(
                    [
                        _escape_md_cell(col.get("sheet_name", "")),
                        _escape_md_cell(col.get("column_name", "")),
                        _escape_md_cell(col.get("detected_pii_types", [])),
                        _escape_md_cell(col.get("inferred_rat_category", "")),
                        _escape_md_cell(col.get("detection_method", "")),
                        f"{float(col.get('match_ratio', 0.0)):.2f}",
                        _escape_md_cell(bool(col.get("is_special_category_art9", False))),
                        _escape_md_cell(col.get("confidence", "")),
                    ]
                )
                + " |"
            )

    lines.extend(["", "## 2. Hallazgos Frente al RAT Oficial (R-SHD-*)", ""])
    if not shd_findings:
        lines.append("_Sin hallazgos ni desviaciones frente al RAT._")
    else:
        lines.extend(
            [
                "| Regla | Severidad | Columna | Categoría | Referencia | Explicación | Revisión Humana |",
                "| :--- | :--- | :--- | :--- | :--- | :--- | :--- |",
            ]
        )
        for f in shd_findings:
            lines.append(
                "| "
                + " | ".join(
                    [
                        _escape_md_cell(f.get("rule_triggered", "")),
                        _escape_md_cell(f.get("severity", "")),
                        _escape_md_cell(f.get("column_name") or "—"),
                        _escape_md_cell(f.get("inferred_category", "")),
                        _escape_md_cell(f.get("legal_ref", "")),
                        _escape_md_cell(f.get("explanation", "")),
                        "Requerida",
                    ]
                )
                + " |"
            )

    lines.append("")
    return "\n".join(lines)


INCIDENT_CSV_HEADERS = [
    "incident_id",
    "title",
    "source_system",
    "containment_status",
    "risk_level",
    "total_score",
    "clock_id",
    "regime",
    "obligation_name",
    "applies",
    "status",
    "remaining_hours",
    "trigger_timestamp_utc",
    "due_at_utc",
    "extension_or_exception_note",
]


def export_incident_to_csv(evaluated: dict[str, Any]) -> str:
    """Exporta un expediente de incidente y sus relojes normativos en CSV UTF-8 con BOM."""
    ticket = evaluated.get("ticket", {})
    risk = evaluated.get("risk_breakdown", {})
    deadlines = evaluated.get("deadlines", [])
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=INCIDENT_CSV_HEADERS, lineterminator="\n")
    writer.writeheader()

    for clock in deadlines:
        row = {
            "incident_id": ticket.get("incident_id", ""),
            "title": ticket.get("title", ""),
            "source_system": ticket.get("source_system", ""),
            "containment_status": ticket.get("containment_status", ""),
            "risk_level": risk.get("risk_level", ""),
            "total_score": risk.get("total_score", 0.0),
            "clock_id": clock.get("clock_id", ""),
            "regime": clock.get("regime", ""),
            "obligation_name": clock.get("obligation_name", ""),
            "applies": clock.get("applies", False),
            "status": clock.get("status", ""),
            "remaining_hours": "" if clock.get("remaining_hours") is None else clock.get("remaining_hours"),
            "trigger_timestamp_utc": clock.get("trigger_timestamp_utc") or "",
            "due_at_utc": clock.get("due_at_utc") or "",
            "extension_or_exception_note": clock.get("extension_or_exception_note") or "",
        }
        writer.writerow({k: sanitize_csv_cell(v) for k, v in row.items()})

    return "\ufeff" + buffer.getvalue()


def export_incident_to_markdown(evaluated: dict[str, Any]) -> str:
    """Genera informe auditable SOC ↔ DPO con matriz ENISA/AEPD, relojes y cruce RAT."""
    ticket = evaluated.get("ticket", {})
    risk = evaluated.get("risk_breakdown", {})
    deadlines = evaluated.get("deadlines", [])
    rat_checks = evaluated.get("rat_cross_checks", [])
    decisions = evaluated.get("decisions", [])

    lines = [
        f"# Expediente SOC ↔ DPO — `{ticket.get('incident_id', '')}`",
        "",
        f"- **Título:** {ticket.get('title', '')}",
        f"- **Origen / Estado:** `{ticket.get('source_system', '')}` / `{ticket.get('containment_status', '')}`",
        f"- **Detección técnica (UTC):** `{ticket.get('detected_at_utc', '')}`",
        f"- **Constancia RGPD (UTC):** `{ticket.get('controller_awareness_at_utc') or 'Pendiente'}`",
        f"- **Constancia NIS2 (UTC):** `{ticket.get('nis2_significant_awareness_at_utc') or 'Pendiente'}`",
        f"- **Afectados estimados:** `{ticket.get('estimated_affected_subjects', 0)}`",
        "",
        "## 1. Matriz de Riesgo Explicable ENISA / AEPD",
        "",
        f"- **DPC:** `{risk.get('dpc_score', 0)}` · **EI:** `{risk.get('ei_score', 0)}` · **CB:** `{risk.get('cb_score', 0)}`",
        f"- **Score total:** `{risk.get('total_score', 0)}` → **`{risk.get('risk_level', '')}`**",
        "",
    ]
    for exp in risk.get("factor_explanations", []):
        lines.append(f"- {exp}")

    lines.extend(
        [
            "",
            "## 2. Relojes Normativos Condicionales (24h CSIRT / 72h AEPD)",
            "",
            "| Reloj | Régimen | Obligación | Aplica | Estado | Horas rest. | Nota / Excepción |",
            "| :--- | :--- | :--- | :--- | :--- | ---: | :--- |",
        ]
    )
    for clock in deadlines:
        rem = "—" if clock.get("remaining_hours") is None else f"{clock['remaining_hours']:.1f}h"
        lines.append(
            "| "
            + " | ".join(
                [
                    _escape_md_cell(clock.get("clock_id", "")),
                    _escape_md_cell(clock.get("regime", "")),
                    _escape_md_cell(clock.get("obligation_name", "")),
                    _escape_md_cell(bool(clock.get("applies", False))),
                    _escape_md_cell(clock.get("status", "")),
                    rem,
                    _escape_md_cell(clock.get("extension_or_exception_note") or "—"),
                ]
            )
            + " |"
        )

    lines.extend(["", "## 3. Cruce Art. 32 con el RAT Oficial", ""])
    if not rat_checks:
        lines.append("_Sin tratamientos RAT vinculados._")
    else:
        for check in rat_checks:
            lines.append(
                f"- **`{check.get('rat_id', '')}`**: "
                + (
                    "no encontrado en el RAT."
                    if not check.get("rat_found")
                    else f"controles ausentes: `{', '.join(check.get('missing_controls', [])) or 'ninguno'}` — {check.get('note', '')}"
                )
            )

    lines.extend(["", "## 4. Decisiones SOC / DPO (append-only)", ""])
    if not decisions:
        lines.append("_Pendiente de validación humana registrada._")
    else:
        for dec in decisions:
            lines.append(
                f"- `{dec.get('decided_at_utc', '')}` · **{dec.get('decided_by', '')}** ({dec.get('role', '')}) "
                f"— AEPD: `{dec.get('notify_aepd')}`, CSIRT: `{dec.get('notify_csirt_nis2')}`, "
                f"Afectados: `{dec.get('notify_data_subjects')}` — {dec.get('rationale', '')}"
            )

    lines.append("")
    return "\n".join(lines)
