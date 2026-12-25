from typing import Any

from reportlab.lib.units import mm
from reportlab.platypus import Spacer

from backend.core.pdf_exporter import (
    build_pdf_document,
    make_kv_table,
    make_paragraph,
    make_section_heading,
)
from backend.modules.incidents.art34_exemption import Art34ExemptionResult
from backend.modules.incidents.models import (
    ENISARiskBreakdown,
    RegulatoryDeadline,
    SecurityIncidentTicket,
)

NOTIFICATION_MAPPER_VERSION = "1.0.0"
NOTIFICATION_BANNER = (
    "Bloques deterministas generados por DataLedger — Revisar y validar antes de presentar "
    "en Sede Electrónica AEPD o INCIBE-CERT."
)


def build_notification_blocks(
    ticket: SecurityIncidentTicket,
    risk: ENISARiskBreakdown,
    deadlines: list[RegulatoryDeadline],
    latest_art34: Art34ExemptionResult | None,
) -> dict[str, Any]:
    """Mapea datos del incidente a bloques copiables para Sede AEPD (72h) e INCIBE-NIS2 (24h)."""
    cia_flags = []
    if ticket.cia_impact.confidentiality:
        cia_flags.append("Confidencialidad")
    if ticket.cia_impact.integrity:
        cia_flags.append("Integridad")
    if ticket.cia_impact.availability:
        cia_flags.append("Disponibilidad")
    cia_text = ", ".join(cia_flags) or "Sin determinar"

    rgpd_clock = next((d for d in deadlines if d.clock_id == "RGPD-72H"), None)
    nis2_clock = next((d for d in deadlines if d.clock_id == "NIS2-24H"), None)

    art34_text = (
        f"Evaluación {latest_art34.eval_id}: {latest_art34.outcome} (decisión DPO: {latest_art34.dpo_decision})."
        if latest_art34
        else "Evaluación Art. 34.3.a pendiente de registrar."
    )

    aepd_72h = [
        {
            "number": "1",
            "title": "Identificación del incidente y fase de notificación",
            "content": (
                f"Referencia interna: {ticket.incident_id} — {ticket.title}. "
                f"Sistema origen: {ticket.source_system}. "
                f"Estado reloj 72h: {rgpd_clock.status if rgpd_clock else 'N/A'} "
                f"(vence: {rgpd_clock.due_at_utc.isoformat() if rgpd_clock and rgpd_clock.due_at_utc else 'pendiente de constancia'}). "
                "Fase: Notificación inicial (o complementaria escalonada Art. 33.4)."
            ),
        },
        {
            "number": "2",
            "title": "Cronología y tipología de impacto CIA",
            "content": (
                f"Detección técnica (UTC): {ticket.detected_at_utc.isoformat()}. "
                f"Constancia responsable (UTC): {ticket.controller_awareness_at_utc.isoformat() if ticket.controller_awareness_at_utc else 'Pendiente'}. "
                f"Dimensiones afectadas: {cia_text}."
            ),
        },
        {
            "number": "3",
            "title": "Categorías de datos y colectivos afectados",
            "content": (
                f"Categorías: {', '.join(ticket.affected_data_categories) or 'Pendiente de precisar'}. "
                f"Categorías especiales Art. 9: {'Sí' if ticket.has_special_categories_art9 else 'No'}. "
                f"Menores: {'Sí' if ticket.involves_minors else 'No'}. "
                f"Titulares estimados: {ticket.estimated_affected_subjects}."
            ),
        },
        {
            "number": "4",
            "title": "Valoración de riesgo ENISA/AEPD y decisión Art. 34",
            "content": (
                f"Nivel de riesgo: {risk.risk_level} (puntuación {risk.total_score:.2f}). "
                f"Intencionalidad maliciosa: {'Sí' if ticket.malicious_intent else 'No'}. "
                f"{art34_text}"
            ),
        },
        {
            "number": "5",
            "title": "Medidas de contención y mitigación",
            "content": (
                f"Estado de contención: {ticket.containment_status}. "
                f"Resumen técnico (sin PII): {ticket.technical_summary or 'En investigación por SOC.'}"
            ),
        },
    ]

    incibe_nis2_24h = [
        {
            "number": "1",
            "title": "Clasificación de severidad e impacto operativo",
            "content": (
                f"Incidente {ticket.incident_id} ({ticket.title}). "
                f"Ámbito NIS2: {'Sí' if ticket.entity_in_nis2_scope else 'No'}. "
                f"Disrupción significativa del servicio: {'Sí' if ticket.is_significant_service_disruption else 'No'}. "
                f"Estado reloj 24h CSIRT: {nis2_clock.status if nis2_clock else 'N/A'}."
            ),
        },
        {
            "number": "2",
            "title": "Indicios de acción maliciosa o ilícita",
            "content": (
                f"Indicios maliciosos declarados: {'Sí — requiere reporte temprano Art. 23 NIS2' if ticket.malicious_intent else 'No confirmados en esta fase'}. "
                f"Impacto CIA: {cia_text}."
            ),
        },
        {
            "number": "3",
            "title": "Posible impacto transfronterizo o en servicios esenciales",
            "content": (
                f"Tratamientos RAT vinculados: {', '.join(ticket.linked_rat_ids) or 'Ninguno'}. "
                "Confirmar alcance transfronterizo y dependencias de cadena de suministro con CISO."
            ),
        },
        {
            "number": "4",
            "title": "Contención inmediata y punto de contacto técnico",
            "content": (
                f"Estado actual: {ticket.containment_status}. "
                f"Resumen SOC: {ticket.technical_summary or 'Sin resumen adicional'}. "
                "Contacto técnico: Oficina CISO / DPO (completar teléfono/correo oficial al enviar)."
            ),
        },
    ]

    return {
        "incident_id": ticket.incident_id,
        "rules_version": NOTIFICATION_MAPPER_VERSION,
        "banner": NOTIFICATION_BANNER,
        "aepd_72h": aepd_72h,
        "incibe_nis2_24h": incibe_nis2_24h,
        "requires_human_review": True,
    }


def render_notification_blocks_markdown(data: dict[str, Any]) -> str:
    lines = [
        f"> **{data['banner']}**",
        "",
        f"# Bloques de Notificación — {data['incident_id']}",
        "",
        "## Sede Electrónica AEPD (Art. 33 RGPD — 72h)",
        "",
    ]
    for blk in data["aepd_72h"]:
        lines.extend([f"### {blk['number']}. {blk['title']}", blk["content"], ""])
    lines.extend(["## Alerta Temprana INCIBE-CERT / CCN-CERT (NIS2 Art. 23 — 24h)", ""])
    for blk in data["incibe_nis2_24h"]:
        lines.extend([f"### {blk['number']}. {blk['title']}", blk["content"], ""])
    return "\n".join(lines)


def build_notification_blocks_pdf(data: dict[str, Any], workspace_name: str) -> bytes:
    flowables: list[Any] = [
        make_paragraph(data["banner"]),
        Spacer(1, 2 * mm),
        make_section_heading("Sede Electrónica AEPD (Art. 33 RGPD — 72h)"),
        make_kv_table(
            [(f"{b['number']}. {b['title']}", b["content"]) for b in data["aepd_72h"]],
            col_widths=[56 * mm, 126 * mm],
        ),
        Spacer(1, 3 * mm),
        make_section_heading("Alerta Temprana INCIBE-CERT / CCN-CERT (NIS2 — 24h)"),
        make_kv_table(
            [(f"{b['number']}. {b['title']}", b["content"]) for b in data["incibe_nis2_24h"]],
            col_widths=[56 * mm, 126 * mm],
        ),
    ]
    return build_pdf_document(
        title=f"Bloques de Notificación AEPD / INCIBE: {data['incident_id']}",
        subtitle="Mapeo determinista para copia asistida sin PII real.",
        workspace_name=workspace_name,
        rules_version=data["rules_version"],
        payload_for_hash=data,
        flowables=flowables,
        landscape_mode=False,
    )
