from datetime import date

from backend.core.dates import add_calendar_months
from backend.modules.rat_grc.models import TreatmentActivity
from backend.modules.vendors.models import VendorProcessor, VendorSignal

VENDOR_RULES_VERSION = "1.0.0"

# Espacio Económico Europeo: 27 Estados UE + Islandia, Liechtenstein y Noruega
EEA_COUNTRY_CODES: frozenset[str] = frozenset(
    {
        "AT", "BE", "BG", "CY", "CZ", "DE", "DK", "EE", "ES", "FI",
        "FR", "GR", "HR", "HU", "IE", "IT", "LT", "LU", "LV", "MT",
        "NL", "PL", "PT", "RO", "SE", "SI", "SK",
        "IS", "LI", "NO",
    }
)

CRITICAL_CLAUSE_LABELS: list[tuple[str, str]] = [
    ("documented_instructions", "instrucciones documentadas"),
    ("confidentiality_commitment", "compromiso de confidencialidad"),
    ("security_art32", "medidas técnicas y organizativas Art. 32"),
    ("dsar_and_breach_assistance", "asistencia DSAR y brechas"),
    ("deletion_or_return_on_exit", "supresión o devolución al finalizar"),
    ("audit_rights", "derecho de auditoría"),
]


def evaluate_vendor_compliance(
    vendor: VendorProcessor,
    rat_activities: list[TreatmentActivity],
    reference_date: date | None = None,
) -> list[VendorSignal]:
    """Evalúa de forma determinista el cumplimiento Art. 28 RGPD y el cruce con RAT."""
    today = reference_date or date.today()
    signals: list[VendorSignal] = []
    rat_by_id = {act.id: act for act in rat_activities}

    # R-VND-01: DPA ausente o vencido con tratamientos activos vinculados
    if vendor.linked_rat_ids and vendor.dpa_status in {"missing", "expired"}:
        status_txt = "ausente" if vendor.dpa_status == "missing" else "vencido"
        signals.append(
            VendorSignal(
                vendor_id=vendor.id,
                rule_triggered="R-VND-01",
                severity="critical",
                legal_ref="Art. 28.3 RGPD",
                explanation=(
                    f"El encargado tiene tratamientos RAT vinculados ({', '.join(vendor.linked_rat_ids)}) "
                    f"con contrato DPA en estado {status_txt}."
                ),
                affected_rat_ids=list(vendor.linked_rat_ids),
            )
        )

    # R-VND-02: Cláusulas críticas Art. 28.3 incompletas o ventana de brechas > 48h / no definida
    chk = vendor.art28_clauses_checklist
    missing_clauses = [label for field, label in CRITICAL_CLAUSE_LABELS if not getattr(chk, field)]
    breach_gap: str | None = None
    if chk.breach_notification_hours is None:
        breach_gap = "plazo de notificación de brechas no definido"
    elif chk.breach_notification_hours > 48:
        breach_gap = (
            f"plazo de notificación de brechas de {chk.breach_notification_hours}h "
            "(riesgo sobre el reloj de 72h Art. 33 RGPD)"
        )
    if missing_clauses or breach_gap:
        details = []
        if missing_clauses:
            details.append(f"cláusulas pendientes: {', '.join(missing_clauses)}")
        if breach_gap:
            details.append(breach_gap)
        signals.append(
            VendorSignal(
                vendor_id=vendor.id,
                rule_triggered="R-VND-02",
                severity="high",
                legal_ref="Art. 28.3 / Art. 33 RGPD",
                explanation=f"Brecha contractual Art. 28.3 detectada: {'; '.join(details)}.",
                affected_rat_ids=list(vendor.linked_rat_ids),
            )
        )

    # R-VND-03: Transferencia internacional fuera EEE sin salvaguarda o sin documentación/TIA
    non_eea_countries = {
        code
        for code in [vendor.country, *vendor.processing_locations, *(s.country for s in vendor.subprocessors)]
        if code and code not in EEA_COUNTRY_CODES
    }
    requires_transfer_docs = vendor.international_transfer or bool(non_eea_countries)
    if requires_transfer_docs:
        has_safeguard = bool((vendor.transfer_safeguard or "").strip())
        has_doc_ref = bool((vendor.transfer_documentation_ref or "").strip())
        if not has_safeguard or not has_doc_ref:
            missing_parts = []
            if not has_safeguard:
                missing_parts.append("salvaguarda (ej. SCC / decisión de adecuación)")
            if not has_doc_ref:
                missing_parts.append("referencia documental / TIA")
            country_list = ", ".join(sorted(non_eea_countries)) if non_eea_countries else "declarada"
            signals.append(
                VendorSignal(
                    vendor_id=vendor.id,
                    rule_triggered="R-VND-03",
                    severity="high",
                    legal_ref="Arts. 44–49 RGPD",
                    explanation=(
                        f"Transferencia internacional ({country_list}) sin "
                        f"{' ni '.join(missing_parts)}."
                    ),
                    affected_rat_ids=list(vendor.linked_rat_ids),
                )
            )

    # R-VND-04: Evaluación periódica vencida por calendario exacto
    next_due = add_calendar_months(vendor.last_assessed_at, vendor.dpa_review_cycle_months)
    if next_due < today:
        signals.append(
            VendorSignal(
                vendor_id=vendor.id,
                rule_triggered="R-VND-04",
                severity="medium",
                legal_ref="Art. 28.1 RGPD",
                explanation=(
                    f"Evaluación periódica vencida desde {next_due.isoformat()} "
                    f"(ciclo de {vendor.dpa_review_cycle_months} meses desde {vendor.last_assessed_at.isoformat()})."
                ),
                affected_rat_ids=list(vendor.linked_rat_ids),
            )
        )

    # R-VND-06: Subencargados declarados sin autorización/control Art. 28.2
    if vendor.subprocessors and not chk.subprocessor_authorization:
        signals.append(
            VendorSignal(
                vendor_id=vendor.id,
                rule_triggered="R-VND-06",
                severity="medium",
                legal_ref="Art. 28.2 RGPD",
                explanation=(
                    f"Se han declarado {len(vendor.subprocessors)} subencargado(s) sin autorización "
                    "previa o mecanismo de control marcado en el checklist Art. 28.2."
                ),
                affected_rat_ids=list(vendor.linked_rat_ids),
            )
        )

    # R-VND-05: Cruce de impacto en cascada con RAT (Art. 9 / menores y referencias inexistentes)
    missing_rat_ids = [rid for rid in vendor.linked_rat_ids if rid not in rat_by_id]
    if missing_rat_ids:
        signals.append(
            VendorSignal(
                vendor_id=vendor.id,
                rule_triggered="R-VND-05",
                severity="medium",
                legal_ref="Art. 28 / Art. 30 RGPD",
                explanation=(
                    f"El encargado referencia actividades RAT inexistentes: {', '.join(missing_rat_ids)}."
                ),
                affected_rat_ids=missing_rat_ids,
            )
        )

    sensitive_rat_ids = [
        rid
        for rid in vendor.linked_rat_ids
        if rid in rat_by_id
        and (rat_by_id[rid].has_special_categories or rat_by_id[rid].involves_minors)
    ]
    has_prior_open_signals = any(s.rule_triggered in {"R-VND-01", "R-VND-02", "R-VND-03", "R-VND-04"} for s in signals)
    high_crit_stale = (
        vendor.criticality == "high"
        and add_calendar_months(vendor.last_assessed_at, 12) < today
    )
    if sensitive_rat_ids and (has_prior_open_signals or high_crit_stale):
        signals.append(
            VendorSignal(
                vendor_id=vendor.id,
                rule_triggered="R-VND-05",
                severity="high",
                legal_ref="Art. 28.1 / Art. 32 / Art. 9 RGPD",
                explanation=(
                    f"Impacto en cascada sobre tratamientos sensibles o con menores "
                    f"({', '.join(sensitive_rat_ids)}) por señales abiertas o criticidad alta sin auditoría reciente."
                ),
                affected_rat_ids=sensitive_rat_ids,
            )
        )

    return signals
