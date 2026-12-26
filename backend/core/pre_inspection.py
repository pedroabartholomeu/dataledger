from typing import Any

from backend.core.audit_ledger import LedgerVerificationResult
from backend.modules.dsar_ops.models import DSARRequest
from backend.modules.dsar_ops.rules import evaluate_dsar_request
from backend.modules.incidents.models import SecurityIncidentTicket
from backend.modules.incidents.repository import IncidentRepository
from backend.modules.incidents.risk import compute_enisa_risk
from backend.modules.rat_grc.models import TreatmentActivity
from backend.modules.vendors.models import VendorProcessor


def evaluate_pre_inspection(
    *,
    ledger_verification: LedgerVerificationResult,
    dsar_requests: list[DSARRequest],
    rat_activities: list[TreatmentActivity],
    incident_tickets: list[SecurityIncidentTicket],
    inc_repo: IncidentRepository,
    vendors: list[VendorProcessor],
) -> dict[str, Any]:
    """Evalúa en tiempo real los 5 mínimos críticos antes de descargar el Dossier AEPD."""
    chain_ok = ledger_verification.status in {"valid", "empty"}

    overdue_dsar = 0
    for req in dsar_requests:
        ev, _ = evaluate_dsar_request(req, rat_activities)
        if ev.sla_status == "overdue":
            overdue_dsar += 1

    unreviewed_critical_inc = 0
    for inc in incident_tickets:
        risk = compute_enisa_risk(inc)
        if risk.risk_level in {"high", "very_high"}:
            decisions = inc_repo.list_decisions(inc.incident_id)
            if not decisions:
                unreviewed_critical_inc += 1

    validated_rats = sum(1 for a in rat_activities if a.dpo_validated)

    critical_vendors_no_dpa = sum(
        1 for v in vendors if v.criticality == "high" and v.dpa_status != "signed"
    )

    checks = [
        {
            "id": "chain_intact",
            "label": "Integridad de la cadena SHA-256",
            "passed": chain_ok,
            "detail": (
                f"Cadena íntegra ({ledger_verification.total_events} eventos)."
                if chain_ok
                else f"Integridad comprometida en seq #{ledger_verification.first_broken_seq_id}."
            ),
            "target_route": "ledger",
        },
        {
            "id": "zero_overdue_dsar",
            "label": "Cero solicitudes DSAR vencidas (Art. 12.3)",
            "passed": overdue_dsar == 0,
            "detail": (
                "Todas las solicitudes están en plazo."
                if overdue_dsar == 0
                else f"{overdue_dsar} solicitud(es) ARSOPOL fuera de plazo."
            ),
            "target_route": "dsar",
        },
        {
            "id": "zero_unreviewed_critical_incidents",
            "label": "Cero incidentes SOC↔DPO críticos sin evaluar",
            "passed": unreviewed_critical_inc == 0,
            "detail": (
                "Todos los incidentes de riesgo alto/muy alto tienen decisión DPO."
                if unreviewed_critical_inc == 0
                else f"{unreviewed_critical_inc} incidente(s) crítico(s) sin decisión DPO."
            ),
            "target_route": "incidents",
        },
        {
            "id": "has_dpo_validated_rat",
            "label": "Al menos un tratamiento RAT validado por DPO",
            "passed": validated_rats >= 1,
            "detail": (
                f"{validated_rats} de {len(rat_activities)} tratamientos validados."
                if validated_rats >= 1
                else "Ningún tratamiento RAT ha sido validado por el DPO todavía."
            ),
            "target_route": "rat",
        },
        {
            "id": "zero_critical_vendors_without_dpa",
            "label": "Cero proveedores críticos sin DPA firmado",
            "passed": critical_vendors_no_dpa == 0,
            "detail": (
                "Todos los encargados críticos disponen de contrato DPA firmado."
                if critical_vendors_no_dpa == 0
                else f"{critical_vendors_no_dpa} proveedor(es) crítico(s) sin DPA firmado."
            ),
            "target_route": "vendors",
        },
    ]

    passed_count = sum(1 for c in checks if c["passed"])
    return {
        "all_passed": passed_count == len(checks),
        "passed_count": passed_count,
        "total_checks": len(checks),
        "checks": checks,
    }
