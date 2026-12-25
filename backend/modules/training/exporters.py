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


def export_training_to_csv(items: list[dict[str, Any]]) -> str:
    buf = io.StringIO()
    buf.write("\ufeff")
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow(
        [
            "session_id",
            "title",
            "target_group",
            "regulatory_scope",
            "delivered_at_utc",
            "next_renewal_utc",
            "attendee_count",
            "target_headcount",
            "completion_rate_pct",
            "status",
            "low_completion_warning",
            "evidence_reference",
        ]
    )
    for item in items:
        s = item["session"]
        ev = item["evaluation"]
        writer.writerow(
            [
                sanitize_csv_cell(s["session_id"]),
                sanitize_csv_cell(s["title"]),
                sanitize_csv_cell(s["target_group"]),
                sanitize_csv_cell(s["regulatory_scope"]),
                sanitize_csv_cell(s["delivered_at_utc"]),
                sanitize_csv_cell(s.get("next_renewal_utc") or ""),
                sanitize_csv_cell(s["attendee_count"]),
                sanitize_csv_cell(s["target_headcount"]),
                sanitize_csv_cell(s["completion_rate_pct"]),
                sanitize_csv_cell(ev["status"]),
                sanitize_csv_cell(ev["low_completion_warning"]),
                sanitize_csv_cell(s.get("evidence_reference") or ""),
            ]
        )
    return buf.getvalue()


def build_training_pdf(
    items: list[dict[str, Any]],
    workspace_name: str,
    rules_version: str,
) -> bytes:
    avg_cov = (
        round(sum(i["session"]["completion_rate_pct"] for i in items) / len(items), 1)
        if items
        else 0.0
    )
    expired = sum(1 for i in items if i["evaluation"]["status"] == "expired")
    flowables: list[Any] = [
        make_section_heading("Resumen de concienciacion (Art. 39.1.b RGPD)"),
        make_kv_table(
            [
                ("Sesiones registradas", len(items)),
                ("Cobertura media", f"{avg_cov:.1f}%"),
                ("Sesiones caducadas", expired),
            ],
            col_widths=[60 * mm, 209 * mm],
        ),
        Spacer(1, 3 * mm),
        make_section_heading("Detalle de sesiones (datos agregados sin PII)"),
    ]
    if not items:
        flowables.append(make_paragraph("No hay sesiones registradas en este workspace."))
    else:
        rows = [
            [
                i["session"]["session_id"],
                i["session"]["title"],
                i["session"]["target_group"],
                i["session"]["regulatory_scope"],
                str(i["session"].get("next_renewal_utc") or "-")[:10],
                f"{i['session']['attendee_count']}/{i['session']['target_headcount']} ({i['session']['completion_rate_pct']:.1f}%)",
                i["evaluation"]["status"],
            ]
            for i in items
        ]
        flowables.append(
            make_data_table(
                headers=["ID", "Titulo", "Colectivo", "Ambito", "Renovacion", "Cobertura", "Estado"],
                rows=rows,
                col_widths=[22 * mm, 76 * mm, 38 * mm, 40 * mm, 28 * mm, 37 * mm, 28 * mm],
            )
        )
    return build_pdf_document(
        title="Registro de Formacion y Concienciacion (Art. 39.1.b RGPD)",
        subtitle="Evidencia agregada de capacitacion por colectivo, sin datos personales de asistentes.",
        workspace_name=workspace_name,
        rules_version=rules_version,
        payload_for_hash=items,
        flowables=flowables,
        landscape_mode=True,
    )
