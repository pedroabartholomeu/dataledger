from typing import Literal

from reportlab.lib.units import mm
from reportlab.platypus import Spacer

from backend.core.pdf_exporter import (
    STYLE_MONO,
    build_pdf_document,
    make_kv_table,
    make_paragraph,
    make_section_heading,
)
from backend.modules.dsar_ops.models import DSARRequest
from backend.modules.dsar_ops.rules import DSAR_RULES_VERSION, evaluate_dsar_request
from backend.modules.rat_grc.models import TreatmentActivity

DSARResponseTemplateType = Literal["ack", "grant", "extension_2m", "partial_denial_block_art32"]

RIGHT_ES_LABELS = {
    "access": "Acceso (Art. 15 RGPD)",
    "rectification": "Rectificación (Art. 16 RGPD)",
    "erasure": "Supresión (Art. 17 RGPD)",
    "restriction": "Limitación del tratamiento (Art. 18 RGPD)",
    "portability": "Portabilidad (Art. 20 RGPD)",
    "objection": "Oposición (Art. 21 RGPD)",
}

TEMPLATE_TITLES: dict[DSARResponseTemplateType, str] = {
    "ack": "Acuse de recibo (Art. 12.3 RGPD)",
    "grant": "Estimación de solicitud ARSOPOL",
    "extension_2m": "Prórroga motivada (+2 meses — Art. 12.3 RGPD)",
    "partial_denial_block_art32": "Denegación parcial por Deber de Bloqueo (Art. 32 LOPDGDD)",
}


def build_dsar_response_document(
    request: DSARRequest,
    template: DSARResponseTemplateType,
    rat_activities: list[TreatmentActivity],
) -> dict[str, str | bool]:
    """Genera una plantilla jurídica 100% determinista en español (sin LLMs ni PII real)."""
    evaluation, _ = evaluate_dsar_request(request, rat_activities)
    right_label = RIGHT_ES_LABELS.get(request.right_type.value, request.right_type.value.upper())
    title = TEMPLATE_TITLES[template]
    header = (
        f"REFERENCIA DE EXPEDIENTE: {request.request_id}\n"
        f"DERECHO SOLICITADO: {right_label}\n"
        f"FECHA DE RECEPCIÓN: {request.received_at.isoformat()}\n"
        f"PLAZO BASE (1 MES): {evaluation.base_due_date.isoformat()}\n"
        f"PLAZO EFECTIVO: {evaluation.effective_due_date.isoformat()}\n"
        f"AVISO: Borrador determinista sujeto a revisión humana y firma del DPO.\n"
        + "-" * 64
        + "\n\n"
    )

    if template == "ack":
        body = (
            f"Estimado/a titular (Ref. {request.requester_ref}):\n\n"
            f"Acusamos recibo de su solicitud de ejercicio del derecho de {right_label}, "
            f"registrada en fecha {request.received_at.isoformat()} bajo el expediente {request.request_id}.\n\n"
            f"Conforme al artículo 12.3 del RGPD (Reglamento UE 2016/679), le responderemos sin dilación "
            f"indebida y, en todo caso, en el plazo máximo de un (1) mes desde la recepción "
            f"(fecha límite inicial: {evaluation.base_due_date.isoformat()}).\n\n"
            "En caso de necesitar verificación adicional de su identidad conforme al artículo 12.6 RGPD, "
            "se lo comunicaremos por este mismo canal.\n"
        )
        legal_ref = "Art. 12.3 y 12.6 RGPD"
    elif template == "grant":
        body = (
            f"Estimado/a titular (Ref. {request.requester_ref}):\n\n"
            f"En respuesta a su solicitud de {right_label} (expediente {request.request_id}, recibida el "
            f"{request.received_at.isoformat()}), le comunicamos que ha sido ESTIMADA íntegramente.\n\n"
            "Se han ejecutado las actuaciones correspondientes en nuestros sistemas afectados "
            f"(departamento responsable: {request.department_assigned}). Si el ejercicio de su derecho "
            "requiere entrega de información adicional o copia portable, se adjunta por canal seguro.\n\n"
            "Le recordamos que, si considera que sus derechos no han sido atendidos debidamente, "
            "puede presentar una reclamación ante la Agencia Española de Protección de Datos (www.aepd.es).\n"
        )
        legal_ref = f"{right_label} / Art. 12 RGPD"
    elif template == "extension_2m":
        body = (
            f"Estimado/a titular (Ref. {request.requester_ref}):\n\n"
            f"En relación con su solicitud de {right_label} (expediente {request.request_id}, recibida el "
            f"{request.received_at.isoformat()}), le notificamos que, al amparo del artículo 12.3 del RGPD, "
            "se acuerda una PRÓRROGA de dos (2) meses adicionales para la resolución definitiva.\n\n"
            "Motivo de la prórroga: complejidad técnica de la localización/extracción de registros y/o "
            "elevado número de solicitudes concurrentes en tramitación.\n\n"
            f"La nueva fecha límite efectiva de respuesta queda fijada en {evaluation.effective_due_date.isoformat()}.\n\n"
            "Dispone del derecho a presentar una reclamación ante la Agencia Española de Protección de Datos (www.aepd.es).\n"
        )
        legal_ref = "Art. 12.3 RGPD (Prórroga +2 meses)"
    else:
        body = (
            f"Estimado/a titular (Ref. {request.requester_ref}):\n\n"
            f"En atención a su solicitud de {right_label} (expediente {request.request_id}, recibida el "
            f"{request.received_at.isoformat()}), le comunicamos la ESTIMACIÓN PARCIAL con aplicación "
            "del DEBER DE BLOQUEO previsto en el artículo 32 de la LOPDGDD (Ley Orgánica 3/2018).\n\n"
            "1. Los datos personales han sido retirados del uso operativo ordinario y de cualquier finalidad comercial o de gestión activa.\n"
            "2. Conforme al artículo 32.1 LOPDGDD y al artículo 17.3.e RGPD, los registros estrictamente necesarios "
            "permanecerán BLOQUEADOS, aislados y a disposición exclusiva de jueces, tribunales, Ministerio Fiscal "
            "o Administraciones Públicas competentes durante los plazos legales de prescripción (fiscal 4 años, "
            "civil 5 años o mercantil 6 años, según corresponda).\n"
            "3. Transcurridos dichos plazos, se procederá a su supresión definitiva con emisión de acta interna.\n\n"
            "Si discrepa de esta resolución, puede presentar reclamación ante la Agencia Española de Protección de Datos (www.aepd.es).\n"
        )
        legal_ref = "Art. 32 LOPDGDD / Art. 17.3.e RGPD"

    footer = (
        "\nAtentamente,\n"
        "Oficina del Delegado de Protección de Datos (DPO)\n"
        "[Pendiente de revisión y firma antes del envío]\n"
    )
    markdown = f"# {title}\n\n```text\n{header}{body}{footer}```\n"
    return {
        "request_id": request.request_id,
        "template": template,
        "title": title,
        "legal_ref": legal_ref,
        "body_text": header + body + footer,
        "markdown": markdown,
        "requires_human_review": True,
    }


def build_dsar_response_pdf(
    doc: dict[str, str | bool],
    workspace_name: str,
) -> bytes:
    flowables = [
        make_section_heading("Datos de la respuesta"),
        make_kv_table(
            [
                ("Expediente", str(doc["request_id"])),
                ("Plantilla", str(doc["title"])),
                ("Referencia legal", str(doc["legal_ref"])),
                ("Supervisión humana", "Obligatoria antes del envío (DPO)"),
            ],
            [48 * mm, 134 * mm],
        ),
        Spacer(1, 3 * mm),
        make_section_heading("Borrador determinista de contestación"),
        make_paragraph(str(doc["body_text"]), style=STYLE_MONO),
    ]
    return build_pdf_document(
        title=f"Respuesta DSAR — {doc['request_id']}",
        subtitle=str(doc["title"]),
        workspace_name=workspace_name,
        rules_version=DSAR_RULES_VERSION,
        payload_for_hash=doc,
        flowables=flowables,
    )
