from datetime import UTC, datetime

from backend.modules.capa.models import CAPAAction, CAPASuggestion
from backend.modules.incidents.models import SecurityIncidentTicket
from backend.modules.incidents.risk import compute_enisa_risk
from backend.modules.incidents.rules import evaluate_regulatory_deadlines
from backend.modules.rat_grc.ai_act import AIActAssessmentResult
from backend.modules.rat_grc.dpia import DPIAScreeningResult
from backend.modules.rat_grc.models import TreatmentActivity
from backend.modules.vendors.models import VendorProcessor
from backend.modules.vendors.tia import TIAAssessmentResult

CAPA_RULES_VERSION = "1.0.0"


def count_capa_metrics(
    actions: list[CAPAAction],
    *,
    now_utc: datetime | None = None,
) -> tuple[int, int]:
    """Devuelve (capa_open_count, capa_overdue_count) de forma determinista."""
    ref = now_utc or datetime.now(UTC)
    ref_date = ref.date()
    open_count = 0
    overdue_count = 0
    for action in actions:
        if action.status in {"open", "in_progress"}:
            open_count += 1
            if action.due_date_utc:
                try:
                    due = datetime.fromisoformat(action.due_date_utc).date()
                    if due < ref_date:
                        overdue_count += 1
                except ValueError:
                    continue
    return open_count, overdue_count


def suggest_capa_actions(
    *,
    existing_actions: list[CAPAAction],
    rat_activities: list[TreatmentActivity],
    vendors: list[VendorProcessor],
    dpia_by_activity: dict[str, DPIAScreeningResult],
    ai_act_by_activity: dict[str, AIActAssessmentResult],
    tia_by_vendor: dict[str, TIAAssessmentResult],
    incident_tickets: list[SecurityIncidentTicket],
) -> list[CAPASuggestion]:
    """Detecta acciones CAPA sugeridas deduplicadas contra CAPAs abiertas/en curso."""
    active_keys = {
        (a.source_module, a.source_entity_id)
        for a in existing_actions
        if a.status in {"open", "in_progress"}
    }
    suggestions: list[CAPASuggestion] = []
    seen_keys: set[tuple[str, str]] = set()

    def _add(suggestion: CAPASuggestion) -> None:
        key = (suggestion.source_module, suggestion.source_entity_id)
        if key in active_keys or key in seen_keys:
            return
        seen_keys.add(key)
        suggestions.append(suggestion)

    for vendor in vendors:
        if vendor.dpa_status in {"missing", "expired"}:
            _add(
                CAPASuggestion(
                    title=f"Regularizar contrato Art. 28 (DPA) de {vendor.name}",
                    description=(
                        f"El encargado {vendor.id} presenta estado DPA '{vendor.dpa_status}'."
                    ),
                    source_module="vendors",
                    source_entity_id=vendor.id,
                    severity="critical",
                    owner_role="Legal",
                    reason_code="VENDOR_DPA_GAP",
                )
            )
        latest_tia = tia_by_vendor.get(vendor.id)
        if latest_tia is not None and (
            latest_tia.outcome in {"transfer_blocked_unmitigated", "transfer_high_risk_action_required"}
            or latest_tia.dpo_decision == "suspended"
        ):
            sev = (
                "critical"
                if latest_tia.outcome == "transfer_blocked_unmitigated"
                or latest_tia.dpo_decision == "suspended"
                else "high"
            )
            _add(
                CAPASuggestion(
                    title=f"Aplicar medidas suplementarias TIA en {vendor.name}",
                    description=(
                        f"Evaluacion TIA {latest_tia.tia_id} con resultado '{latest_tia.outcome}'."
                    ),
                    source_module="tia",
                    source_entity_id=vendor.id,
                    severity=sev,
                    owner_role="CISO",
                    reason_code="TIA_ACTION_REQUIRED",
                )
            )

    for act in rat_activities:
        latest_dpia = dpia_by_activity.get(act.id)
        if latest_dpia is not None and (
            (
                latest_dpia.outcome == "dpia_required"
                and latest_dpia.dpo_decision != "exempted_with_rationale"
            )
            or (
                latest_dpia.outcome == "dpia_recommended"
                and latest_dpia.dpo_decision == "pending"
            )
        ):
            _add(
                CAPASuggestion(
                    title=f"Completar EIPD (Art. 35) para {act.name}",
                    description=(
                        f"Cribado {latest_dpia.screening_id} con resultado '{latest_dpia.outcome}' "
                        f"y decision '{latest_dpia.dpo_decision}'."
                    ),
                    source_module="dpia",
                    source_entity_id=act.id,
                    severity="high" if latest_dpia.outcome == "dpia_required" else "medium",
                    owner_role="DPO",
                    reason_code="DPIA_PENDING",
                )
            )

        latest_ai = ai_act_by_activity.get(act.id)
        if latest_ai is not None and (
            latest_ai.risk_tier == "prohibited"
            or (latest_ai.risk_tier == "high_risk" and latest_ai.fria_required and not latest_ai.input_snapshot.fria_completed)
            or latest_ai.dpia_linkage_warning
        ):
            sev = "critical" if latest_ai.risk_tier == "prohibited" else "high"
            _add(
                CAPASuggestion(
                    title=f"Adecuar controles EU AI Act / FRIA en {act.name}",
                    description=(
                        f"Clasificacion IA '{latest_ai.risk_tier}' con requerimiento de revision "
                        f"en {act.id}."
                    ),
                    source_module="ai_act",
                    source_entity_id=act.id,
                    severity=sev,
                    owner_role="DPO",
                    reason_code="AI_ACT_CONTROL_GAP",
                )
            )

    for ticket in incident_tickets:
        risk = compute_enisa_risk(ticket)
        clocks = evaluate_regulatory_deadlines(ticket, risk)
        if any(c.applies and c.status in {"active", "due_soon", "overdue"} for c in clocks):
            sev = "critical" if any(c.status == "overdue" for c in clocks) else "high"
            _add(
                CAPASuggestion(
                    title=f"Cerrar contencion y notificacion del incidente {ticket.incident_id}",
                    description=f"Incidente con reloj regulatorio activo ({risk.risk_level}).",
                    source_module="incidents",
                    source_entity_id=ticket.incident_id,
                    severity=sev,
                    owner_role="CISO",
                    reason_code="INCIDENT_ACTIVE_CLOCK",
                )
            )

    return suggestions
