from typing import Any

from reportlab.lib.units import mm
from reportlab.platypus import Spacer

from backend.core.pdf_exporter import (
    build_pdf_document,
    make_kv_table,
    make_paragraph,
    make_section_heading,
)


def build_dpia_full_pdf(
    result: dict[str, Any],
    activity_name: str,
    workspace_name: str,
    rules_version: str,
) -> bytes:
    """Genera el informe PDF individual de una EIPD Completa (Art. 35.7 / Art. 36 RGPD)."""
    art36_txt = (
        "SI - Consulta previa obligatoria a la AEPD (Art. 36 RGPD)"
        if result.get("prior_consultation_art36_required")
        else "No requerida"
    )
    snap = result.get("input_snapshot", {})
    controls = ", ".join(snap.get("mitigation_controls") or []) or "Ninguno"
    flowables: list[Any] = [
        make_section_heading("1. Resultado de evaluacion (Art. 35.7 / 36)"),
        make_kv_table(
            [
                ("ID evaluacion / Tratamiento", f"{result.get('assessment_id')} / {result.get('activity_id')} - {activity_name}"),
                ("Riesgo inherente", f"{result.get('inherent_score')}/16 ({result.get('inherent_level')})"),
                ("Reduccion por mitigacion", f"-{result.get('mitigation_reduction')} puntos"),
                ("Riesgo residual", f"{result.get('residual_score')}/16 ({result.get('residual_level')})"),
                ("Consulta previa Art. 36", art36_txt),
                ("Reglas disparadas", ", ".join(result.get("triggered_rules") or [])),
                ("Decision DPO", f"{result.get('dpo_decision')} ({result.get('decided_by') or '-'})"),
                ("Motivacion DPO", result.get("dpo_rationale") or "-"),
            ],
            col_widths=[56 * mm, 126 * mm],
        ),
        Spacer(1, 3 * mm),
        make_section_heading("2. Necesidad, proporcionalidad y controles"),
        make_kv_table(
            [
                ("Necesidad justificada", "Si" if snap.get("purpose_necessity_justified") else "No"),
                ("Minimizacion verificada", "Si" if snap.get("data_minimization_verified") else "No"),
                ("Conservacion proporcionada", "Si" if snap.get("retention_proportionate") else "No"),
                ("Mecanismos de derechos", "Si" if snap.get("subject_rights_mechanisms") else "No"),
                ("Controles aplicados", controls),
                ("Notas de consulta", snap.get("consultation_notes") or "-"),
            ],
            col_widths=[56 * mm, 126 * mm],
        ),
        Spacer(1, 3 * mm),
        make_section_heading("3. Explicacion determinista"),
        make_paragraph(result.get("explanation") or "-"),
    ]
    return build_pdf_document(
        title=f"EIPD Completa (Art. 35.7 RGPD): {result.get('activity_id')}",
        subtitle="Evaluacion de riesgo inherente vs. residual y obligacion de consulta previa Art. 36.",
        workspace_name=workspace_name,
        rules_version=rules_version,
        payload_for_hash=result,
        flowables=flowables,
        landscape_mode=False,
    )


def build_lia_pdf(
    result: dict[str, Any],
    activity_name: str,
    workspace_name: str,
    rules_version: str,
) -> bytes:
    """Genera el informe PDF de un Test de Ponderacion de Interes Legitimo (LIA - Art. 6.1.f)."""
    snap = result.get("input_snapshot", {})
    flowables: list[Any] = [
        make_section_heading("1. Dictamen determinista LIA (Art. 6.1.f RGPD)"),
        make_kv_table(
            [
                ("ID LIA / Tratamiento", f"{result.get('lia_id')} / {result.get('activity_id')} - {activity_name}"),
                ("Base Art. 6.1.f declarada", "Si" if result.get("basis_is_legitimate_interest") else "No"),
                ("Resultado", result.get("outcome")),
                ("Reglas disparadas", ", ".join(result.get("triggered_rules") or [])),
                ("Decision DPO", f"{result.get('dpo_decision')} ({result.get('decided_by') or '-'})"),
                ("Motivacion DPO", result.get("dpo_rationale") or "-"),
            ],
            col_widths=[56 * mm, 126 * mm],
        ),
        Spacer(1, 3 * mm),
        make_section_heading("2. Juicios de idoneidad, necesidad y proporcionalidad"),
        make_kv_table(
            [
                ("Interes especifico y real", "Si" if snap.get("legitimate_interest_specific_and_real") else "No"),
                ("Descripcion del interes", snap.get("interest_description") or "-"),
                ("Estrictamente necesario", "Si" if snap.get("strictly_necessary") else "No"),
                ("Alternativa menos intrusiva", "Si" if snap.get("less_intrusive_alternative_exists") else "No"),
                ("Expectativa razonable", "Si" if snap.get("reasonable_expectation_by_subject") else "No"),
                ("Menores o vulnerables", "Si" if snap.get("involves_vulnerable_or_minors") else "No"),
                ("Mecanismo claro de opt-out", "Si" if snap.get("clear_opt_out_mechanism") else "No"),
                ("Salvaguardas adicionales", "Si" if snap.get("additional_safeguards_applied") else "No"),
                ("Notas de salvaguardas", snap.get("safeguards_notes") or "-"),
            ],
            col_widths=[56 * mm, 126 * mm],
        ),
        Spacer(1, 3 * mm),
        make_section_heading("3. Explicacion determinista"),
        make_paragraph(result.get("explanation") or "-"),
    ]
    return build_pdf_document(
        title=f"Test de Interes Legitimo (LIA): {result.get('activity_id')}",
        subtitle="Ponderacion determinista conforme al Art. 6.1.f RGPD y directrices AEPD/CEPD.",
        workspace_name=workspace_name,
        rules_version=rules_version,
        payload_for_hash=result,
        flowables=flowables,
        landscape_mode=False,
    )
