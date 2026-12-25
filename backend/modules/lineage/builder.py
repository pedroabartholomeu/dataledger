from datetime import date

from backend.modules.lineage.models import (
    CountryTier,
    LineageEdge,
    LineageGraph,
    LineageNode,
    LineageRiskLevel,
    LineageSummary,
)
from backend.modules.rat_grc.ai_act import AIActAssessmentResult
from backend.modules.rat_grc.dpia import DPIAScreeningResult
from backend.modules.rat_grc.models import TreatmentActivity
from backend.modules.rat_grc.rules import evaluate_treatment_compliance
from backend.modules.vendors.models import VendorProcessor
from backend.modules.vendors.rules import EEA_COUNTRY_CODES, evaluate_vendor_compliance
from backend.modules.vendors.tia import ADEQUACY_COUNTRY_CODES, TIAAssessmentResult

LINEAGE_RULES_VERSION = "1.0.0"

_RISK_ORDER: dict[LineageRiskLevel, int] = {
    "low": 0,
    "medium": 1,
    "high": 2,
    "critical": 3,
}


def _max_risk(*levels: LineageRiskLevel) -> LineageRiskLevel:
    return max(levels, key=lambda lvl: _RISK_ORDER[lvl])


def _country_tier(
    code: str,
    us_vendors_all_dpf: bool,
) -> CountryTier:
    if code in EEA_COUNTRY_CODES:
        return "eea"
    if code in ADEQUACY_COUNTRY_CODES:
        return "adequate_or_dpf"
    if code == "US" and us_vendors_all_dpf:
        return "adequate_or_dpf"
    return "non_adequate_third_country"


def _country_risk(tier: CountryTier) -> LineageRiskLevel:
    if tier == "non_adequate_third_country":
        return "high"
    return "low"


def _country_subtitle(tier: CountryTier) -> str:
    if tier == "eea":
        return "EEE (libre flujo)"
    if tier == "adequate_or_dpf":
        return "Adecuación / DPF"
    return "Tercer país sin adecuación"


def build_data_lineage_graph(
    activities: list[TreatmentActivity],
    vendors: list[VendorProcessor],
    dpia_by_activity: dict[str, DPIAScreeningResult],
    ai_act_by_activity: dict[str, AIActAssessmentResult],
    tia_by_vendor: dict[str, TIAAssessmentResult],
    reference_date: date | None = None,
) -> LineageGraph:
    """Construye de forma determinista el grafo dirigido de linaje de datos en 4 columnas."""
    today = reference_date or date.today()
    nodes_by_id: dict[str, LineageNode] = {}
    edges_by_key: dict[tuple[str, str, str], LineageEdge] = {}

    # Determinar si todos los encargados que referencian US cuentan con certificación EU-US DPF
    us_vendors: list[VendorProcessor] = []
    for vendor in vendors:
        refs_us = (
            vendor.country == "US"
            or "US" in vendor.processing_locations
            or any(sub.country == "US" for sub in vendor.subprocessors)
        )
        if refs_us:
            us_vendors.append(vendor)
    us_vendors_all_dpf = bool(us_vendors) and all(
        (tia := tia_by_vendor.get(v.id)) is not None and tia.input_snapshot.eu_us_dpf_certified
        for v in us_vendors
    )

    # Columna 1: Tratamientos RAT
    for act in sorted(activities, key=lambda a: a.id):
        findings = evaluate_treatment_compliance(act, reference_date=today)
        dpia = dpia_by_activity.get(act.id)
        ai_act = ai_act_by_activity.get(act.id)

        alerts: list[str] = []
        risk: LineageRiskLevel = "low"

        crit_count = sum(1 for f in findings if f.severity == "critical")
        if crit_count > 0:
            alerts.append(f"{crit_count} señal(es) crítica(s) Art. 32")
            risk = _max_risk(risk, "critical")
        elif findings:
            alerts.append(f"{len(findings)} señal(es) Art. 32")
            risk = _max_risk(risk, "medium")

        if dpia is not None:
            if dpia.outcome == "dpia_required" and dpia.dpo_decision == "pending":
                alerts.append("EIPD Art. 35 pendiente de decisión DPO")
                risk = _max_risk(risk, "high")
            elif dpia.outcome == "dpia_recommended" and dpia.dpo_decision == "pending":
                alerts.append("EIPD Art. 35 recomendada")
                risk = _max_risk(risk, "medium")

        if ai_act is not None:
            if ai_act.risk_tier == "prohibited":
                alerts.append("IA prohibida (Art. 5 EU AI Act)")
                risk = _max_risk(risk, "critical")
            elif ai_act.risk_tier == "high_risk":
                alerts.append("IA alto riesgo (Anexo III)")
                risk = _max_risk(risk, "high")
                if ai_act.fria_required and not ai_act.input_snapshot.fria_completed:
                    alerts.append("FRIA Art. 27 pendiente")
                if ai_act.dpia_linkage_warning:
                    alerts.append("Incoherencia EIPD / AI Act (R-AIA-05)")

        nodes_by_id[act.id] = LineageNode(
            id=act.id,
            column=1,
            node_type="rat",
            label=act.name,
            subtitle=f"{act.id} · {act.department}",
            risk_level=risk,
            alerts=alerts,
            metadata={
                "rat_id": act.id,
                "department": act.department,
                "has_special_categories": act.has_special_categories,
                "involves_minors": act.involves_minors,
                "dpia_outcome": dpia.outcome if dpia else None,
                "dpia_decision": dpia.dpo_decision if dpia else None,
                "ai_act_risk_tier": ai_act.risk_tier if ai_act else None,
                "fria_required": ai_act.fria_required if ai_act else False,
                "open_signals_count": len(findings),
            },
        )

    # helper para crear/reutilizar nodos de país (columna 4)
    def ensure_country(code: str) -> LineageNode:
        norm = code.strip().upper()
        cid = f"COUNTRY-{norm}"
        if cid not in nodes_by_id:
            tier = _country_tier(norm, us_vendors_all_dpf)
            c_alerts: list[str] = []
            if tier == "non_adequate_third_country":
                c_alerts.append(f"Jurisdicción fuera EEE sin adecuación ({norm})")
            nodes_by_id[cid] = LineageNode(
                id=cid,
                column=4,
                node_type="country",
                label=norm,
                subtitle=_country_subtitle(tier),
                risk_level=_country_risk(tier),
                alerts=c_alerts,
                metadata={"country_code": norm, "tier": tier},
            )
        return nodes_by_id[cid]

    # Columnas 2, 3 y 4: Encargados, Subencargados y Jurisdicciones
    for vendor in sorted(vendors, key=lambda v: v.id):
        v_signals = evaluate_vendor_compliance(vendor, activities, reference_date=today)
        tia = tia_by_vendor.get(vendor.id)

        v_alerts: list[str] = []
        v_risk: LineageRiskLevel = "low"

        if vendor.dpa_status in {"missing", "expired"}:
            status_es = "ausente" if vendor.dpa_status == "missing" else "vencido"
            v_alerts.append(f"DPA {status_es} (Art. 28.3)")
            v_risk = _max_risk(v_risk, "critical")
        elif any(s.severity == "critical" for s in v_signals):
            v_alerts.append("Señal crítica Art. 28")
            v_risk = _max_risk(v_risk, "critical")
        elif v_signals:
            v_alerts.append(f"{len(v_signals)} señal(es) Art. 28")
            v_risk = _max_risk(v_risk, "high" if any(s.severity == "high" for s in v_signals) else "medium")

        if tia is not None:
            if tia.outcome == "transfer_blocked_unmitigated" or tia.dpo_decision == "suspended":
                v_alerts.append("TIA bloqueada / suspendida (Schrems II)")
                v_risk = _max_risk(v_risk, "critical")
            elif tia.outcome == "transfer_high_risk_action_required":
                v_alerts.append("TIA de alto riesgo (acción requerida)")
                v_risk = _max_risk(v_risk, "high")

        nodes_by_id[vendor.id] = LineageNode(
            id=vendor.id,
            column=2,
            node_type="vendor",
            label=vendor.name,
            subtitle=f"{vendor.id} · {vendor.country} · DPA {vendor.dpa_status}",
            risk_level=v_risk,
            alerts=v_alerts,
            metadata={
                "vendor_id": vendor.id,
                "service_category": vendor.service_category,
                "dpa_status": vendor.dpa_status,
                "tia_outcome": tia.outcome if tia else None,
                "tia_dpo_decision": tia.dpo_decision if tia else None,
                "criticality": vendor.criticality,
                "country": vendor.country,
                "open_signals_count": len(v_signals),
            },
        )

        # Aristas RAT -> VND
        for rat_id in sorted(set(vendor.linked_rat_ids)):
            if rat_id in nodes_by_id:
                key = (rat_id, vendor.id, "uses_processor")
                edge_risk = _max_risk(nodes_by_id[rat_id].risk_level, v_risk)
                is_intl = vendor.international_transfer or vendor.country not in EEA_COUNTRY_CODES
                edges_by_key[key] = LineageEdge(
                    id=f"{rat_id}->{vendor.id}",
                    source=rat_id,
                    target=vendor.id,
                    relation="uses_processor",
                    is_international_transfer=is_intl,
                    risk_level=edge_risk,
                )

        # Aristas VND -> SUB -> COUNTRY
        for idx, sub in enumerate(vendor.subprocessors, start=1):
            sub_id = f"SUB-{vendor.id}-{idx:02d}"
            sub_country = ensure_country(sub.country)
            sub_alerts: list[str] = []
            sub_risk: LineageRiskLevel = "low"
            if not vendor.art28_clauses_checklist.subprocessor_authorization:
                sub_alerts.append("Subencargado sin autorización Art. 28.2")
                sub_risk = _max_risk(sub_risk, "medium")
            if sub_country.metadata["tier"] == "non_adequate_third_country":
                sub_alerts.append(f"Ubicado en tercer país sin adecuación ({sub.country})")
                sub_risk = _max_risk(sub_risk, "high")

            nodes_by_id[sub_id] = LineageNode(
                id=sub_id,
                column=3,
                node_type="subprocessor",
                label=sub.name,
                subtitle=f"{sub.country} · {sub.purpose}",
                risk_level=sub_risk,
                alerts=sub_alerts,
                metadata={
                    "vendor_id": vendor.id,
                    "country": sub.country,
                    "purpose": sub.purpose,
                },
            )

            e_vs_key = (vendor.id, sub_id, "delegates_subprocessor")
            edges_by_key[e_vs_key] = LineageEdge(
                id=f"{vendor.id}->{sub_id}",
                source=vendor.id,
                target=sub_id,
                relation="delegates_subprocessor",
                is_international_transfer=sub.country not in EEA_COUNTRY_CODES,
                risk_level=_max_risk(v_risk, sub_risk),
            )

            e_sc_key = (sub_id, sub_country.id, "processes_in_country")
            edges_by_key[e_sc_key] = LineageEdge(
                id=f"{sub_id}->{sub_country.id}",
                source=sub_id,
                target=sub_country.id,
                relation="processes_in_country",
                is_international_transfer=sub.country not in EEA_COUNTRY_CODES,
                risk_level=_max_risk(sub_risk, sub_country.risk_level),
            )

        # Aristas directas VND -> COUNTRY (por país del proveedor y ubicaciones declaradas)
        vendor_countries = sorted({vendor.country, *vendor.processing_locations})
        for code in vendor_countries:
            if not code:
                continue
            c_node = ensure_country(code)
            e_vc_key = (vendor.id, c_node.id, "processes_in_country")
            edges_by_key[e_vc_key] = LineageEdge(
                id=f"{vendor.id}->{c_node.id}",
                source=vendor.id,
                target=c_node.id,
                relation="processes_in_country",
                is_international_transfer=code not in EEA_COUNTRY_CODES,
                risk_level=_max_risk(v_risk, c_node.risk_level),
            )

    nodes = sorted(nodes_by_id.values(), key=lambda n: (n.column, n.id))
    edges = sorted(edges_by_key.values(), key=lambda e: (e.source, e.target, e.relation))

    summary = LineageSummary(
        rat_count=sum(1 for n in nodes if n.node_type == "rat"),
        vendor_count=sum(1 for n in nodes if n.node_type == "vendor"),
        subprocessor_count=sum(1 for n in nodes if n.node_type == "subprocessor"),
        country_count=sum(1 for n in nodes if n.node_type == "country"),
        total_edges=len(edges),
        international_transfer_edges=sum(1 for e in edges if e.is_international_transfer),
        alert_nodes_count=sum(1 for n in nodes if n.alerts),
        alert_flows_count=sum(1 for e in edges if e.risk_level in {"high", "critical"}),
    )

    return LineageGraph(
        rules_version=LINEAGE_RULES_VERSION,
        nodes=nodes,
        edges=edges,
        summary=summary,
        requires_human_review=True,
    )
