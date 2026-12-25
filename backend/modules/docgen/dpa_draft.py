from typing import Any

from backend.modules.docgen.layered_notice import DOCGEN_RULES_VERSION, HUMAN_REVIEW_BANNER
from backend.modules.rat_grc.models import TreatmentActivity
from backend.modules.vendors.models import VendorProcessor
from backend.modules.vendors.security_posture import VendorSecurityPostureRecord
from backend.modules.vendors.tia import TIAAssessmentResult


def build_dpa_draft_data(
    *,
    vendor: VendorProcessor,
    linked_activities: list[TreatmentActivity],
    latest_tia: TIAAssessmentResult | None,
    security_posture: VendorSecurityPostureRecord | None,
) -> dict[str, Any]:
    """Construye deterministamente un borrador de DPA (Art. 28.3 RGPD) y Anexo I."""
    chk = vendor.art28_clauses_checklist
    categories = sorted({c for act in linked_activities for c in act.data_categories})
    subjects = sorted({s for act in linked_activities for s in act.data_subjects})
    rat_summary = ", ".join(f"{a.id} ({a.name})" for a in linked_activities) or "Pendiente de vincular"

    if vendor.international_transfer:
        safeguard = vendor.transfer_safeguard or (
            latest_tia.input_snapshot.transfer_mechanism if latest_tia else "pendiente de definir"
        )
        transfer_clause = (
            f"Se declaran transferencias internacionales hacia {vendor.country} y/o subencargados "
            f"fuera del EEE bajo salvaguarda: {safeguard}."
        )
    else:
        transfer_clause = (
            "El tratamiento se realiza en el Espacio Económico Europeo (EEE). "
            "Cualquier transferencia futura requerirá autorización previa por escrito y garantía Art. 44-49 RGPD."
        )

    if security_posture is not None:
        certs = []
        if security_posture.iso_27001_certified:
            certs.append("ISO/IEC 27001")
        if security_posture.soc2_type2_certified:
            certs.append("SOC 2 Type II")
        if security_posture.ens_certified_level != "none":
            certs.append(f"ENS {security_posture.ens_certified_level}")
        sec_clause = (
            f"El Encargado aplicará medidas Art. 32 RGPD. Certificaciones declaradas: "
            f"{', '.join(certs) or 'ninguna'}. Soporte SSO/MFA: "
            f"{'Sí' if security_posture.supports_sso_mfa else 'Pendiente'}."
        )
    else:
        sec_clause = "El Encargado aplicará las medidas técnicas y organizativas exigidas por el Art. 32 RGPD."

    clauses = [
        {
            "number": "1",
            "title": "Objeto y duración del encargo",
            "body": (
                f"Prestación de servicios de '{vendor.service_category}' por {vendor.name} ({vendor.country}). "
                f"Tratamientos vinculados: {rat_summary}."
            ),
        },
        {
            "number": "2",
            "title": "Categorías de datos y colectivos afectados",
            "body": (
                f"Categorías: {', '.join(categories) or 'A concretar'}. "
                f"Colectivos: {', '.join(subjects) or 'A concretar'}."
            ),
        },
        {
            "number": "3",
            "title": "Instrucciones documentadas y confidencialidad (Art. 28.3.a y b)",
            "body": (
                "El Encargado tratará los datos únicamente siguiendo instrucciones documentadas del "
                "Responsable y garantizará el compromiso de confidencialidad de las personas autorizadas."
            ),
        },
        {
            "number": "4",
            "title": "Seguridad del tratamiento (Art. 28.3.c / Art. 32 RGPD)",
            "body": sec_clause,
        },
        {
            "number": "5",
            "title": "Régimen de subencargados (Art. 28.2 y 28.4)",
            "body": (
                "La autorización de subencargados queda sujeta al Anexo I adjunto y a la obligación "
                "de trasladar contractualmente las mismas garantías de protección de datos."
            ),
        },
        {
            "number": "6",
            "title": "Notificación de violaciones de seguridad (Art. 33.2 RGPD)",
            "body": (
                f"El Encargado notificará sin dilación indebida y, en todo caso, en un plazo máximo "
                f"de {chk.breach_notification_hours or 48} horas desde que tenga constancia de una brecha."
            ),
        },
        {
            "number": "7",
            "title": "Transferencias internacionales (Arts. 44-49 RGPD)",
            "body": transfer_clause,
        },
        {
            "number": "8",
            "title": "Asistencia, devolución/supresión y auditorías (Art. 28.3.e-h)",
            "body": (
                "El Encargado asistirá en la atención de derechos ARSOPOL, suprimirá o devolverá los "
                "datos al término del servicio y facilitará la información necesaria para auditorías."
            ),
        },
    ]

    annex_i = [
        {"name": sp.name, "country": sp.country, "purpose": sp.purpose}
        for sp in vendor.subprocessors
    ]

    return {
        "vendor_id": vendor.id,
        "vendor_name": vendor.name,
        "rules_version": DOCGEN_RULES_VERSION,
        "banner": HUMAN_REVIEW_BANNER,
        "clauses": clauses,
        "annex_i_subprocessors": annex_i,
        "requires_human_review": True,
    }


def render_dpa_draft_markdown(data: dict[str, Any]) -> str:
    lines = [
        f"> **{data['banner']}**",
        "",
        "# Borrador de Contrato de Encargo de Tratamiento (DPA Art. 28 RGPD)",
        f"**Encargado:** {data['vendor_name']} ({data['vendor_id']})",
        "",
    ]
    for cl in data["clauses"]:
        lines.extend([f"## Cláusula {cl['number']}. {cl['title']}", cl["body"], ""])
    lines.extend(["## Anexo I — Subencargados Autorizados", ""])
    if not data["annex_i_subprocessors"]:
        lines.append("No hay subencargados declarados.")
    else:
        lines.extend(["| Nombre | País | Finalidad |", "|---|---|---|"])
        for sp in data["annex_i_subprocessors"]:
            lines.append(f"| {sp['name']} | {sp['country']} | {sp['purpose']} |")
    return "\n".join(lines)
