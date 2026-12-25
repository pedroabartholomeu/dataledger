from reportlab.lib.units import mm
from reportlab.platypus import Spacer

from backend.core.pdf_exporter import (
    build_pdf_document,
    make_data_table,
    make_kv_table,
    make_paragraph,
    make_section_heading,
)
from backend.modules.privacy_gate.models import PrivacyGateAssessment

VERDICT_LABELS = {
    "fast_track_low_risk": "Via rapida (bajo riesgo / sin datos personales)",
    "conditional_approval_controls_required": "Aprobacion condicional (controles requeridos)",
    "hold_mandatory_assessments_before_launch": "En espera (Hold — evaluaciones obligatorias)",
}

DECISION_LABELS = {
    "pending": "Pendiente de decision DPO",
    "approved_to_launch": "Aprobado para lanzamiento",
    "blocked_pending_remediation": "Bloqueado hasta remediacion",
}


def build_privacy_gate_pdf(assessment: PrivacyGateAssessment, workspace_name: str) -> bytes:
    """Genera informe PDF determinista del triaje preventivo Privacy Gate Art. 25."""
    data = assessment.input_snapshot
    content_w = 182 * mm
    flowables = [
        make_section_heading("1. Resumen del proyecto y veredicto"),
        make_kv_table(
            [
                ("ID Privacy Gate", assessment.gate_id),
                ("Proyecto / iniciativa", data.project_name),
                ("Area de negocio", data.business_area),
                ("Fecha objetivo", data.target_launch_utc or "Sin definir"),
                ("Veredicto determinista", VERDICT_LABELS.get(assessment.gate_verdict, assessment.gate_verdict)),
                ("Reglas activadas", ", ".join(assessment.triggered_rules) or "Ninguna"),
                ("Decision DPO", DECISION_LABELS.get(assessment.dpo_decision, assessment.dpo_decision)),
                ("Motivacion DPO", assessment.dpo_rationale or "-"),
            ],
            [52 * mm, content_w - 52 * mm],
        ),
        Spacer(1, 3 * mm),
        make_section_heading("2. Senales de triaje (Art. 25 RGPD)"),
        make_kv_table(
            [
                ("Trata datos personales", "Si" if data.processes_personal_data else "No"),
                ("Categorias especiales o menores", "Si" if data.involves_special_categories_or_minors else "No"),
                ("Base legitimadora candidata", data.legal_basis_candidate),
                ("Proveedor externo / SaaS", "Si" if data.uses_external_vendor_or_saas else "No"),
                ("Proveedor y pais", f"{data.vendor_name_candidate or '-'} ({data.vendor_country_code})"),
                ("Perfilado o monitorizacion a gran escala", "Si" if data.involves_profiling_or_large_scale_monitoring else "No"),
                ("Usa IA o decisiones automatizadas", "Si" if data.uses_ai_or_automated_decisions else "No"),
                ("Retencion prolongada de datos", "Si" if data.long_term_data_retention else "No"),
                ("Servicio operativo critico (NIS2/ENS)", "Si" if data.handles_critical_operational_service else "No"),
            ],
            [72 * mm, content_w - 72 * mm],
        ),
        Spacer(1, 3 * mm),
        make_section_heading("3. Obligaciones exigibles"),
    ]

    if assessment.required_obligations:
        rows = [
            [
                "BLOQUEANTE" if ob.blocking else "Condicional",
                ob.title,
                ob.legal_ref,
                ob.rationale,
            ]
            for ob in assessment.required_obligations
        ]
        flowables.append(
            make_data_table(
                ["Tipo", "Obligacion", "Referencia", "Justificacion"],
                rows,
                [24 * mm, 46 * mm, 40 * mm, content_w - 110 * mm],
            )
        )
    else:
        flowables.append(
            make_paragraph("No se identificaron obligaciones RGPD adicionales (via rapida documentada).")
        )

    if assessment.provisioned_entities:
        pe = assessment.provisioned_entities
        flowables.extend(
            [
                Spacer(1, 3 * mm),
                make_section_heading("4. Borradores provisionados en el workspace"),
                make_kv_table(
                    [
                        ("RAT creado", pe.rat_activity_id or "-"),
                        ("Proveedor creado", pe.vendor_id or "-"),
                        ("Calendario retencion", pe.retention_activity_id or "-"),
                        ("Acciones CAPA creadas", ", ".join(pe.capa_ids) or "-"),
                        ("Fecha de provision", pe.provisioned_at_utc or "-"),
                    ],
                    [52 * mm, content_w - 52 * mm],
                ),
            ]
        )

    return build_pdf_document(
        title=f"Informe Privacy Gate {assessment.gate_id} (Art. 25 RGPD)",
        subtitle=f"Iniciativa: {data.project_name} | Evaluacion preventiva desde el diseno",
        workspace_name=workspace_name,
        rules_version=assessment.rules_version,
        payload_for_hash=assessment.model_dump(mode="json"),
        flowables=flowables,
    )
