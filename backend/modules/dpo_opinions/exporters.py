import csv
import io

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
from backend.modules.dpo_opinions.models import OPINION_RULES_VERSION, DPOOpinion

RISK_LABELS = {
    "low": "Bajo",
    "medium": "Medio",
    "high": "Alto",
    "critical": "Crítico",
}

DECISION_LABELS = {
    "pending": "Pendiente",
    "accepted": "Aceptada",
    "partially_accepted": "Aceptada parcialmente",
    "rejected_risk_assumed": "Rechazada / Riesgo asumido por Dirección",
}


def export_opinions_to_csv(opinions: list[DPOOpinion]) -> str:
    buf = io.StringIO()
    buf.write("\ufeff")
    writer = csv.writer(buf)
    writer.writerow(
        [
            "ID",
            "Fecha",
            "Departamento",
            "Asunto / Proyecto",
            "Riesgo",
            "Referencia Legal",
            "RAT Vinculados",
            "Proveedores Vinculados",
            "Decisión Dirección",
            "Fecha Decisión",
            "Riesgo Alto Asumido",
            "Recomendación DPO",
            "Justificación Dirección",
        ]
    )
    for op in opinions:
        writer.writerow(
            [
                sanitize_csv_cell(op.opinion_id),
                sanitize_csv_cell(op.opinion_date.isoformat()),
                sanitize_csv_cell(op.requesting_department),
                sanitize_csv_cell(op.subject),
                sanitize_csv_cell(RISK_LABELS.get(op.risk_level, op.risk_level)),
                sanitize_csv_cell(op.legal_reference),
                sanitize_csv_cell(", ".join(op.linked_rat_ids)),
                sanitize_csv_cell(", ".join(op.linked_vendor_ids)),
                sanitize_csv_cell(
                    DECISION_LABELS.get(op.management_decision, op.management_decision)
                ),
                sanitize_csv_cell(
                    op.management_decision_date.isoformat()
                    if op.management_decision_date
                    else ""
                ),
                "SI" if op.is_high_risk_assumed else "NO",
                sanitize_csv_cell(op.dpo_recommendation),
                sanitize_csv_cell(op.management_rationale),
            ]
        )
    return buf.getvalue()


def build_opinion_pdf(opinion: DPOOpinion, workspace_name: str) -> bytes:
    """Genera un dictamen individual A4 firmado con SHA-256 (Art. 39.1.a / Art. 38.3 RGPD)."""
    flowables = [
        make_section_heading("1. Ficha de Asesoramiento Formal (Art. 39.1.a RGPD)"),
        make_kv_table(
            [
                ("Código de Dictamen", opinion.opinion_id),
                ("Fecha de emisión", opinion.opinion_date.isoformat()),
                ("Departamento solicitante", opinion.requesting_department),
                ("Asunto / Proyecto", opinion.subject),
                ("Nivel de riesgo identificado", RISK_LABELS.get(opinion.risk_level, opinion.risk_level)),
                ("Referencia normativa", opinion.legal_reference),
                (
                    "RAT vinculados",
                    ", ".join(opinion.linked_rat_ids) if opinion.linked_rat_ids else "Ninguno",
                ),
                (
                    "Proveedores Art. 28 vinculados",
                    ", ".join(opinion.linked_vendor_ids)
                    if opinion.linked_vendor_ids
                    else "Ninguno",
                ),
            ],
            col_widths=[56 * mm, 126 * mm],
        ),
        Spacer(1, 3 * mm),
        make_section_heading("2. Recomendación Formal del DPO"),
        make_paragraph(opinion.dpo_recommendation),
        Spacer(1, 3 * mm),
        make_section_heading("3. Resolución de Dirección y Separación de Responsabilidad (Art. 38.3 RGPD)"),
        make_kv_table(
            [
                (
                    "Decisión de Dirección",
                    DECISION_LABELS.get(opinion.management_decision, opinion.management_decision),
                ),
                (
                    "Fecha de decisión",
                    opinion.management_decision_date.isoformat()
                    if opinion.management_decision_date
                    else "Pendiente de resolución",
                ),
                (
                    "Alerta de riesgo asumido",
                    "ALERTA: Dirección asume explícitamente un riesgo Alto/Crítico frente al criterio del DPO."
                    if opinion.is_high_risk_assumed
                    else "Sin discrepancia crítica asumida.",
                ),
                (
                    "Justificación de Dirección",
                    opinion.management_rationale or "No registrada.",
                ),
            ],
            col_widths=[56 * mm, 126 * mm],
        ),
    ]
    return build_pdf_document(
        title=f"Dictamen Formal del DPO — {opinion.opinion_id}",
        subtitle=f"Asesoramiento documentado Art. 39.1.a RGPD | {opinion.subject}",
        workspace_name=workspace_name,
        rules_version=OPINION_RULES_VERSION,
        payload_for_hash=opinion.model_dump(mode="json"),
        flowables=flowables,
    )


def build_opinions_summary_pdf(opinions: list[DPOOpinion], workspace_name: str) -> bytes:
    """Resumen consolidado A4 de todos los dictámenes DPO para el Dossier AEPD."""
    assumed = sum(1 for o in opinions if o.is_high_risk_assumed)
    rows = [
        [
            o.opinion_id,
            o.opinion_date.isoformat(),
            o.requesting_department,
            o.subject,
            RISK_LABELS.get(o.risk_level, o.risk_level),
            DECISION_LABELS.get(o.management_decision, o.management_decision),
            "ALERTA" if o.is_high_risk_assumed else "Normal",
        ]
        for o in opinions
    ]
    flowables = [
        make_kv_table(
            [
                ("Total dictámenes emitidos", str(len(opinions))),
                ("Riesgos Altos/Críticos asumidos por Dirección", str(assumed)),
            ],
            col_widths=[80 * mm, 102 * mm],
        ),
        Spacer(1, 3 * mm),
        make_section_heading("Registro de Dictámenes y Resoluciones de Dirección"),
    ]
    if rows:
        flowables.append(
            make_data_table(
                ["ID", "Fecha", "Departamento", "Asunto", "Riesgo", "Decisión Dirección", "Estado"],
                rows,
                col_widths=[18 * mm, 21 * mm, 28 * mm, 44 * mm, 16 * mm, 39 * mm, 16 * mm],
            )
        )
    else:
        flowables.append(make_paragraph("No existen dictámenes DPO registrados en este workspace."))
    return build_pdf_document(
        title="Registro de Asesoramiento y Dictámenes del DPO (Art. 39.1.a RGPD)",
        subtitle="Evidencia de responsabilidad proactiva y salvaguarda de independencia del DPD (Art. 38.3 RGPD)",
        workspace_name=workspace_name,
        rules_version=OPINION_RULES_VERSION,
        payload_for_hash=[o.model_dump(mode="json") for o in opinions],
        flowables=flowables,
    )
