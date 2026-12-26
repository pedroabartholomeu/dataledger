import json
from datetime import UTC, date, datetime
from pathlib import Path

from backend.core.audit_ledger import SQLiteAuditLedgerRepository, record_ledger_event
from backend.core.workspaces import DEFAULT_WORKSPACE, WorkspaceManager
from backend.modules.annual_report.snapshots import (
    SQLiteAuditSnapshotRepository,
    capture_workspace_metrics,
)
from backend.modules.capa.models import CAPAActionCreate
from backend.modules.capa.repository import SQLiteCAPARepository
from backend.modules.dpo_opinions.models import (
    DPOOpinionCreate,
    DPOOpinionDecisionUpdate,
)
from backend.modules.dpo_opinions.repository import SQLiteDPOOpinionRepository
from backend.modules.dsar_ops.models import DSARRequest
from backend.modules.dsar_ops.repository import SQLiteDSARRepository
from backend.modules.dsar_ops.rules import evaluate_dsar_request
from backend.modules.evidence_vault.models import EvidenceVaultItem
from backend.modules.evidence_vault.repository import SQLiteEvidenceVaultRepository
from backend.modules.evidence_vault.storage import save_evidence_file
from backend.modules.fine_estimator.models import (
    AggravatingFactors,
    FineSimulationInput,
    MitigatingFactors,
)
from backend.modules.fine_estimator.repository import SQLiteFineEstimatorRepository
from backend.modules.fine_estimator.rules import evaluate_edpb_fine
from backend.modules.incidents.art34_exemption import (
    Art34ExemptionInput,
    evaluate_art34_exemption,
)
from backend.modules.incidents.models import SecurityIncidentTicket
from backend.modules.incidents.repository import SQLiteIncidentRepository
from backend.modules.incidents.risk import compute_enisa_risk
from backend.modules.privacy_gate.models import PrivacyGateAssessment, PrivacyGateInput
from backend.modules.privacy_gate.repository import SQLitePrivacyGateRepository
from backend.modules.privacy_gate.rules import (
    PRIVACY_GATE_RULES_VERSION,
    evaluate_privacy_gate,
)
from backend.modules.rat_grc.ai_act import AIActAssessmentInput
from backend.modules.rat_grc.ai_act_rules import evaluate_ai_act_assessment
from backend.modules.rat_grc.dpia import DPIAScreeningInput
from backend.modules.rat_grc.dpia_full import DPIAFullInput, RiskDimensionScore
from backend.modules.rat_grc.dpia_full_rules import evaluate_dpia_full
from backend.modules.rat_grc.dpia_rules import evaluate_dpia_screening
from backend.modules.rat_grc.lia import LIAAssessmentInput
from backend.modules.rat_grc.lia_rules import evaluate_lia_assessment
from backend.modules.rat_grc.models import TreatmentActivity
from backend.modules.rat_grc.repository import SQLiteRATRepository
from backend.modules.rat_grc.risk_repository import SQLiteRATRiskRepository
from backend.modules.rat_grc.rules import evaluate_treatment_compliance
from backend.modules.rat_grc.toms import TOMSControlsRecord
from backend.modules.retention.models import RetentionCertificateCreate, RetentionScheduleRecord
from backend.modules.retention.repository import SQLiteRetentionRepository
from backend.modules.training.models import TrainingSessionCreate
from backend.modules.training.repository import SQLiteTrainingRepository
from backend.modules.vendors.models import VendorProcessor
from backend.modules.vendors.repository import SQLiteVendorRepository
from backend.modules.vendors.rules import evaluate_vendor_compliance
from backend.modules.vendors.security_posture import VendorSecurityPostureRecord
from backend.modules.vendors.tia import TIAAssessmentInput
from backend.modules.vendors.tia_rules import evaluate_vendor_tia


def main():
    sample_file = Path("sample_data/demo_company_profile.json")
    data = json.loads(sample_file.read_text(encoding="utf-8"))

    manager = WorkspaceManager()
    demo_db_url = manager.get_workspace_database_url(DEFAULT_WORKSPACE)
    rat_repo = SQLiteRATRepository(database_url=demo_db_url)
    rat_repo.init_schema()
    rat_activities: list[TreatmentActivity] = []

    print(f"Cargando Modo Demo en workspace '{DEFAULT_WORKSPACE}' para: {data['company']['name']}")
    for item in data["rat_activities"]:
        activity = TreatmentActivity.model_validate(item)
        rat_repo.upsert(activity)
        rat_activities.append(activity)
        findings = evaluate_treatment_compliance(activity)
        print(f" - {activity.id} | {activity.name} -> {len(findings)} hallazgos detectados")

    incidents_file = Path("sample_data/demo_incidents.json")
    if incidents_file.exists():
        inc_data = json.loads(incidents_file.read_text(encoding="utf-8"))
        inc_repo = SQLiteIncidentRepository(database_url=demo_db_url)
        inc_repo.init_schema()
        print("Cargando tickets demo SOC ↔ DPO:")
        for item in inc_data["incidents"]:
            ticket = SecurityIncidentTicket.model_validate(item)
            inc_repo.upsert(ticket)
            risk = compute_enisa_risk(ticket)
            print(f" - {ticket.incident_id} | riesgo={risk.risk_level} (score={risk.total_score:.2f})")

    dsar_file = Path("sample_data/demo_dsar.json")
    if dsar_file.exists():
        dsar_data = json.loads(dsar_file.read_text(encoding="utf-8"))
        dsar_repo = SQLiteDSARRepository(database_url=demo_db_url)
        dsar_repo.init_schema()
        print("Cargando solicitudes demo DSAR (ARSOPOL):")
        for item in dsar_data["dsar_requests"]:
            req = DSARRequest.model_validate(item)
            dsar_repo.upsert(req)
            ev, alerts = evaluate_dsar_request(req, rat_activities)
            print(f" - {req.request_id} | {req.right_type.value} | sla={ev.sla_status} | alertas={len(alerts)}")

    vendors_file = Path("sample_data/demo_vendors.json")
    if vendors_file.exists():
        vendors_data = json.loads(vendors_file.read_text(encoding="utf-8"))
        vendor_repo = SQLiteVendorRepository(database_url=demo_db_url)
        vendor_repo.init_schema()
        print("Cargando encargados demo Art. 28 RGPD:")
        loaded_vendors: dict[str, VendorProcessor] = {}
        for item in vendors_data["vendors"]:
            vendor = VendorProcessor.model_validate(item)
            vendor_repo.upsert(vendor)
            loaded_vendors[vendor.id] = vendor
            sigs = evaluate_vendor_compliance(vendor, rat_activities)
            print(f" - {vendor.id} | {vendor.name} | dpa={vendor.dpa_status} | señales={len(sigs)}")

        print("Cargando evaluación TIA demo (Schrems II):")
        demo_tia_id = "TIA-DEMO-VND-003"
        if "VND-003" in loaded_vendors and vendor_repo.get_tia_by_id(demo_tia_id) is None:
            tia_result = evaluate_vendor_tia(
                loaded_vendors["VND-003"],
                rat_activities,
                TIAAssessmentInput(
                    transfer_mechanism="none",
                    eu_us_dpf_certified=False,
                    government_access_risk="high",
                    notes="Transferencia a EE. UU. sin certificación EU-US DPF ni cláusulas tipo ni medidas suplementarias.",
                ),
                tia_id=demo_tia_id,
            )
            vendor_repo.add_tia_assessment(tia_result)
            print(f" - VND-003 | {demo_tia_id} -> {tia_result.outcome} ({', '.join(tia_result.triggered_rules)})")

    print("Cargando cribados demo EIPD (Art. 35 RGPD):")
    demo_dpia_specs = [
        (
            "RAT-001",
            "DPIA-DEMO-RAT-001",
            DPIAScreeningInput(
                large_scale=True,
                vulnerable_subjects=True,
                justification_notes="Historia clínica electrónica y teleconsulta a gran escala.",
            ),
        ),
        (
            "RAT-002",
            "DPIA-DEMO-RAT-002",
            DPIAScreeningInput(
                justification_notes="Gestión ordinaria de nóminas internas sin criterios WP248.",
            ),
        ),
    ]
    rat_by_id = {act.id: act for act in rat_activities}
    for act_id, screening_id, dpia_input in demo_dpia_specs:
        if act_id in rat_by_id and rat_repo.get_dpia_screening_by_id(screening_id) is None:
            result = evaluate_dpia_screening(rat_by_id[act_id], dpia_input, screening_id=screening_id)
            rat_repo.add_dpia_screening(result)
            print(f" - {act_id} | {screening_id} -> {result.outcome} (AEPD={result.mandatory_aepd_trigger})")

    print("Cargando evaluación EU AI Act demo (Reglamento UE 2024/1689 + FRIA):")
    demo_aia_id = "AIA-DEMO-RAT-001"
    if "RAT-001" in rat_by_id and rat_repo.get_ai_act_assessment_by_id(demo_aia_id) is None:
        dpia_list = rat_repo.list_dpia_screenings("RAT-001")
        latest_dpia = dpia_list[0] if dpia_list else None
        aia_res = evaluate_ai_act_assessment(
            rat_by_id["RAT-001"],
            AIActAssessmentInput(
                uses_ai_system=True,
                ai_system_name="TriajeClínico IA (Ficticio)",
                ai_role="deployer",
                is_public_authority_or_public_service=True,
                high_risk_domain="essential_services_credit_insurance",
                profiling_natural_persons=True,
                human_oversight_defined=False,
                fria_completed=False,
                notes="Sistema de priorización asistencial con elaboración de perfiles clínicos.",
            ),
            latest_dpia=latest_dpia,
            assessment_id=demo_aia_id,
        )
        rat_repo.add_ai_act_assessment(aia_res)
        print(
            f" - RAT-001 | {demo_aia_id} -> {aia_res.risk_tier} "
            f"(FRIA={aia_res.fria_required}, EIPD_warn={aia_res.dpia_linkage_warning})"
        )

    print("Cargando acciones CAPA de ejemplo:")
    capa_repo = SQLiteCAPARepository(database_url=demo_db_url)
    capa_repo.init_schema()
    demo_capas = [
        (
            "CAPA-001",
            CAPAActionCreate(
                title="Regularizar contrato Art. 28 (DPA) de proveedor cloud analítico",
                description="Firma pendiente del anexo de tratamiento y cláusulas tipo UE.",
                source_module="vendors",
                source_entity_id="VND-003",
                severity="critical",
                owner_role="Legal",
                due_date_utc="2026-01-15T00:00:00Z",
                evidence_note="Borrador remitido al departamento jurídico del proveedor.",
            ),
        ),
        (
            "CAPA-002",
            CAPAActionCreate(
                title="Completar EIPD Art. 35 y FRIA Art. 27 en Triaje Clínico",
                description="Evaluación de impacto de protección de datos y derechos fundamentales.",
                source_module="dpia",
                source_entity_id="RAT-001",
                severity="high",
                owner_role="DPO",
                due_date_utc="2026-12-31T00:00:00Z",
                evidence_note="Checklist WP248 iniciado; pendiente validación médica.",
            ),
        ),
        (
            "CAPA-003",
            CAPAActionCreate(
                title="Verificar controles MFA y cifrado en tránsito en nóminas",
                description="Revisión preventiva de controles Art. 32 asociados a RAT-002.",
                source_module="rat",
                source_entity_id="RAT-002",
                severity="medium",
                owner_role="IT Ops",
                due_date_utc="2027-01-30T00:00:00Z",
                evidence_note="Auditoría técnica programada.",
            ),
        ),
    ]
    for cid, payload in demo_capas:
        if capa_repo.get_by_id(cid) is None:
            capa_repo.create(payload, capa_id=cid)
            print(f" - {cid} | {payload.source_module}:{payload.source_entity_id} ({payload.severity})")

    ledger_repo = SQLiteAuditLedgerRepository(database_url=demo_db_url)
    ledger_repo.init_schema()
    _existing_events, total_events = ledger_repo.list_events(limit=1)
    if total_events == 0:
        print("Inicializando Libro Mayor SHA-256 del workspace demo:")
        record_ledger_event(
            ledger_repo,
            module="workspace",
            action="workspace.seeded",
            entity_id=DEFAULT_WORKSPACE,
            actor="system",
            payload_summary={"rat_count": len(rat_activities)},
        )
        for cid, payload in demo_capas:
            record_ledger_event(
                ledger_repo,
                module="capa",
                action="capa.created",
                entity_id=cid,
                actor=payload.owner_role,
                payload_summary={
                    "source_module": payload.source_module,
                    "source_entity_id": payload.source_entity_id,
                    "severity": payload.severity,
                    "status": "open",
                },
            )
        ver = ledger_repo.verify_chain()
        print(f" - Cadena inicializada: {ver.total_events} eventos | status={ver.status}")

    print("Cargando evaluaciones demo EIPD Completa, LIA, TOMs y NIS2:")
    risk_repo = SQLiteRATRiskRepository(database_url=demo_db_url)
    risk_repo.init_schema()
    demo_dpia_full_id = "DPIA-FULL-DEMO-RAT-001"
    if "RAT-001" in rat_by_id and risk_repo.get_dpia_full_by_id(demo_dpia_full_id) is None:
        res_full = evaluate_dpia_full(
            rat_by_id["RAT-001"],
            DPIAFullInput(
                confidentiality=RiskDimensionScore(probability=4, impact=4),
                integrity=RiskDimensionScore(probability=3, impact=3),
                rights_freedoms=RiskDimensionScore(probability=4, impact=4),
                mitigation_controls=["encryption_in_transit", "access_logging"],
                consultation_notes="Riesgo residual critico en historia clinica hasta implantar cifrado en reposo y MFA.",
            ),
            assessment_id=demo_dpia_full_id,
        )
        risk_repo.add_dpia_full(res_full)
        print(f" - RAT-001 | {demo_dpia_full_id} -> {res_full.residual_score}/16 (Art.36={res_full.prior_consultation_art36_required})")

    demo_lia_id = "LIA-DEMO-RAT-003"
    if "RAT-003" in rat_by_id and risk_repo.get_lia_by_id(demo_lia_id) is None:
        res_lia = evaluate_lia_assessment(
            rat_by_id["RAT-003"],
            LIAAssessmentInput(
                legitimate_interest_specific_and_real=True,
                interest_description="Evaluacion preventiva de interes legitimo para fidelizacion comercial.",
                strictly_necessary=True,
                less_intrusive_alternative_exists=False,
                reasonable_expectation_by_subject=True,
                clear_opt_out_mechanism=True,
                additional_safeguards_applied=True,
            ),
            lia_id=demo_lia_id,
        )
        risk_repo.add_lia(res_lia)
        print(f" - RAT-003 | {demo_lia_id} -> {res_lia.outcome}")

    if "RAT-001" in rat_by_id and risk_repo.get_toms("RAT-001") is None:
        risk_repo.upsert_toms(
            TOMSControlsRecord(
                activity_id="RAT-001",
                encryption_at_rest=False,
                encryption_in_transit=True,
                mfa_enforced=False,
                least_privilege_rbac=True,
                immutable_backups=True,
                access_logging=True,
                restore_tested=False,
                pseudonymization=True,
                ens_category_reference="alto",
                notes="Pendiente desplegar cifrado en reposo y MFA obligatorio.",
            )
        )
        print(" - RAT-001 | TOMs demo guardados (con brechas Art. 32)")

    if "RAT-002" in rat_by_id and risk_repo.get_toms("RAT-002") is None:
        risk_repo.upsert_toms(
            TOMSControlsRecord(
                activity_id="RAT-002",
                encryption_at_rest=True,
                encryption_in_transit=True,
                mfa_enforced=True,
                least_privilege_rbac=True,
                immutable_backups=True,
                access_logging=True,
                restore_tested=True,
                pseudonymization=False,
                ens_category_reference="medio",
                notes="Controles base verificados.",
            )
        )
        print(" - RAT-002 | TOMs demo guardados (completos)")

    if vendors_file.exists():
        v_repo = SQLiteVendorRepository(database_url=demo_db_url)
        v_repo.init_schema()
        if v_repo.get_by_id("VND-001") and v_repo.get_security_posture("VND-001") is None:
            v_repo.upsert_security_posture(
                VendorSecurityPostureRecord(
                    vendor_id="VND-001",
                    iso_27001_certified=True,
                    ens_certified_level="alto",
                    soc2_type2_certified=True,
                    cert_expiry_utc="2028-06-30",
                    supports_sso_mfa=True,
                    pentest_last_12m=True,
                    notes="Certificaciones vigentes verificadas.",
                )
            )
            print(" - VND-001 | Postura seguridad NIS2 conforme")
        if v_repo.get_by_id("VND-003") and v_repo.get_security_posture("VND-003") is None:
            v_repo.upsert_security_posture(
                VendorSecurityPostureRecord(
                    vendor_id="VND-003",
                    iso_27001_certified=False,
                    ens_certified_level="none",
                    soc2_type2_certified=False,
                    supports_sso_mfa=False,
                    pentest_last_12m=False,
                    notes="Sin certificaciones ni MFA/SSO acreditado.",
                )
            )
            print(" - VND-003 | Postura seguridad NIS2 con brechas")

    print("Cargando calendarios demo de retencion y bloqueo (Art. 32 LOPDGDD):")
    ret_repo = SQLiteRetentionRepository(database_url=demo_db_url)
    ret_repo.init_schema()
    if "RAT-001" in rat_by_id and ret_repo.get_schedule("RAT-001") is None:
        ret_repo.upsert_schedule(
            RetentionScheduleRecord(
                activity_id="RAT-001",
                active_period_label="Asistencia sanitaria + seguimiento",
                next_block_review_utc="2027-06-30",
                prescription_basis="civil_5y",
                prescription_years=5,
                scheduled_deletion_utc="2032-06-30",
                lifecycle_state="active",
                custodian_role="Legal",
                notes="Conservacion clinica conforme a normativa sanitaria.",
            )
        )
        print(" - RAT-001 | Retencion activa (en plazo)")
    if "RAT-003" in rat_by_id and ret_repo.get_schedule("RAT-003") is None:
        ret_repo.upsert_schedule(
            RetentionScheduleRecord(
                activity_id="RAT-003",
                active_period_label="Campanas activas / hasta revocacion",
                next_block_review_utc="2026-01-10",
                prescription_basis="administrativo_3y",
                prescription_years=3,
                scheduled_deletion_utc="2029-01-10",
                lifecycle_state="active",
                custodian_role="Marketing",
                notes="Revision de bloqueo vencida para demo de alerta R-RET-01.",
            )
        )
        print(" - RAT-003 | Revision de bloqueo vencida (R-RET-01)")
    if "RAT-002" in rat_by_id and ret_repo.get_schedule("RAT-002") is None:
        ret_repo.upsert_schedule(
            RetentionScheduleRecord(
                activity_id="RAT-002",
                active_period_label="Vigencia laboral",
                next_block_review_utc="2026-02-01",
                prescription_basis="laboral_4y",
                prescription_years=4,
                scheduled_deletion_utc="2030-02-01",
                lifecycle_state="blocked_art32",
                custodian_role="Legal",
                notes="Datos de empleados cesados bloqueados Art. 32 LOPDGDD.",
            )
        )
        if ret_repo.get_certificate_by_id("RET-CERT-001") is None:
            ret_repo.add_certificate(
                "RAT-002",
                RetentionCertificateCreate(
                    cert_type="block_art32",
                    executed_by_role="Legal",
                    technical_method="Aislamiento logico con acceso restringido a Legal",
                    scope_summary="Expedientes laborales cesados de ejercicios cerrados",
                    notes="Acta demo de bloqueo Art. 32 LOPDGDD.",
                ),
                cert_id="RET-CERT-001",
            )
        print(" - RAT-002 | Bloqueado Art. 32 con acta RET-CERT-001")

    print("Cargando sesiones demo de formacion Art. 39.1.b y exencion Art. 34.3.a:")
    trn_repo = SQLiteTrainingRepository(database_url=demo_db_url)
    trn_repo.init_schema()
    demo_trainings = [
        (
            "TRN-001",
            TrainingSessionCreate(
                title="Fundamentos RGPD y LOPDGDD para toda la plantilla",
                target_group="Toda la plantilla",
                regulatory_scope="rgpd_lopdgdd",
                delivered_at_utc="2026-09-15",
                renewal_period_months=12,
                next_renewal_utc="2027-09-15",
                attendee_count=92,
                target_headcount=100,
                evidence_reference="LMS-ACTA-2026-09",
                notes="Cobertura agregada sin nombres personales.",
            ),
        ),
        (
            "TRN-002",
            TrainingSessionCreate(
                title="Simulacro de phishing y respuesta inicial SOC",
                target_group="IT / SOC",
                regulatory_scope="ciberseguridad_phishing",
                delivered_at_utc="2026-01-15",
                renewal_period_months=12,
                next_renewal_utc="2027-01-15",
                attendee_count=17,
                target_headcount=20,
                evidence_reference="LMS-PHISH-2026-01",
            ),
        ),
        (
            "TRN-003",
            TrainingSessionCreate(
                title="Uso seguro de sistemas de IA (EU AI Act)",
                target_group="Dirección",
                regulatory_scope="eu_ai_act",
                delivered_at_utc="2025-01-10",
                renewal_period_months=12,
                next_renewal_utc="2026-01-10",
                attendee_count=6,
                target_headcount=10,
                evidence_reference="LMS-AIA-2025-01",
            ),
        ),
    ]
    for sid, payload in demo_trainings:
        if trn_repo.get_by_id(sid) is None:
            rec = trn_repo.create(payload, session_id=sid)
            print(f" - {rec.session_id} | {rec.target_group} | {rec.completion_rate_pct:.1f}%")

    if incidents_file.exists():
        inc_repo_demo = SQLiteIncidentRepository(database_url=demo_db_url)
        inc_repo_demo.init_schema()
        inc001 = inc_repo_demo.get_by_id("INC-001")
        if inc001 is not None and inc_repo_demo.get_art34_exemption_by_id("EX34-DEMO-INC-001") is None:
            ex_res = evaluate_art34_exemption(
                inc001,
                Art34ExemptionInput(
                    data_encrypted=True,
                    encryption_strength="strong_aes256_or_equivalent",
                    keys_or_credentials_compromised=False,
                    plaintext_exfiltration_possible=False,
                    ransomware_clean_backup_available=False,
                    technical_evidence_note="Cifrado AES-256 en reposo acreditado; copia limpia en verificacion.",
                ),
                eval_id="EX34-DEMO-INC-001",
            )
            inc_repo_demo.add_art34_exemption(ex_res)
            print(f" - INC-001 | {ex_res.eval_id} -> {ex_res.outcome} (avail_warn={ex_res.availability_impact_warning})")

    print("Cargando demo estrategica v7.0 (Privacy Gate y Simulador CEPD 04/2022):")
    pg_repo = SQLitePrivacyGateRepository(database_url=demo_db_url)
    pg_repo.init_schema()
    if pg_repo.get("PG-001") is None:
        pg_input = PrivacyGateInput(
            project_name="Asistente Virtual de Soporte con IA + CRM en EE. UU.",
            business_area="Atención al cliente",
            summary="Chatbot de soporte con IA conectado a un CRM externo en Estados Unidos.",
            target_launch_utc="2027-03-01",
            processes_personal_data=True,
            involves_special_categories_or_minors=False,
            legal_basis_candidate="legitimate_interest",
            uses_external_vendor_or_saas=True,
            vendor_name_candidate="CloudCRM US Inc. (FICTICIO)",
            vendor_country_code="US",
            involves_profiling_or_large_scale_monitoring=False,
            uses_ai_or_automated_decisions=True,
            long_term_data_retention=True,
            handles_critical_operational_service=False,
        )
        verdict, obligations, triggered = evaluate_privacy_gate(pg_input)
        pg_repo.save(
            PrivacyGateAssessment(
                gate_id="PG-001",
                input_snapshot=pg_input,
                rules_version=PRIVACY_GATE_RULES_VERSION,
                evaluated_at_utc=datetime.now(UTC).isoformat(),
                gate_verdict=verdict,
                required_obligations=obligations,
                triggered_rules=triggered,
            )
        )
        print(f" - PG-001 | {verdict} ({len(obligations)} obligaciones)")

    fine_repo = SQLiteFineEstimatorRepository(database_url=demo_db_url)
    fine_repo.init_schema()
    if fine_repo.get("FINE-001") is None:
        fine_res = evaluate_edpb_fine(
            FineSimulationInput(
                scenario_name="Exfiltración de datos de clientes — PYME 18 M€",
                infringement_tier="art_83_5",
                annual_turnover_eur=18_000_000.0,
                seriousness_level="medium",
                aggravating=AggravatingFactors(
                    lack_of_dpa_or_invalid_transfer=True,
                    affects_special_categories_or_minors=True,
                ),
                mitigating=MitigatingFactors(
                    prompt_mitigation_and_containment=True,
                    certified_toms_and_encryption=True,
                ),
                source_incident_id="INC-001",
                notes="Escenario demostrativo basado en Directrices CEPD 04/2022.",
            ),
            estimation_id="FINE-001",
        )
        fine_repo.save(fine_res)
        print(f" - FINE-001 | mid={fine_res.estimated_mid_eur:,.2f} EUR")

    print("Cargando demo v8.0 (Dictámenes DPO Art. 39, Bóveda SHA-256 y Snapshot Diff):")
    opinion_repo = SQLiteDPOOpinionRepository(database_url=demo_db_url)
    opinion_repo.init_schema()
    if opinion_repo.get("DIC-001") is None:
        op1 = opinion_repo.create(
            DPOOpinionCreate(
                opinion_date=date(2026, 10, 12),
                requesting_department="Dirección Médica",
                subject="Implantación de cifrado en reposo y MFA en historia clínica electrónica",
                linked_rat_ids=["RAT-001"],
                linked_vendor_ids=["VND-001"],
                risk_level="high",
                dpo_recommendation=(
                    "Habilitar cifrado AES-256 en reposo y MFA obligatorio para todo el personal "
                    "clínico antes del próximo ciclo de auditoría ENS/RGPD."
                ),
                legal_reference="Art. 32 RGPD",
            ),
            opinion_id="DIC-001",
        )
        opinion_repo.update_decision(
            op1.opinion_id,
            DPOOpinionDecisionUpdate(
                management_decision="accepted",
                management_decision_date=date(2026, 10, 20),
                management_rationale="Aprobado en Comité de Dirección con presupuesto Q4.",
            ),
        )
        print(" - DIC-001 | Aceptado por Dirección")

    if opinion_repo.get("DIC-002") is None:
        op2 = opinion_repo.create(
            DPOOpinionCreate(
                opinion_date=date(2026, 11, 4),
                requesting_department="Marketing y Crecimiento",
                subject="Activación de sincronización CRM en EE. UU. sin medidas suplementarias TIA",
                linked_rat_ids=["RAT-003"],
                linked_vendor_ids=["VND-003"],
                risk_level="high",
                dpo_recommendation=(
                    "Suspender temporalmente la transferencia internacional a EE. UU. hasta "
                    "acreditar certificación EU-US DPF o aplicar seudonimización previa a la transferencia."
                ),
                legal_reference="Arts. 44-49 RGPD",
            ),
            opinion_id="DIC-002",
        )
        opinion_repo.update_decision(
            op2.opinion_id,
            DPOOpinionDecisionUpdate(
                management_decision="rejected_risk_assumed",
                management_decision_date=date(2026, 11, 10),
                management_rationale=(
                    "Dirección comercial decide mantener la campaña activa asumiendo el riesgo "
                    "residual durante 60 días mientras se renegocia el contrato DPA."
                ),
            ),
        )
        print(" - DIC-002 | Rechazado / Riesgo asumido por Dirección (Alerta ejecutiva)")

    ev_repo = SQLiteEvidenceVaultRepository(database_url=demo_db_url)
    ev_repo.init_schema()
    if ev_repo.get("EVD-001") is None:
        ev_dir = manager.get_workspace_evidences_dir(DEFAULT_WORKSPACE)
        sample_content = (
            b"ACTA FICTICIA DE VERIFICACION DE CONTROLES ART. 32 RGPD\n"
            b"Entidad: RAT-001 (Historia Clinica)\n"
            b"Estado: Evidencia sintetica sin PII para demostracion de Boveda SHA-256.\n"
        )
        stored_name, sha_hex = save_evidence_file(
            ev_dir, "EVD-001", "acta_controles_art32_demo.txt", sample_content
        )
        ev_repo.create(
            EvidenceVaultItem(
                evidence_id="EVD-001",
                entity_type="rat",
                entity_id="RAT-001",
                original_filename="acta_controles_art32_demo.txt",
                stored_filename=stored_name,
                content_type="text/plain",
                size_bytes=len(sample_content),
                sha256_hash=sha_hex,
                notes="Evidencia sintética demo de controles Art. 32 (sin PII).",
            )
        )
        print(f" - EVD-001 | Bóveda SHA-256 ({sha_hex[:12]}...)")

    snap_repo = SQLiteAuditSnapshotRepository(database_url=demo_db_url)
    snap_repo.init_schema()
    if snap_repo.get("SNAP-001") is None:
        live_metrics, head_hash = capture_workspace_metrics(demo_db_url)
        baseline_metrics = dict(live_metrics)
        baseline_metrics["rat_count"] = max(0, int(live_metrics["rat_count"]) - 1)
        baseline_metrics["rat_ids"] = list(live_metrics.get("rat_ids", []))[:-1]
        baseline_metrics["capa_closed_count"] = max(0, int(live_metrics["capa_closed_count"]) - 1)
        baseline_metrics["crosswalk_overall_pct"] = max(
            0.0, round(float(live_metrics["crosswalk_overall_pct"]) - 6.5, 1)
        )
        baseline_metrics["crosswalk_gap_count"] = int(live_metrics["crosswalk_gap_count"]) + 1
        baseline_metrics["evidences_count"] = 0
        snap_repo.save_snapshot(
            source_type="dossier_zip",
            ledger_head_hash=head_hash,
            metrics=baseline_metrics,
            snapshot_id="SNAP-001",
            created_at_utc="2026-09-01T09:00:00+00:00",
        )
        print(" - SNAP-001 | Instantánea histórica base para Comparador Diff")

    print("Modo Demo precargado correctamente en SQLite.")


if __name__ == "__main__":
    main()
