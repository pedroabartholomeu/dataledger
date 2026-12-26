from datetime import date, timedelta
from typing import Any, Literal

from pydantic import BaseModel

from backend.modules.capa.models import CAPAActionCreate
from backend.modules.capa.repository import SQLiteCAPARepository
from backend.modules.rat_grc.models import LegalBasisArt6, PurposeLegalBasis, TreatmentActivity
from backend.modules.rat_grc.repository import RATRepository
from backend.modules.retention.models import RetentionScheduleRecord
from backend.modules.retention.repository import SQLiteRetentionRepository
from backend.modules.vendors.models import Art28Checklist, SubprocessorItem, VendorProcessor
from backend.modules.vendors.repository import VendorRepository

PRODUCTIVITY_VERSION = "1.0.0"
StarterKitProfile = Literal["pyme", "ecommerce", "clinic", "saas"]


class StarterKitInput(BaseModel):
    profile: StarterKitProfile = "pyme"
    has_employees: bool = True
    has_web_newsletter: bool = True
    has_cctv: bool = False
    has_health_art9: bool = False
    has_non_eea_saas: bool = False
    uses_ai: bool = False


class StarterKitResult(BaseModel):
    profile: StarterKitProfile
    created_rat_ids: list[str]
    created_retention_ids: list[str]
    created_vendor_ids: list[str]
    created_capa_ids: list[str]
    requires_human_review: bool = True


def _next_id(existing: list[str], prefix: str) -> str:
    max_num = 0
    for item_id in existing:
        if item_id.startswith(prefix):
            try:
                max_num = max(max_num, int(item_id.removeprefix(prefix)))
            except ValueError:
                continue
    return f"{prefix}{max_num + 1:03d}"


def build_rat_templates(reference_date: date | None = None) -> list[dict[str, Any]]:
    today = reference_date or date.today()
    return [
        {
            "template_id": "tpl-payroll",
            "title": "Nóminas y RRHH",
            "category": "Recursos Humanos",
            "summary": "Gestión de contratos laborales, nóminas, bajas y Seguridad Social.",
            "activity": TreatmentActivity(
                id="TPL-TMP",
                name="Nóminas y Gestión de RRHH",
                department="Recursos Humanos",
                purpose_bases=[
                    PurposeLegalBasis(purpose="Gestión laboral y nóminas", legal_basis_code=LegalBasisArt6.CONTRACT),
                    PurposeLegalBasis(purpose="Obligaciones fiscales y Seguridad Social", legal_basis_code=LegalBasisArt6.LEGAL_OBLIGATION),
                ],
                data_subjects=["Empleados"],
                data_categories=["Identificativos", "Bancarios", "Laborales y fiscales"],
                recipients=["TGSS", "AEAT", "Asesoría laboral"],
                involves_financial_data=True,
                retention_period="4–5 años (normativa laboral y fiscal)",
                last_reviewed_at=today,
                implemented_controls=["CTRL-RBAC", "CTRL-BACKUP", "CTRL-ENC-TRANSIT", "CTRL-MFA"],
            ).model_dump(mode="json"),
        },
        {
            "template_id": "tpl-clients",
            "title": "Clientes y Facturación",
            "category": "Administración",
            "summary": "Alta de clientes, ejecución contractual, cobros y facturación.",
            "activity": TreatmentActivity(
                id="TPL-TMP",
                name="Clientes y Facturación",
                department="Administración y Finanzas",
                purpose_bases=[
                    PurposeLegalBasis(purpose="Prestación del servicio contratado", legal_basis_code=LegalBasisArt6.CONTRACT),
                    PurposeLegalBasis(purpose="Conservación mercantil y tributaria", legal_basis_code=LegalBasisArt6.LEGAL_OBLIGATION),
                ],
                data_subjects=["Clientes", "Representantes legales"],
                data_categories=["Identificativos", "Contacto", "Facturación y pagos"],
                recipients=["AEAT", "Entidades bancarias"],
                involves_financial_data=True,
                retention_period="6 años (Código de Comercio)",
                last_reviewed_at=today,
                implemented_controls=["CTRL-RBAC", "CTRL-BACKUP", "CTRL-ENC-TRANSIT"],
            ).model_dump(mode="json"),
        },
        {
            "template_id": "tpl-cctv",
            "title": "Videovigilancia",
            "category": "Seguridad",
            "summary": "Cámaras de seguridad en accesos e instalaciones (Art. 22 LOPDGDD).",
            "activity": TreatmentActivity(
                id="TPL-TMP",
                name="Videovigilancia (Art. 22 LOPDGDD)",
                department="Seguridad y Operaciones",
                purpose_bases=[
                    PurposeLegalBasis(purpose="Seguridad de personas y bienes", legal_basis_code=LegalBasisArt6.LEGITIMATE_INTEREST),
                ],
                data_subjects=["Empleados", "Visitantes"],
                data_categories=["Imagen y vídeo"],
                recipients=["Fuerzas y Cuerpos de Seguridad (requerimiento)"],
                retention_period="30 días máximo (Art. 22.3 LOPDGDD)",
                last_reviewed_at=today,
                implemented_controls=["CTRL-RBAC", "CTRL-ENC-REST"],
            ).model_dump(mode="json"),
        },
        {
            "template_id": "tpl-recruitment",
            "title": "Selección de Personal",
            "category": "Recursos Humanos",
            "summary": "Evaluación de candidaturas y bolsa de empleo con consentimiento.",
            "activity": TreatmentActivity(
                id="TPL-TMP",
                name="Selección de Personal",
                department="Recursos Humanos",
                purpose_bases=[
                    PurposeLegalBasis(purpose="Gestión del proceso de selección", legal_basis_code=LegalBasisArt6.CONTRACT),
                    PurposeLegalBasis(purpose="Conservación del CV para futuras vacantes", legal_basis_code=LegalBasisArt6.CONSENT),
                ],
                data_subjects=["Candidatos"],
                data_categories=["Identificativos", "Académicos y profesionales"],
                recipients=["Responsables de contratación"],
                retention_period="12 meses desde cierre del proceso",
                last_reviewed_at=today,
                implemented_controls=["CTRL-RBAC", "CTRL-ENC-TRANSIT"],
            ).model_dump(mode="json"),
        },
        {
            "template_id": "tpl-newsletter",
            "title": "Newsletter / Marketing",
            "category": "Marketing",
            "summary": "Envío de boletines y comunicaciones comerciales (Art. 21 LSSI).",
            "activity": TreatmentActivity(
                id="TPL-TMP",
                name="Newsletter y Comunicaciones Comerciales (LSSI)",
                department="Marketing y Ventas",
                purpose_bases=[
                    PurposeLegalBasis(purpose="Envío de boletines promocionales", legal_basis_code=LegalBasisArt6.CONSENT),
                ],
                data_subjects=["Suscriptores", "Clientes"],
                data_categories=["Identificativos", "Contacto"],
                recipients=["Plataforma de email marketing"],
                retention_period="Hasta revocación del consentimiento",
                last_reviewed_at=today,
                implemented_controls=["CTRL-RBAC", "CTRL-ENC-TRANSIT"],
            ).model_dump(mode="json"),
        },
    ]


def build_vendor_templates(reference_date: date | None = None) -> list[dict[str, Any]]:
    today = reference_date or date.today()
    base_chk = Art28Checklist(
        documented_instructions=True,
        confidentiality_commitment=True,
        security_art32=True,
        subprocessor_authorization=True,
        dsar_and_breach_assistance=True,
        breach_notification_hours=48,
        deletion_or_return_on_exit=True,
        audit_rights=True,
    )
    return [
        {
            "template_id": "tpl-m365",
            "title": "Microsoft 365",
            "category": "Productividad Cloud",
            "summary": "Suite ofimática y correo corporativo (UE con soporte global EU-US DPF).",
            "vendor": VendorProcessor(
                id="VND-TMP",
                name="Microsoft Ireland Operations Ltd. (M365)",
                service_category="Productividad Cloud",
                country="IE",
                processing_locations=["IE", "NL", "US"],
                dpa_status="in_negotiation",
                last_assessed_at=today,
                subprocessors=[SubprocessorItem(name="Microsoft Corp.", country="US", purpose="Soporte y telemetría")],
                art28_clauses_checklist=base_chk,
                international_transfer=True,
                transfer_safeguard="EU-US Data Privacy Framework / SCC",
                criticality="high",
            ).model_dump(mode="json"),
        },
        {
            "template_id": "tpl-gws",
            "title": "Google Workspace",
            "category": "Productividad Cloud",
            "summary": "Correo, almacenamiento y colaboración en la nube.",
            "vendor": VendorProcessor(
                id="VND-TMP",
                name="Google Cloud EMEA Ltd. (Workspace)",
                service_category="Productividad Cloud",
                country="IE",
                processing_locations=["IE", "US"],
                dpa_status="in_negotiation",
                last_assessed_at=today,
                subprocessors=[SubprocessorItem(name="Google LLC", country="US", purpose="Infraestructura y soporte")],
                art28_clauses_checklist=base_chk,
                international_transfer=True,
                transfer_safeguard="EU-US Data Privacy Framework / SCC",
                criticality="high",
            ).model_dump(mode="json"),
        },
        {
            "template_id": "tpl-aws",
            "title": "Amazon Web Services (AWS)",
            "category": "Infraestructura Cloud",
            "summary": "Alojamiento cloud, bases de datos y backups (región UE recomendada).",
            "vendor": VendorProcessor(
                id="VND-TMP",
                name="Amazon Web Services EMEA SARL",
                service_category="Infraestructura Cloud",
                country="LU",
                processing_locations=["ES", "IE", "DE", "US"],
                dpa_status="in_negotiation",
                last_assessed_at=today,
                subprocessors=[SubprocessorItem(name="Amazon Web Services Inc.", country="US", purpose="Soporte técnico")],
                art28_clauses_checklist=base_chk,
                international_transfer=True,
                transfer_safeguard="EU-US Data Privacy Framework / SCC",
                criticality="high",
            ).model_dump(mode="json"),
        },
        {
            "template_id": "tpl-mailchimp",
            "title": "Mailchimp (Intuit)",
            "category": "Email Marketing",
            "summary": "Envío de newsletters y campañas comerciales desde EE. UU.",
            "vendor": VendorProcessor(
                id="VND-TMP",
                name="The Rocket Science Group LLC (Mailchimp)",
                service_category="Email Marketing",
                country="US",
                processing_locations=["US"],
                dpa_status="missing",
                last_assessed_at=today,
                subprocessors=[SubprocessorItem(name="Intuit Inc.", country="US", purpose="Plataforma corporativa")],
                art28_clauses_checklist=Art28Checklist(documented_instructions=True, security_art32=True, breach_notification_hours=72),
                international_transfer=True,
                transfer_safeguard=None,
                criticality="medium",
            ).model_dump(mode="json"),
        },
        {
            "template_id": "tpl-holded",
            "title": "Holded",
            "category": "ERP / Facturación",
            "summary": "Contabilidad, facturación y RRHH alojado en la UE (España).",
            "vendor": VendorProcessor(
                id="VND-TMP",
                name="Holded Technologies S.L.",
                service_category="ERP / Facturación",
                country="ES",
                processing_locations=["ES", "IE"],
                dpa_status="in_negotiation",
                last_assessed_at=today,
                subprocessors=[],
                art28_clauses_checklist=base_chk,
                international_transfer=False,
                criticality="medium",
            ).model_dump(mode="json"),
        },
    ]


def apply_starter_kit(
    data: StarterKitInput,
    *,
    rat_repo: RATRepository,
    ret_repo: SQLiteRetentionRepository,
    vendor_repo: VendorRepository,
    capa_repo: SQLiteCAPARepository,
    reference_date: date | None = None,
) -> StarterKitResult:
    """Genera borradores base RAT, Retención Art. 32, Proveedor y CAPA en 1 clic."""
    today = reference_date or date.today()
    created_rats: list[str] = []
    created_rets: list[str] = []
    created_vendors: list[str] = []
    created_capas: list[str] = []

    specs: list[tuple[str, str, str, list[PurposeLegalBasis], bool, str, str, int]] = []
    if data.has_employees:
        specs.append((
            "RRHH y Nóminas", "Recursos Humanos", "5 años (laboral/fiscal)",
            [PurposeLegalBasis(purpose="Gestión laboral y nóminas", legal_basis_code=LegalBasisArt6.CONTRACT)],
            False, "laboral_4y", "Vigencia del contrato laboral", 4,
        ))
    if data.has_web_newsletter:
        specs.append((
            "Web, Newsletter y Captación (LSSI)", "Marketing", "Hasta revocación",
            [PurposeLegalBasis(purpose="Comunicaciones comerciales", legal_basis_code=LegalBasisArt6.CONSENT)],
            False, "administrativo_3y", "Hasta baja del suscriptor", 3,
        ))
    if data.has_cctv:
        specs.append((
            "Videovigilancia (Art. 22 LOPDGDD)", "Seguridad", "30 días máximo",
            [PurposeLegalBasis(purpose="Seguridad de instalaciones", legal_basis_code=LegalBasisArt6.LEGITIMATE_INTEREST)],
            False, "custom", "30 días naturales", 1,
        ))
    if data.has_health_art9 or data.profile == "clinic":
        specs.append((
            "Historiales Clínicos y Salud (Art. 9)", "Clínico / Salud", "5 años desde alta (Ley 41/2002)",
            [PurposeLegalBasis(purpose="Asistencia sanitaria", legal_basis_code=LegalBasisArt6.CONTRACT)],
            True, "civil_5y", "Relación asistencial activa", 5,
        ))
    if data.profile == "ecommerce":
        specs.append((
            "Pedidos y Facturación E-commerce", "Comercio Electrónico", "6 años (mercantil)",
            [PurposeLegalBasis(purpose="Ejecución de compra y facturación", legal_basis_code=LegalBasisArt6.CONTRACT)],
            False, "mercantil_6y", "Tramitación y garantía de pedido", 6,
        ))
    if data.profile == "saas":
        specs.append((
            "Plataforma SaaS y Cuentas de Usuario", "Producto / IT", "Vigencia del contrato",
            [PurposeLegalBasis(purpose="Prestación del servicio SaaS", legal_basis_code=LegalBasisArt6.CONTRACT)],
            False, "civil_5y", "Suscripción activa", 5,
        ))
    if data.uses_ai:
        specs.append((
            "Sistema de Asistencia / Analítica IA", "Innovación / IT", "12 meses (logs anonimizados)",
            [PurposeLegalBasis(purpose="Soporte operativo con IA", legal_basis_code=LegalBasisArt6.LEGITIMATE_INTEREST)],
            False, "administrativo_3y", "Uso operativo del modelo", 3,
        ))

    existing_rats = rat_repo.list_all()
    existing_rat_ids = [a.id for a in existing_rats]
    existing_names = {a.name.lower() for a in existing_rats}

    for name, dept, ret_label, purposes, is_special, p_basis, active_lbl, p_years in specs:
        if name.lower() in existing_names:
            continue
        rat_id = _next_id(existing_rat_ids, "RAT-SK-")
        existing_rat_ids.append(rat_id)
        act = TreatmentActivity(
            id=rat_id,
            name=name,
            department=dept,
            purpose_bases=purposes,
            has_special_categories=is_special,
            special_category_basis="Art. 9.2.h RGPD" if is_special else None,
            international_transfers=data.has_non_eea_saas,
            transfer_destinations=["US"] if data.has_non_eea_saas else [],
            transfer_mechanism="Pendiente de validar (TIA)" if data.has_non_eea_saas else None,
            retention_period=ret_label,
            last_reviewed_at=today,
            implemented_controls=["CTRL-RBAC", "CTRL-ENC-TRANSIT"],
            dpo_validated=False,
        )
        rat_repo.upsert(act)
        created_rats.append(rat_id)

        ret_repo.upsert_schedule(
            RetentionScheduleRecord(
                activity_id=rat_id,
                active_period_label=active_lbl,
                next_block_review_utc=(today + timedelta(days=180)).isoformat(),
                prescription_basis=p_basis,  # type: ignore[arg-type]
                prescription_years=p_years,
                scheduled_deletion_utc=(today + timedelta(days=365 * p_years)).isoformat(),
                lifecycle_state="active",
                custodian_role="Legal",
                notes="Calendario inicial generado por Starter Kit.",
            )
        )
        created_rets.append(rat_id)

    if data.has_non_eea_saas:
        existing_vids = [v.id for v in vendor_repo.list_all()]
        vid = _next_id(existing_vids, "VND-SK-")
        vendor_repo.upsert(
            VendorProcessor(
                id=vid,
                name="Proveedor SaaS externo (EEE no — revisar)",
                service_category="SaaS / Cloud",
                country="US",
                linked_rat_ids=created_rats[:2],
                dpa_status="missing",
                last_assessed_at=today,
                international_transfer=True,
                criticality="high",
            )
        )
        created_vendors.append(vid)
        capa = capa_repo.create(
            CAPAActionCreate(
                title=f"Completar DPA Art. 28 y TIA Schrems II para {vid}",
                description="El Starter Kit declaró herramientas SaaS fuera del EEE.",
                source_module="vendors",
                source_entity_id=vid,
                severity="critical",
                owner_role="DPO",
                due_date_utc=(today + timedelta(days=30)).isoformat(),
            )
        )
        created_capas.append(capa.capa_id)

    if data.uses_ai and created_rats:
        capa = capa_repo.create(
            CAPAActionCreate(
                title="Clasificar sistema de IA (EU AI Act) y completar cribado EIPD",
                description="El Starter Kit declaró el uso de sistemas de IA.",
                source_module="ai_act",
                source_entity_id=created_rats[-1],
                severity="high",
                owner_role="DPO",
                due_date_utc=(today + timedelta(days=21)).isoformat(),
            )
        )
        created_capas.append(capa.capa_id)

    if data.has_health_art9 or data.profile == "clinic":
        capa = capa_repo.create(
            CAPAActionCreate(
                title="Completar EIPD Art. 35 y validar controles de cifrado para datos de salud",
                description="Tratamiento con categorías especiales (Art. 9 RGPD).",
                source_module="dpia",
                source_entity_id=created_rats[0] if created_rats else "STARTER-KIT",
                severity="critical",
                owner_role="DPO",
                due_date_utc=(today + timedelta(days=15)).isoformat(),
            )
        )
        created_capas.append(capa.capa_id)

    if created_rats:
        capa = capa_repo.create(
            CAPAActionCreate(
                title=f"Revisar y validar con DPO los {len(created_rats)} tratamientos del Starter Kit",
                description="Ajustar bases legales, destinatarios y medidas TOMs Art. 32.",
                source_module="rat",
                source_entity_id="STARTER-KIT",
                severity="medium",
                owner_role="DPO",
                due_date_utc=(today + timedelta(days=14)).isoformat(),
            )
        )
        created_capas.append(capa.capa_id)

    return StarterKitResult(
        profile=data.profile,
        created_rat_ids=created_rats,
        created_retention_ids=created_rets,
        created_vendor_ids=created_vendors,
        created_capa_ids=created_capas,
    )
