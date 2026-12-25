from datetime import date, timedelta
from typing import Literal

from backend.modules.rat_grc.models import LegalBasisArt6, PurposeLegalBasis, TreatmentActivity
from backend.modules.rat_grc.repository import SQLiteRATRepository
from backend.modules.vendors.models import Art28Checklist, SubprocessorItem, VendorProcessor
from backend.modules.vendors.repository import SQLiteVendorRepository

WORKSPACE_TEMPLATES_VERSION = "1.0.0"
WorkspaceTemplateId = Literal["empty", "spain_sme_baseline"]


def build_spain_sme_baseline(
    reference_date: date | None = None,
) -> tuple[list[TreatmentActivity], list[VendorProcessor]]:
    """Genera una plantilla determinista para Pyme/Corporativo en España (RGPD/LOPDGDD/Ley 2/2023)."""
    ref = reference_date or date.today()
    reviewed_recent = ref - timedelta(days=30)
    reviewed_mid = ref - timedelta(days=75)

    rats: list[TreatmentActivity] = [
        TreatmentActivity(
            id="RAT-BASE-01",
            name="RRHH y Nóminas",
            department="Recursos Humanos",
            purpose_bases=[
                PurposeLegalBasis(
                    purpose="Gestión de contratos laborales, nóminas y cotizaciones",
                    legal_basis_code=LegalBasisArt6.CONTRACT,
                ),
                PurposeLegalBasis(
                    purpose="Cumplimiento de obligaciones fiscales y de Seguridad Social",
                    legal_basis_code=LegalBasisArt6.LEGAL_OBLIGATION,
                ),
            ],
            data_subjects=["Empleados"],
            data_categories=["Identificativos", "Bancarios", "Laborales y fiscales"],
            recipients=["Tesorería General de la Seguridad Social", "AEAT", "Asesoría laboral"],
            involves_financial_data=True,
            retention_period="5 años (normativa laboral y fiscal)",
            last_reviewed_at=reviewed_recent,
            implemented_controls=[
                "CTRL-RBAC",
                "CTRL-BACKUP",
                "CTRL-ENC-REST",
                "CTRL-ENC-TRANSIT",
                "CTRL-MFA",
            ],
            dpo_validated=True,
        ),
        TreatmentActivity(
            id="RAT-BASE-02",
            name="Selección de Personal",
            department="Recursos Humanos",
            purpose_bases=[
                PurposeLegalBasis(
                    purpose="Evaluación de candidaturas para procesos de contratación",
                    legal_basis_code=LegalBasisArt6.CONTRACT,
                ),
                PurposeLegalBasis(
                    purpose="Conservación del CV para futuras vacantes",
                    legal_basis_code=LegalBasisArt6.CONSENT,
                ),
            ],
            data_subjects=["Candidatos"],
            data_categories=["Identificativos", "Académicos y profesionales"],
            recipients=["Dirección de RRHH", "Responsables de área"],
            retention_period="12 meses desde cierre del proceso",
            last_reviewed_at=reviewed_mid,
            implemented_controls=["CTRL-RBAC", "CTRL-ENC-TRANSIT"],
        ),
        TreatmentActivity(
            id="RAT-BASE-03",
            name="Clientes y Facturación",
            department="Administración y Finanzas",
            purpose_bases=[
                PurposeLegalBasis(
                    purpose="Prestación del servicio contratado y facturación",
                    legal_basis_code=LegalBasisArt6.CONTRACT,
                ),
                PurposeLegalBasis(
                    purpose="Conservación mercantil y tributaria de facturas",
                    legal_basis_code=LegalBasisArt6.LEGAL_OBLIGATION,
                ),
            ],
            data_subjects=["Clientes", "Representantes legales"],
            data_categories=["Identificativos", "Contacto", "Facturación y pagos"],
            recipients=["AEAT", "Entidades bancarias", "Auditoría externa"],
            involves_financial_data=True,
            retention_period="6 años (Código de Comercio / LGT)",
            last_reviewed_at=reviewed_recent,
            implemented_controls=["CTRL-RBAC", "CTRL-BACKUP", "CTRL-ENC-TRANSIT"],
        ),
        TreatmentActivity(
            id="RAT-BASE-04",
            name="Videovigilancia (Art. 22 LOPDGDD)",
            department="Seguridad y Operaciones",
            purpose_bases=[
                PurposeLegalBasis(
                    purpose="Seguridad de instalaciones, bienes y personas",
                    legal_basis_code=LegalBasisArt6.LEGITIMATE_INTEREST,
                ),
            ],
            data_subjects=["Empleados", "Visitantes"],
            data_categories=["Imagen y vídeo"],
            recipients=["Fuerzas y Cuerpos de Seguridad (bajo requerimiento)"],
            retention_period="30 días máximo (Art. 22.3 LOPDGDD)",
            last_reviewed_at=reviewed_mid,
            implemented_controls=["CTRL-RBAC", "CTRL-ENC-REST"],
        ),
        TreatmentActivity(
            id="RAT-BASE-05",
            name="Comunicaciones Comerciales (LSSI)",
            department="Marketing y Ventas",
            purpose_bases=[
                PurposeLegalBasis(
                    purpose="Envío de boletines y comunicaciones promocionales",
                    legal_basis_code=LegalBasisArt6.CONSENT,
                ),
            ],
            data_subjects=["Clientes", "Suscriptores"],
            data_categories=["Identificativos", "Correo electrónico", "Preferencias"],
            recipients=["Plataforma de email marketing"],
            international_transfers=True,
            transfer_destinations=["US"],
            transfer_mechanism="SCC Art. 46 RGPD",
            retention_period="Mientras no se revoque el consentimiento (revisión anual)",
            last_reviewed_at=reviewed_mid,
            implemented_controls=["CTRL-ENC-TRANSIT"],
        ),
        TreatmentActivity(
            id="RAT-BASE-06",
            name="Canal Ético / Informante (Ley 2/2023)",
            department="Cumplimiento y Legal",
            purpose_bases=[
                PurposeLegalBasis(
                    purpose="Recepción y tramitación de comunicaciones de cumplimiento",
                    legal_basis_code=LegalBasisArt6.LEGAL_OBLIGATION,
                ),
            ],
            data_subjects=["Empleados", "Proveedores", "Terceros informantes"],
            data_categories=["Identificativos", "Descripción de hechos", "Categorías especiales"],
            recipients=["Responsable del Sistema Interno de Información", "Autoridades competentes"],
            has_special_categories=True,
            special_category_basis="Art. 9.2.g RGPD / Ley 2/2023",
            retention_period="3 meses sin investigación / máximo 10 años (Ley 2/2023)",
            last_reviewed_at=reviewed_recent,
            implemented_controls=["CTRL-RBAC", "CTRL-ENC-REST", "CTRL-ENC-TRANSIT"],
        ),
    ]

    vendors: list[VendorProcessor] = [
        VendorProcessor(
            id="VND-BASE-01",
            name="Asesoría Laboral Iberia S.L.",
            service_category="Gestión Laboral y Fiscal",
            country="ES",
            processing_locations=["ES"],
            linked_rat_ids=["RAT-BASE-01", "RAT-BASE-03"],
            dpa_status="signed",
            dpa_signed_at=ref - timedelta(days=90),
            dpa_review_cycle_months=12,
            last_assessed_at=ref - timedelta(days=30),
            subprocessors=[],
            art28_clauses_checklist=Art28Checklist(
                documented_instructions=True,
                confidentiality_commitment=True,
                security_art32=True,
                subprocessor_authorization=True,
                dsar_and_breach_assistance=True,
                breach_notification_hours=24,
                deletion_or_return_on_exit=True,
                audit_rights=True,
            ),
            international_transfer=False,
            criticality="medium",
        ),
        VendorProcessor(
            id="VND-BASE-02",
            name="CloudCRM & Mailer Global Inc.",
            service_category="CRM y Automatización de Email",
            country="US",
            processing_locations=["US"],
            linked_rat_ids=["RAT-BASE-03", "RAT-BASE-05"],
            dpa_status="in_negotiation",
            dpa_signed_at=None,
            dpa_review_cycle_months=12,
            last_assessed_at=ref - timedelta(days=45),
            subprocessors=[
                SubprocessorItem(
                    name="AnalyticsEdge US Corp.",
                    country="US",
                    purpose="Métricas de entrega y analítica de campañas",
                )
            ],
            art28_clauses_checklist=Art28Checklist(
                documented_instructions=True,
                confidentiality_commitment=True,
                security_art32=True,
                subprocessor_authorization=False,
                dsar_and_breach_assistance=True,
                breach_notification_hours=48,
                deletion_or_return_on_exit=True,
                audit_rights=False,
            ),
            international_transfer=True,
            transfer_safeguard="SCC Art. 46 RGPD",
            transfer_documentation_ref=None,
            criticality="high",
        ),
    ]

    return rats, vendors


def apply_workspace_template(database_url: str, template: WorkspaceTemplateId) -> dict[str, int]:
    """Aplica la plantilla indicada sobre un workspace recién inicializado."""
    if template == "empty":
        return {"rat_activities": 0, "vendors": 0}

    rats, vendors = build_spain_sme_baseline()
    rat_repo = SQLiteRATRepository(database_url=database_url)
    rat_repo.init_schema()
    for rat in rats:
        rat_repo.upsert(rat)

    vendor_repo = SQLiteVendorRepository(database_url=database_url)
    vendor_repo.init_schema()
    for vendor in vendors:
        vendor_repo.upsert(vendor)

    return {"rat_activities": len(rats), "vendors": len(vendors)}
