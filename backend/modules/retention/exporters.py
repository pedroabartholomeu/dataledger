import csv
import io
from typing import Any

from reportlab.lib.units import mm
from reportlab.platypus import Spacer

from backend.core.exporters import sanitize_csv_cell
from backend.core.pdf_exporter import (
    build_pdf_document,
    make_data_table,
    make_kv_table,
    make_paragraph,
    make_section_heading,
)


def export_retention_to_csv(items: list[dict[str, Any]]) -> str:
    buf = io.StringIO()
    buf.write("\ufeff")
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow(
        [
            "activity_id",
            "activity_name",
            "lifecycle_state",
            "active_period_label",
            "next_block_review_utc",
            "prescription_basis",
            "prescription_years",
            "scheduled_deletion_utc",
            "custodian_role",
            "alert_status",
            "certificates_count",
        ]
    )
    for item in items:
        sch = item.get("schedule") or {}
        ev = item.get("evaluation") or {}
        writer.writerow(
            [
                sanitize_csv_cell(item.get("activity_id", "")),
                sanitize_csv_cell(item.get("activity_name", "")),
                sanitize_csv_cell(sch.get("lifecycle_state", "")),
                sanitize_csv_cell(sch.get("active_period_label", "")),
                sanitize_csv_cell(sch.get("next_block_review_utc") or ""),
                sanitize_csv_cell(sch.get("prescription_basis", "")),
                sanitize_csv_cell(sch.get("prescription_years", "")),
                sanitize_csv_cell(sch.get("scheduled_deletion_utc") or ""),
                sanitize_csv_cell(sch.get("custodian_role", "")),
                sanitize_csv_cell(ev.get("alert_status", "")),
                sanitize_csv_cell(item.get("certificates_count", 0)),
            ]
        )
    return buf.getvalue()


def build_retention_schedule_pdf(
    items: list[dict[str, Any]],
    workspace_name: str,
    rules_version: str,
) -> bytes:
    flowables: list[Any] = [
        make_section_heading(f"Calendario de Retencion y Bloqueo Art. 32 LOPDGDD ({len(items)})"),
    ]
    if not items:
        flowables.append(make_paragraph("No hay calendarios registrados en este workspace."))
    else:
        rows = [
            [
                it.get("activity_id"),
                it.get("activity_name"),
                (it.get("schedule") or {}).get("lifecycle_state", "sin configurar"),
                str((it.get("schedule") or {}).get("next_block_review_utc") or "-")[:10],
                f"{(it.get('schedule') or {}).get('prescription_basis', '-')} ({(it.get('schedule') or {}).get('prescription_years', '-')}a)",
                str((it.get("schedule") or {}).get("scheduled_deletion_utc") or "-")[:10],
                (it.get("evaluation") or {}).get("alert_status", "-"),
            ]
            for it in items
        ]
        flowables.append(
            make_data_table(
                headers=[
                    "RAT ID",
                    "Tratamiento",
                    "Estado",
                    "Hito Bloqueo",
                    "Prescripcion",
                    "Hito Supresion",
                    "Alerta",
                ],
                rows=rows,
                col_widths=[22 * mm, 66 * mm, 34 * mm, 28 * mm, 42 * mm, 28 * mm, 49 * mm],
            )
        )
    return build_pdf_document(
        title="Calendario de Retencion y Bloqueo (Art. 32 LOPDGDD)",
        subtitle="Control determinista de doble hito: uso activo -> bloqueo -> supresion definitiva.",
        workspace_name=workspace_name,
        rules_version=rules_version,
        payload_for_hash=items,
        flowables=flowables,
        landscape_mode=True,
    )


def build_retention_certificate_pdf(
    cert: dict[str, Any],
    activity_name: str,
    workspace_name: str,
    rules_version: str,
) -> bytes:
    is_block = cert.get("cert_type") == "block_art32"
    title = (
        f"Acta de Bloqueo de Datos (Art. 32 LOPDGDD): {cert.get('cert_id')}"
        if is_block
        else f"Acta de Supresion Definitiva: {cert.get('cert_id')}"
    )
    flowables: list[Any] = [
        make_section_heading("1. Datos del acta de evidencia"),
        make_kv_table(
            [
                ("ID Acta", cert.get("cert_id")),
                ("Tratamiento", f"{cert.get('activity_id')} - {activity_name}"),
                ("Tipo de actuacion", "Bloqueo Art. 32 LOPDGDD" if is_block else "Supresion definitiva"),
                ("Fecha ejecucion (UTC)", str(cert.get("executed_at_utc", ""))[:19].replace("T", " ")),
                ("Rol ejecutor", cert.get("executed_by_role")),
                ("Metodo tecnico aplicado", cert.get("technical_method")),
                ("Alcance (sin PII)", cert.get("scope_summary")),
                ("Observaciones", cert.get("notes") or "-"),
            ],
            col_widths=[56 * mm, 126 * mm],
        ),
        Spacer(1, 3 * mm),
        make_section_heading("2. Garantia legal"),
        make_paragraph(
            "Los datos bloqueados conforme al Art. 32 de la LOPDGDD quedan identificados y reservados "
            "unicamente a disposicion de jueces, tribunales, Ministerio Fiscal o administraciones "
            "competentes durante el plazo de prescripcion aplicable."
            if is_block
            else "Se certifica la ejecucion de la supresion definitiva sobre los soportes activos y "
            "de respaldo cubiertos por el alcance descrito, sin perjuicio de verificacion humana."
        ),
    ]
    return build_pdf_document(
        title=title,
        subtitle="Evidencia auditable generada por DataLedger y sellada en el Libro Mayor SHA-256.",
        workspace_name=workspace_name,
        rules_version=rules_version,
        payload_for_hash=cert,
        flowables=flowables,
        landscape_mode=False,
    )
