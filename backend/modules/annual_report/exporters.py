from datetime import date, timedelta
from typing import Any

from reportlab.lib.units import mm
from reportlab.platypus import Spacer

from backend.core.audit_ledger import SQLiteAuditLedgerRepository
from backend.core.pdf_exporter import (
    build_pdf_document,
    make_data_table,
    make_kv_table,
    make_paragraph,
    make_section_heading,
)
from backend.modules.capa.repository import SQLiteCAPARepository
from backend.modules.crosswalk.rules import evaluate_compliance_crosswalk
from backend.modules.dpo_opinions.exporters import DECISION_LABELS, RISK_LABELS
from backend.modules.dpo_opinions.repository import SQLiteDPOOpinionRepository
from backend.modules.dsar_ops.analytics import compute_privacy_ops_kpis
from backend.modules.dsar_ops.repository import SQLiteDSARRepository
from backend.modules.evidence_vault.repository import SQLiteEvidenceVaultRepository
from backend.modules.incidents.repository import SQLiteIncidentRepository
from backend.modules.incidents.risk import compute_enisa_risk
from backend.modules.incidents.rules import evaluate_regulatory_deadlines
from backend.modules.privacy_gate.repository import SQLitePrivacyGateRepository
from backend.modules.rat_grc.repository import SQLiteRATRepository
from backend.modules.rat_grc.risk_repository import SQLiteRATRiskRepository
from backend.modules.retention.repository import SQLiteRetentionRepository
from backend.modules.shadow_data.repository import SQLiteShadowDataRepository
from backend.modules.training.repository import SQLiteTrainingRepository
from backend.modules.vendors.repository import SQLiteVendorRepository

ANNUAL_REPORT_RULES_VERSION = "1.0.0"


def _in_range(dt: date | None, start_date: date, end_date: date) -> bool:
    if dt is None:
        return True
    return start_date <= dt <= end_date


def _parse_iso_date(raw: str | None) -> date | None:
    if not raw:
        return None
    try:
        return date.fromisoformat(raw[:10])
    except ValueError:
        return None


def build_annual_report_data(
    *,
    workspace_name: str,
    database_url: str,
    start_date: date | None = None,
    end_date: date | None = None,
) -> dict[str, Any]:
    """Compila de forma determinista la Memoria Anual del DPO (Art. 38.3 RGPD)."""
    today = date.today()
    effective_end = end_date or today
    effective_start = start_date or (effective_end - timedelta(days=365))

    rat_repo = SQLiteRATRepository(database_url=database_url)
    risk_repo = SQLiteRATRiskRepository(database_url=database_url)
    shadow_repo = SQLiteShadowDataRepository(database_url=database_url)
    inc_repo = SQLiteIncidentRepository(database_url=database_url)
    dsar_repo = SQLiteDSARRepository(database_url=database_url)
    vendor_repo = SQLiteVendorRepository(database_url=database_url)
    capa_repo = SQLiteCAPARepository(database_url=database_url)
    ret_repo = SQLiteRetentionRepository(database_url=database_url)
    trn_repo = SQLiteTrainingRepository(database_url=database_url)
    pg_repo = SQLitePrivacyGateRepository(database_url=database_url)
    opinion_repo = SQLiteDPOOpinionRepository(database_url=database_url)
    ev_repo = SQLiteEvidenceVaultRepository(database_url=database_url)
    ledger_repo = SQLiteAuditLedgerRepository(database_url=database_url)

    for repo in (
        rat_repo,
        risk_repo,
        shadow_repo,
        inc_repo,
        dsar_repo,
        vendor_repo,
        capa_repo,
        ret_repo,
        trn_repo,
        pg_repo,
        opinion_repo,
        ev_repo,
        ledger_repo,
    ):
        repo.init_schema()

    rat_list = rat_repo.list_all()
    shadow_list = shadow_repo.list_all()
    inc_all = inc_repo.list_all()
    dsar_all = dsar_repo.list_all()
    vendor_list = vendor_repo.list_all()
    dpia_map = rat_repo.list_latest_dpia_by_activity()
    ai_map = rat_repo.list_latest_ai_act_by_activity()
    tia_map = vendor_repo.list_latest_tia_by_vendor()
    capa_list = capa_repo.list_actions()
    dpia_full_map = risk_repo.list_latest_dpia_full_by_activity()
    lia_map = risk_repo.list_latest_lia_by_activity()
    toms_map = risk_repo.list_toms_by_activity()
    vsec_map = vendor_repo.list_security_postures()
    ret_map = ret_repo.list_schedules()
    trn_all = trn_repo.list_all()
    pg_list = pg_repo.list_all()
    opinions_all = opinion_repo.list_all()
    evidences = ev_repo.list_items()
    ledger_ver = ledger_repo.verify_chain()

    dsar_in_period = [
        d for d in dsar_all if _in_range(d.received_at, effective_start, effective_end)
    ]
    inc_in_period = [
        t
        for t in inc_all
        if _in_range(t.detected_at_utc.date(), effective_start, effective_end)
    ]
    trn_in_period = [
        s
        for s in trn_all
        if _in_range(_parse_iso_date(s.delivered_at_utc), effective_start, effective_end)
    ]
    opinions_in_period = [
        o for o in opinions_all if _in_range(o.opinion_date, effective_start, effective_end)
    ]

    crosswalk = evaluate_compliance_crosswalk(
        rat_activities=rat_list,
        shadow_scans=shadow_list,
        incident_tickets=inc_all,
        dsar_requests=dsar_all,
        vendors=vendor_list,
        dpia_by_activity=dpia_map,
        dpia_full_by_activity=dpia_full_map,
        lia_by_activity=lia_map,
        toms_by_activity=toms_map,
        ai_act_by_activity=ai_map,
        tia_by_vendor=tia_map,
        vendor_security_by_vendor=vsec_map,
        retention_by_activity=ret_map,
        training_sessions=trn_all,
        capa_actions=capa_list,
        privacy_gate_assessments=pg_list,
        ledger_verification=ledger_ver,
    )
    kpis = compute_privacy_ops_kpis(
        dsar_requests=dsar_all,
        rat_activities=rat_list,
        shadow_scans=shadow_list,
        incident_tickets=inc_all,
        vendors=vendor_list,
        dpia_screenings_by_activity=dpia_map,
        tia_assessments_by_vendor=tia_map,
        ai_act_by_activity=ai_map,
        capa_actions=capa_list,
        dpia_full_by_activity=dpia_full_map,
        lia_by_activity=lia_map,
        toms_by_activity=toms_map,
        vendor_security_by_vendor=vsec_map,
        retention_by_activity=ret_map,
        training_sessions=trn_all,
        privacy_gate_assessments=pg_list,
        dpo_opinions=opinions_all,
        framework_scores=[s.model_dump(mode="json") for s in crosswalk.framework_scores],
    )

    capa_closed = sum(1 for a in capa_list if a.status == "verified_closed")
    capa_closure_pct = round((capa_closed / len(capa_list)) * 100, 1) if capa_list else 100.0

    aepd_notifiable = 0
    nis2_notifiable = 0
    for ticket in inc_in_period:
        risk = compute_enisa_risk(ticket)
        clocks = evaluate_regulatory_deadlines(ticket, risk)
        if any(c.applies and c.clock_id == "RGPD-72H" for c in clocks):
            aepd_notifiable += 1
        if any(c.applies and c.clock_id == "NIS2-24H" for c in clocks):
            nis2_notifiable += 1

    risk_assumed_opinions = [o for o in opinions_all if o.is_high_risk_assumed]
    intl_vendors = sum(1 for v in vendor_list if v.international_transfer)

    return {
        "workspace": workspace_name,
        "rules_version": ANNUAL_REPORT_RULES_VERSION,
        "period_start": effective_start.isoformat(),
        "period_end": effective_end.isoformat(),
        "kpis": kpis.model_dump(mode="json"),
        "crosswalk": {
            "overall_compliance_pct": crosswalk.overall_coverage_pct,
            "frameworks": [s.model_dump(mode="json") for s in crosswalk.framework_scores],
            "gaps_count": sum(1 for c in crosswalk.controls if c.status == "gap"),
            "partial_count": sum(1 for c in crosswalk.controls if c.status == "partial"),
        },
        "dsar_period": {
            "period_count": len(dsar_in_period),
            "total_count": kpis.dsar_total_requests,
            "overdue_count": kpis.dsar_overdue_count,
            "sla_compliance_pct": kpis.dsar_sla_compliance_pct,
        },
        "incidents_period": {
            "period_count": len(inc_in_period),
            "total_count": kpis.incidents_total_tickets,
            "aepd_72h_triggered": aepd_notifiable,
            "nis2_24h_triggered": nis2_notifiable,
            "high_risk_count": kpis.incidents_high_risk,
        },
        "vendors_summary": {
            "total": len(vendor_list),
            "dpa_signed": sum(1 for v in vendor_list if v.dpa_status == "signed"),
            "dpa_gaps": kpis.vendors_dpa_gaps,
            "international_transfers": intl_vendors,
            "tia_blocked": kpis.vendors_tia_blocked,
            "tia_high_risk": kpis.vendors_tia_high_risk,
        },
        "capa_summary": {
            "total": len(capa_list),
            "closed": capa_closed,
            "open": kpis.capa_open_count,
            "overdue": kpis.capa_overdue_count,
            "closure_rate_pct": capa_closure_pct,
        },
        "training_summary": {
            "period_sessions": len(trn_in_period),
            "total_sessions": len(trn_all),
            "expired_sessions": kpis.training_expired_count,
            "avg_completion_pct": kpis.training_avg_completion_pct,
        },
        "opinions_summary": {
            "period_count": len(opinions_in_period),
            "total_count": len(opinions_all),
            "high_risk_assumed_count": len(risk_assumed_opinions),
            "high_risk_assumed_items": [
                {
                    "opinion_id": o.opinion_id,
                    "opinion_date": o.opinion_date.isoformat(),
                    "department": o.requesting_department,
                    "subject": o.subject,
                    "risk_level": RISK_LABELS.get(o.risk_level, o.risk_level),
                    "decision": DECISION_LABELS.get(o.management_decision, o.management_decision),
                    "rationale": o.management_rationale,
                }
                for o in risk_assumed_opinions
            ],
        },
        "evidences_count": len(evidences),
        "ledger": ledger_ver.model_dump(mode="json"),
        "requires_human_review": True,
    }


def build_annual_report_markdown(report: dict[str, Any]) -> str:
    cw = report["crosswalk"]
    dsar = report["dsar_period"]
    inc = report["incidents_period"]
    vnd = report["vendors_summary"]
    capa = report["capa_summary"]
    trn = report["training_summary"]
    ops = report["opinions_summary"]
    ledger = report["ledger"]
    kpis = report["kpis"]

    lines = [
        f"# Memoria Anual del Delegado de Protección de Datos (Art. 38.3 RGPD) — {report['workspace']}",
        "",
        f"- **Periodo analizado:** `{report['period_start']}` a `{report['period_end']}`",
        f"- **Cumplimiento global Multinormativo:** **{cw['overall_compliance_pct']}%** (Brechas: {cw['gaps_count']}, Parciales: {cw['partial_count']})",
        f"- **Integridad del Libro Mayor SHA-256:** `{ledger['status']}` ({ledger['total_events']} eventos, Head: `{ledger['head_hash'][:16]}...`)",
        f"- **Evidencias custodiadas en Bóveda SHA-256:** {report['evidences_count']}",
        "",
        "## 1. Evolución de los 5 Pilares y Matriz Multinormativa",
        f"- **RAT Vivo (Art. 30):** {kpis['rat_total_activities']} tratamientos ({kpis['rat_validated_pct']}% validados por DPO; {kpis['rat_critical_findings']} señales críticas; {kpis['rat_dpia_required']} EIPD requeridas).",
        f"- **Shadow Data:** {kpis['shadow_total_scans']} escaneos ({kpis['shadow_critical_findings']} hallazgos críticos).",
        f"- **Proveedores Art. 28:** {vnd['total']} encargados ({vnd['dpa_signed']} con DPA firmado, {vnd['dpa_gaps']} con brechas DPA, {vnd['international_transfers']} con transferencias internacionales, {vnd['tia_blocked']} TIA bloqueadas).",
        f"- **DSAR / ARSOPOL:** {dsar['period_count']} solicitudes en el periodo ({dsar['total_count']} totales, SLA {dsar['sla_compliance_pct']}%, vencidas: {dsar['overdue_count']}).",
        f"- **Incidentes SOC ↔ DPO:** {inc['period_count']} incidentes en el periodo ({inc['aepd_72h_triggered']} con reloj 72h AEPD, {inc['nis2_24h_triggered']} con alerta temprana 24h NIS2/CSIRT).",
        "",
        "### Cobertura por Marco Normativo",
        "| Marco | Cobertura % | Cubiertos | Parciales | Brechas |",
        "|---|---:|---:|---:|---:|",
    ]
    for fw in cw["frameworks"]:
        lines.append(
            f"| {fw['label']} | {fw['coverage_pct']}% | {fw['covered_count']} | {fw['partial_count']} | {fw['gap_count']} |"
        )

    lines.extend(
        [
            "",
            "## 2. Remediación (CAPA) y Formación (Art. 39.1.b RGPD)",
            f"- **Planes de Acción CAPA:** {capa['closed']}/{capa['total']} cerrados ({capa['closure_rate_pct']}%), abiertos: {capa['open']}, vencidos: {capa['overdue']}.",
            f"- **Formación y Concienciación:** {trn['period_sessions']} sesiones en el periodo ({trn['total_sessions']} totales), cobertura media {trn['avg_completion_pct']}%, caducadas: {trn['expired_sessions']}.",
            "",
            "## 3. Dictámenes del DPO y Riesgos Asumidos por Dirección (Art. 39.1.a / Art. 38.3)",
            f"- Dictámenes emitidos en el periodo: {ops['period_count']} (total histórico: {ops['total_count']}).",
            f"- **Dictámenes de riesgo Alto/Crítico rechazados (riesgo asumido por Dirección):** **{ops['high_risk_assumed_count']}**.",
        ]
    )
    if ops["high_risk_assumed_items"]:
        lines.append("")
        lines.append("| ID | Fecha | Departamento | Asunto | Riesgo | Justificación Dirección |")
        lines.append("|---|---|---|---|---|---|")
        for item in ops["high_risk_assumed_items"]:
            lines.append(
                f"| {item['opinion_id']} | {item['opinion_date']} | {item['department']} | {item['subject']} | {item['risk_level']} | {item['rationale'] or 'Sin justificación'} |"
            )

    lines.extend(
        [
            "",
            "> **Aviso de supervisión humana (Human-in-the-loop):** Documento determinista generado por DataLedger. Requiere revisión y firma final del Delegado de Protección de Datos antes de su presentación al Consejo de Administración.",
            "",
        ]
    )
    return "\n".join(lines)


def build_annual_report_pdf(report: dict[str, Any]) -> bytes:
    """Maqueta la Memoria Anual del DPO (Art. 38.3 RGPD) en PDF A4 con SHA-256."""
    cw = report["crosswalk"]
    dsar = report["dsar_period"]
    inc = report["incidents_period"]
    vnd = report["vendors_summary"]
    capa = report["capa_summary"]
    trn = report["training_summary"]
    ops = report["opinions_summary"]
    ledger = report["ledger"]
    kpis = report["kpis"]

    flowables: list[Any] = [
        make_section_heading("1. Resumen Ejecutivo y Estado de Integridad"),
        make_kv_table(
            [
                ("Periodo de rendición de cuentas", f"{report['period_start']} a {report['period_end']}"),
                ("Cumplimiento global multinormativo", f"{cw['overall_compliance_pct']}% (Brechas: {cw['gaps_count']}, Parciales: {cw['partial_count']})"),
                ("Integridad Libro Mayor SHA-256", f"{ledger['status'].upper()} | {ledger['total_events']} eventos | Head: {ledger['head_hash'][:24]}..."),
                ("Evidencias verificables en Bóveda", str(report["evidences_count"])),
                ("Riesgos Altos/Críticos asumidos por Dirección", str(ops["high_risk_assumed_count"])),
            ],
            col_widths=[68 * mm, 114 * mm],
        ),
        Spacer(1, 3 * mm),
        make_section_heading("2. Cobertura por Marco Normativo (RGPD, LOPDGDD, ENS, NIS2, EU AI Act)"),
        make_data_table(
            ["Marco Normativo", "Cobertura %", "Cubiertos", "Parciales", "Brechas"],
            [
                [
                    fw["label"],
                    f"{fw['coverage_pct']}%",
                    str(fw["covered_count"]),
                    str(fw["partial_count"]),
                    str(fw["gap_count"]),
                ]
                for fw in cw["frameworks"]
            ],
            col_widths=[62 * mm, 30 * mm, 30 * mm, 30 * mm, 30 * mm],
        ),
        Spacer(1, 3 * mm),
        make_section_heading("3. Operativa de Privacidad, Incidentes, Terceros, CAPA y Formación"),
        make_kv_table(
            [
                ("RAT Vivo (Art. 30)", f"{kpis['rat_total_activities']} tratamientos | {kpis['rat_validated_pct']}% validados | {kpis['rat_critical_findings']} señales críticas | {kpis['rat_dpia_required']} EIPD req."),
                ("Derechos DSAR / ARSOPOL", f"{dsar['period_count']} en periodo ({dsar['total_count']} totales) | SLA: {dsar['sla_compliance_pct']}% | Vencidas: {dsar['overdue_count']}"),
                ("Incidentes SOC <-> DPO", f"{inc['period_count']} en periodo | Reloj AEPD 72h: {inc['aepd_72h_triggered']} | Alerta NIS2 24h: {inc['nis2_24h_triggered']}"),
                ("Proveedores Art. 28 y TIA", f"{vnd['total']} proveedores | DPA firmados: {vnd['dpa_signed']} | Brechas DPA: {vnd['dpa_gaps']} | TIAs bloqueadas: {vnd['tia_blocked']}"),
                ("Planes de Acción (CAPA)", f"Tasa cierre: {capa['closure_rate_pct']}% ({capa['closed']}/{capa['total']}) | Abiertos: {capa['open']} | Vencidos: {capa['overdue']}"),
                ("Formación Art. 39.1.b", f"{trn['period_sessions']} sesiones en periodo | Cobertura media: {trn['avg_completion_pct']}% | Caducadas: {trn['expired_sessions']}"),
            ],
            col_widths=[56 * mm, 126 * mm],
        ),
        Spacer(1, 3 * mm),
        make_section_heading("4. Dictámenes del DPO y Riesgos Asumidos por Dirección (Art. 39.1.a)"),
    ]

    if ops["high_risk_assumed_items"]:
        flowables.append(
            make_paragraph(
                "ATENCIÓN AL CONSEJO: Existen dictámenes con riesgo Alto o Crítico rechazados por Dirección (riesgo formalmente asumido frente al criterio del DPD):"
            )
        )
        flowables.append(Spacer(1, 1.5 * mm))
        flowables.append(
            make_data_table(
                ["ID", "Fecha", "Departamento", "Asunto", "Riesgo", "Justificación Dirección"],
                [
                    [
                        item["opinion_id"],
                        item["opinion_date"],
                        item["department"],
                        item["subject"],
                        item["risk_level"],
                        item["rationale"] or "No documentada",
                    ]
                    for item in ops["high_risk_assumed_items"]
                ],
                col_widths=[18 * mm, 21 * mm, 27 * mm, 42 * mm, 16 * mm, 58 * mm],
            )
        )
    else:
        flowables.append(
            make_paragraph(
                f"Total de dictámenes emitidos en el periodo: {ops['period_count']} (histórico: {ops['total_count']}). No constan riesgos Altos o Críticos asumidos en contra del criterio del DPD."
            )
        )

    return build_pdf_document(
        title="Memoria Anual del Delegado de Protección de Datos (Art. 38.3 RGPD)",
        subtitle=f"Informe ejecutivo anual para Alta Dirección | Periodo {report['period_start']} a {report['period_end']}",
        workspace_name=report["workspace"],
        rules_version=ANNUAL_REPORT_RULES_VERSION,
        payload_for_hash=report,
        flowables=flowables,
    )
