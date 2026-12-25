from datetime import UTC, date, datetime
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Response

from backend.core.audit_ledger import (
    SQLiteAuditLedgerRepository,
    get_audit_ledger_repository,
    record_ledger_event,
)
from backend.core.exporters import build_audit_json_payload
from backend.core.workspaces import WorkspaceManager, get_workspace_manager
from backend.modules.capa.models import CAPAActionCreate
from backend.modules.capa.repository import SQLiteCAPARepository
from backend.modules.capa.router import get_capa_repository
from backend.modules.privacy_gate.exporters import build_privacy_gate_pdf
from backend.modules.privacy_gate.models import (
    PrivacyGateAssessment,
    PrivacyGateDecisionInput,
    PrivacyGateInput,
    ProvisionedEntities,
)
from backend.modules.privacy_gate.repository import SQLitePrivacyGateRepository
from backend.modules.privacy_gate.rules import (
    LEGAL_BASIS_LABELS,
    PRIVACY_GATE_RULES_VERSION,
    evaluate_privacy_gate,
)
from backend.modules.rat_grc.models import TreatmentActivity
from backend.modules.rat_grc.repository import RATRepository
from backend.modules.rat_grc.router import get_rat_repository
from backend.modules.retention.models import RetentionScheduleRecord
from backend.modules.retention.repository import SQLiteRetentionRepository
from backend.modules.retention.router import get_retention_repository
from backend.modules.vendors.models import VendorProcessor
from backend.modules.vendors.repository import VendorRepository
from backend.modules.vendors.router import get_vendor_repository
from backend.modules.vendors.rules import EEA_COUNTRY_CODES

router = APIRouter(prefix="/api/v1/privacy-gate", tags=["Privacy Gate (Art. 25 RGPD)"])


def get_privacy_gate_repository(
    manager: Annotated[WorkspaceManager, Depends(get_workspace_manager)],
) -> SQLitePrivacyGateRepository:
    repo = SQLitePrivacyGateRepository(database_url=manager.get_active_database_url())
    repo.init_schema()
    return repo


def _next_prefixed_id(existing_ids: list[str], prefix: str) -> str:
    max_num = 0
    for item_id in existing_ids:
        if item_id.startswith(prefix):
            try:
                max_num = max(max_num, int(item_id.removeprefix(prefix)))
            except ValueError:
                continue
    return f"{prefix}{max_num + 1:03d}"


@router.get("/assessments")
def list_privacy_gate_assessments(
    repo: Annotated[SQLitePrivacyGateRepository, Depends(get_privacy_gate_repository)],
):
    items = repo.list_all()
    payload = {
        "items": [item.model_dump(mode="json") for item in items],
        "total": len(items),
        "pending_count": sum(1 for i in items if i.dpo_decision == "pending"),
        "hold_count": sum(
            1 for i in items if i.gate_verdict == "hold_mandatory_assessments_before_launch"
        ),
    }
    return build_audit_json_payload("privacy_gate", PRIVACY_GATE_RULES_VERSION, payload)


@router.post("/assessments", status_code=201)
def create_privacy_gate_assessment(
    data: PrivacyGateInput,
    repo: Annotated[SQLitePrivacyGateRepository, Depends(get_privacy_gate_repository)],
    ledger_repo: Annotated[SQLiteAuditLedgerRepository, Depends(get_audit_ledger_repository)],
):
    verdict, obligations, triggered = evaluate_privacy_gate(data)
    assessment = PrivacyGateAssessment(
        gate_id=repo.next_gate_id(),
        input_snapshot=data,
        rules_version=PRIVACY_GATE_RULES_VERSION,
        evaluated_at_utc=datetime.now(UTC).isoformat(),
        gate_verdict=verdict,
        required_obligations=obligations,
        triggered_rules=triggered,
    )
    repo.save(assessment)
    record_ledger_event(
        ledger_repo,
        module="privacy_gate",
        action="privacy_gate.evaluated",
        entity_id=assessment.gate_id,
        actor="dpo",
        payload_summary={
            "verdict": assessment.gate_verdict,
            "obligations_count": len(obligations),
            "blocking_count": sum(1 for o in obligations if o.blocking),
            "triggered_rules": triggered,
        },
    )
    return build_audit_json_payload(
        "privacy_gate", PRIVACY_GATE_RULES_VERSION, assessment.model_dump(mode="json")
    )


@router.post("/assessments/{gate_id}/decision")
def record_privacy_gate_decision(
    gate_id: str,
    decision_input: PrivacyGateDecisionInput,
    repo: Annotated[SQLitePrivacyGateRepository, Depends(get_privacy_gate_repository)],
    ledger_repo: Annotated[SQLiteAuditLedgerRepository, Depends(get_audit_ledger_repository)],
):
    assessment = repo.get(gate_id)
    if assessment is None:
        raise HTTPException(status_code=404, detail=f"Evaluacion '{gate_id}' no encontrada")

    updated = assessment.model_copy(
        update={
            "dpo_decision": decision_input.decision,
            "dpo_rationale": decision_input.rationale.strip(),
            "decided_at_utc": datetime.now(UTC).isoformat(),
        }
    )
    repo.save(updated)
    record_ledger_event(
        ledger_repo,
        module="privacy_gate",
        action="privacy_gate.decision_recorded",
        entity_id=gate_id,
        actor=decision_input.actor,
        payload_summary={"decision": updated.dpo_decision, "verdict": updated.gate_verdict},
    )
    return build_audit_json_payload(
        "privacy_gate", PRIVACY_GATE_RULES_VERSION, updated.model_dump(mode="json")
    )


@router.post("/assessments/{gate_id}/provision")
def provision_privacy_gate_entities(
    gate_id: str,
    repo: Annotated[SQLitePrivacyGateRepository, Depends(get_privacy_gate_repository)],
    rat_repo: Annotated[RATRepository, Depends(get_rat_repository)],
    vendor_repo: Annotated[VendorRepository, Depends(get_vendor_repository)],
    ret_repo: Annotated[SQLiteRetentionRepository, Depends(get_retention_repository)],
    capa_repo: Annotated[SQLiteCAPARepository, Depends(get_capa_repository)],
    ledger_repo: Annotated[SQLiteAuditLedgerRepository, Depends(get_audit_ledger_repository)],
):
    assessment = repo.get(gate_id)
    if assessment is None:
        raise HTTPException(status_code=404, detail=f"Evaluacion '{gate_id}' no encontrada")

    if assessment.provisioned_entities is not None:
        existing = assessment.provisioned_entities.model_copy(update={"already_provisioned": True})
        return build_audit_json_payload(
            "privacy_gate", PRIVACY_GATE_RULES_VERSION, existing.model_dump(mode="json")
        )

    data = assessment.input_snapshot
    obligation_codes = {o.code for o in assessment.required_obligations}
    today = date.today()
    now_iso = datetime.now(UTC).isoformat()

    rat_id: str | None = None
    vendor_id: str | None = None
    retention_activity_id: str | None = None
    capa_ids: list[str] = []

    is_intl = bool(
        data.uses_external_vendor_or_saas
        and data.vendor_country_code
        and data.vendor_country_code not in EEA_COUNTRY_CODES
    )

    if "rat_registration" in obligation_codes:
        rat_id = _next_prefixed_id([a.id for a in rat_repo.list_all()], "RAT-PG-")
        activity = TreatmentActivity(
            id=rat_id,
            name=f"[Borrador {gate_id}] {data.project_name}",
            department=data.business_area,
            purpose=data.summary or f"Tratamiento derivado de evaluacion preventiva {gate_id}.",
            legal_basis=LEGAL_BASIS_LABELS[data.legal_basis_candidate],
            has_special_categories=data.involves_special_categories_or_minors,
            involves_minors=data.involves_special_categories_or_minors,
            international_transfers=is_intl,
            transfer_destinations=[data.vendor_country_code] if is_intl else [],
            transfer_mechanism="Pendiente de validar (TIA Schrems II)" if is_intl else None,
            retention_period="Pendiente de definir" if data.long_term_data_retention else "Vigencia del servicio",
            last_reviewed_at=today,
            dpo_validated=False,
        )
        rat_repo.upsert(activity)

    if "dpa_art28" in obligation_codes:
        vendor_id = _next_prefixed_id([v.id for v in vendor_repo.list_all()], "VND-PG-")
        vendor = VendorProcessor(
            id=vendor_id,
            name=data.vendor_name_candidate.strip() or f"Proveedor {gate_id} (pendiente)",
            service_category="SaaS / Externalizado",
            country=data.vendor_country_code or "ES",
            linked_rat_ids=[rat_id] if rat_id else [],
            dpa_status="missing",
            last_assessed_at=today,
            international_transfer=is_intl,
            criticality="high" if data.handles_critical_operational_service or is_intl else "medium",
        )
        vendor_repo.upsert(vendor)

    if "retention_art32_schedule" in obligation_codes and rat_id:
        ret_repo.upsert_schedule(
            RetentionScheduleRecord(
                activity_id=rat_id,
                active_period_label="Pendiente de definir por DPO",
                prescription_basis="civil_5y",
                prescription_years=5,
                lifecycle_state="active",
                custodian_role="Legal",
                notes=f"Borrador inicial generado automaticamente desde {gate_id}.",
            )
        )
        retention_activity_id = rat_id

    for ob in assessment.required_obligations:
        if ob.blocking:
            capa = capa_repo.create(
                CAPAActionCreate(
                    title=f"[{gate_id}] {ob.title}",
                    description=ob.rationale,
                    source_module="privacy_gate",
                    source_entity_id=gate_id,
                    severity="high",
                    owner_role="DPO",
                )
            )
            capa_ids.append(capa.capa_id)

    provisioned = ProvisionedEntities(
        rat_activity_id=rat_id,
        vendor_id=vendor_id,
        retention_activity_id=retention_activity_id,
        capa_ids=capa_ids,
        provisioned_at_utc=now_iso,
        already_provisioned=False,
    )
    updated = assessment.model_copy(update={"provisioned_entities": provisioned})
    repo.save(updated)
    record_ledger_event(
        ledger_repo,
        module="privacy_gate",
        action="privacy_gate.provisioned",
        entity_id=gate_id,
        actor="dpo",
        payload_summary={
            "rat_activity_id": rat_id,
            "vendor_id": vendor_id,
            "capa_count": len(capa_ids),
        },
    )
    return build_audit_json_payload(
        "privacy_gate", PRIVACY_GATE_RULES_VERSION, provisioned.model_dump(mode="json")
    )


@router.get("/assessments/{gate_id}/export")
def export_privacy_gate_assessment(
    gate_id: str,
    repo: Annotated[SQLitePrivacyGateRepository, Depends(get_privacy_gate_repository)],
    manager: Annotated[WorkspaceManager, Depends(get_workspace_manager)],
    export_format: Annotated[Literal["pdf"], Query(alias="format")] = "pdf",
) -> Response:
    assessment = repo.get(gate_id)
    if assessment is None:
        raise HTTPException(status_code=404, detail=f"Evaluacion '{gate_id}' no encontrada")
    pdf_bytes = build_privacy_gate_pdf(assessment, manager.get_active_workspace())
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="privacy_gate_{gate_id}.pdf"'},
    )
