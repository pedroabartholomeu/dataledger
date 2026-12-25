import html
from typing import Any

from backend.modules.rat_grc.ai_act import AIActAssessmentResult
from backend.modules.rat_grc.models import TreatmentActivity
from backend.modules.rat_grc.toms import TOMSControlsRecord
from backend.modules.retention.models import RetentionScheduleRecord
from backend.modules.vendors.models import VendorProcessor
from backend.modules.vendors.tia import TIAAssessmentResult

DOCGEN_RULES_VERSION = "1.0.0"
HUMAN_REVIEW_BANNER = (
    "Borrador determinista generado por DataLedger — Requiere revisión jurídica humana "
    "antes de su publicación o firma."
)


def build_layered_notice_data(
    *,
    activity: TreatmentActivity,
    retention_schedule: RetentionScheduleRecord | None,
    linked_vendors: list[VendorProcessor],
    tia_by_vendor: dict[str, TIAAssessmentResult],
    latest_ai_act: AIActAssessmentResult | None,
    toms_record: TOMSControlsRecord | None,
) -> dict[str, Any]:
    """Construye deterministamente 1.a Capa (Art. 11.2 LOPDGDD) y 2.a Capa (Arts. 13/14 RGPD)."""
    legitimation = activity.legal_basis
    if activity.has_special_categories:
        basis_9 = activity.special_category_basis or "Excepción Art. 9.2 pendiente de especificar"
        legitimation = f"{legitimation}. Categorías especiales (Art. 9 RGPD): {basis_9}."

    intl_vendors = [v for v in linked_vendors if v.international_transfer]
    if intl_vendors:
        tia_notes = []
        for v in intl_vendors:
            tia = tia_by_vendor.get(v.id)
            safeguard = v.transfer_safeguard or (
                tia.input_snapshot.transfer_mechanism if tia else "pendiente de documentar"
            )
            tia_notes.append(f"{v.name} ({v.country}) — garantía: {safeguard}")
        recipients_text = (
            "Encargados y destinatarios autorizados. "
            f"Transferencias internacionales: {'; '.join(tia_notes)}."
        )
    elif linked_vendors:
        recipients_text = (
            f"Encargados del tratamiento en el EEE: {', '.join(v.name for v in linked_vendors)}. "
            "No se prevén transferencias internacionales."
        )
    else:
        recipients_text = (
            "No se prevén cesiones a terceros salvo obligación legal ni transferencias internacionales."
        )

    retention_detail = activity.retention_period or "Durante la vigencia de la relación."
    if retention_schedule is not None:
        retention_detail = (
            f"{retention_schedule.active_period_label}. Posteriormente los datos permanecerán "
            f"bloqueados conforme al Art. 32 LOPDGDD durante el plazo de prescripción aplicable "
            f"({retention_schedule.prescription_basis}, {retention_schedule.prescription_years} años)."
        )
    else:
        retention_detail += (
            " Una vez finalizada la finalidad, los datos se bloquearán conforme al Art. 32 LOPDGDD."
        )

    if latest_ai_act is not None and latest_ai_act.input_snapshot.uses_ai_system:
        ai_detail = (
            f"Se emplea el sistema de IA '{latest_ai_act.input_snapshot.ai_system_name or 'declarado'}' "
            f"(nivel EU AI Act: {latest_ai_act.risk_tier}). "
            f"Supervisión humana definida: {'Sí' if latest_ai_act.input_snapshot.human_oversight_defined else 'Pendiente'}."
        )
    else:
        ai_detail = "No constan decisiones automatizadas ni sistemas de IA que produzcan efectos jurídicos significativos."

    if toms_record is not None:
        applied = []
        if toms_record.encryption_at_rest:
            applied.append("cifrado en reposo")
        if toms_record.encryption_in_transit:
            applied.append("cifrado en tránsito")
        if toms_record.mfa_enforced:
            applied.append("MFA obligatorio")
        if toms_record.least_privilege_rbac:
            applied.append("RBAC")
        if toms_record.immutable_backups:
            applied.append("copias inmutables")
        if toms_record.access_logging:
            applied.append("registro de accesos")
        toms_detail = (
            f"Categoría ENS de referencia: {toms_record.ens_category_reference}. "
            f"Medidas clave: {', '.join(applied) or 'en definición'}."
        )
    else:
        toms_detail = "Se aplican medidas técnicas y organizativas acordes al Art. 32 RGPD."

    layer_1: list[dict[str, str]] = [
        {"field": "Responsable del tratamiento", "value": f"{activity.controller_name} ({activity.controller_contact})"},
        {"field": "Finalidad", "value": activity.purpose},
        {"field": "Legitimación", "value": legitimation},
        {"field": "Destinatarios", "value": recipients_text},
        {
            "field": "Derechos",
            "value": (
                "Puede ejercer sus derechos ARSOPOL (acceso, rectificación, supresión, oposición, "
                f"limitación y portabilidad) en {activity.controller_contact}."
            ),
        },
        {
            "field": "Información adicional",
            "value": "Consulte la información detallada (2.ª capa) y su derecho a reclamar ante la AEPD (www.aepd.es).",
        },
    ]

    layer_2: list[dict[str, str]] = [
        {"section": "Identidad y contacto DPO", "content": activity.dpo_contact or activity.controller_contact},
        {
            "section": "Categorías de datos y colectivos",
            "content": (
                f"Colectivos: {', '.join(activity.data_subjects) or '-'}. "
                f"Categorías: {', '.join(activity.data_categories) or '-'}."
            ),
        },
        {"section": "Conservación y bloqueo (Art. 32 LOPDGDD)", "content": retention_detail},
        {"section": "Decisiones automatizadas / IA", "content": ai_detail},
        {"section": "Seguridad (Art. 32 RGPD)", "content": toms_detail},
        {
            "section": "Autoridad de control",
            "content": "Agencia Española de Protección de Datos (AEPD), www.aepd.es.",
        },
    ]

    return {
        "activity_id": activity.id,
        "activity_name": activity.name,
        "rules_version": DOCGEN_RULES_VERSION,
        "banner": HUMAN_REVIEW_BANNER,
        "has_special_categories": activity.has_special_categories,
        "has_international_transfers": bool(intl_vendors),
        "uses_ai": bool(latest_ai_act and latest_ai_act.input_snapshot.uses_ai_system),
        "layer_1": layer_1,
        "layer_2": layer_2,
        "requires_human_review": True,
    }


def render_layered_notice_html(data: dict[str, Any]) -> str:
    """Renderiza la 1.a Capa en HTML semántico escapado sin scripts ni CDNs."""
    rows = "\n".join(
        f'    <tr><th scope="row">{html.escape(r["field"])}</th><td>{html.escape(r["value"])}</td></tr>'
        for r in data["layer_1"]
    )
    banner = html.escape(data["banner"])
    title = html.escape(f"Información básica sobre protección de datos — {data['activity_name']}")
    return (
        f"<!-- {banner} -->\n"
        '<section class="dataledger-layered-notice">\n'
        f"  <h3>{title}</h3>\n"
        '  <table border="1" cellpadding="6" cellspacing="0">\n'
        "    <tbody>\n"
        f"{rows}\n"
        "    </tbody>\n"
        "  </table>\n"
        "</section>\n"
    )


def render_layered_notice_markdown(data: dict[str, Any]) -> str:
    lines = [
        f"> **{data['banner']}**",
        "",
        f"# Información por Capas — {data['activity_name']} ({data['activity_id']})",
        "",
        "## 1.ª Capa (Art. 11.2 LOPDGDD)",
        "",
        "| Apartado | Información |",
        "|---|---|",
    ]
    for row in data["layer_1"]:
        lines.append(f"| **{row['field']}** | {row['value']} |")
    lines.extend(["", "## 2.ª Capa (Arts. 13/14 RGPD)", ""])
    for sec in data["layer_2"]:
        lines.extend([f"### {sec['section']}", sec["content"], ""])
    return "\n".join(lines)
