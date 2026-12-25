import csv
import io

from reportlab.lib.units import mm
from reportlab.platypus import Spacer

from backend.core.exporters import sanitize_csv_cell
from backend.core.pdf_exporter import (
    build_pdf_document,
    make_data_table,
    make_section_heading,
)
from backend.modules.crosswalk.models import CrosswalkMatrixResult

STATUS_LABELS = {
    "covered": "Cubierto",
    "partial": "Parcial",
    "gap": "Brecha",
    "not_applicable": "N/A",
}


def export_crosswalk_to_csv(matrix: CrosswalkMatrixResult) -> str:
    """Exporta la matriz multinormativa en CSV con BOM UTF-8 y sanitización de fórmulas."""
    buf = io.StringIO()
    writer = csv.writer(buf, delimiter=";")
    writer.writerow(
        [
            "ID",
            "Dominio",
            "Control",
            "Estado",
            "Cobertura %",
            "Evidencias",
            "Marcos y Articulos",
            "Resumen de Brechas",
            "Ruta UI",
        ]
    )
    for c in matrix.controls:
        refs = " | ".join(f"{m.framework}: {m.reference}" for m in c.mapped_frameworks)
        writer.writerow(
            [
                sanitize_csv_cell(c.control_id),
                sanitize_csv_cell(c.domain),
                sanitize_csv_cell(c.title),
                sanitize_csv_cell(STATUS_LABELS.get(c.status, c.status)),
                sanitize_csv_cell(f"{c.coverage_pct:.1f}"),
                sanitize_csv_cell(str(c.evidence_count)),
                sanitize_csv_cell(refs),
                sanitize_csv_cell(c.open_gaps_summary),
                sanitize_csv_cell(c.target_route),
            ]
        )
    return "\ufeff" + buf.getvalue()


def build_crosswalk_pdf(matrix: CrosswalkMatrixResult, workspace_name: str) -> bytes:
    """Genera informe PDF horizontal con madurez por marco y los 16 controles."""
    content_w = 269 * mm
    flowables = [
        make_section_heading(
            f"1. Madurez por marco normativo (Cobertura global: {matrix.overall_coverage_pct:.1f}%)"
        ),
        make_data_table(
            ["Marco normativo", "Cobertura", "Cubiertos", "Parciales", "Brechas", "N/A", "Aplicables"],
            [
                [
                    s.label,
                    f"{s.coverage_pct:.1f}%",
                    str(s.covered_count),
                    str(s.partial_count),
                    str(s.gap_count),
                    str(s.not_applicable_count),
                    str(s.applicable_total),
                ]
                for s in matrix.framework_scores
            ],
            [69 * mm, 32 * mm, 32 * mm, 32 * mm, 32 * mm, 32 * mm, 40 * mm],
        ),
        Spacer(1, 3 * mm),
        make_section_heading("2. Matriz de 16 controles multinormativos"),
        make_data_table(
            ["ID", "Control", "Estado", "Cob.%", "Marcos / Articulos", "Brechas / Resumen"],
            [
                [
                    c.control_id,
                    f"{c.title} ({c.domain})",
                    STATUS_LABELS.get(c.status, c.status),
                    f"{c.coverage_pct:.0f}%",
                    ", ".join(f"{m.framework} {m.reference}" for m in c.mapped_frameworks),
                    c.open_gaps_summary,
                ]
                for c in matrix.controls
            ],
            [14 * mm, 58 * mm, 20 * mm, 14 * mm, 78 * mm, content_w - 184 * mm],
        ),
    ]
    return build_pdf_document(
        title="Matriz de Cobertura Multinormativa (Compliance Crosswalk)",
        subtitle="Evaluacion determinista en vivo: RGPD, LOPDGDD, NIS2, ENS y EU AI Act",
        workspace_name=workspace_name,
        rules_version=matrix.rules_version,
        payload_for_hash=matrix.model_dump(mode="json"),
        flowables=flowables,
        landscape_mode=True,
    )
