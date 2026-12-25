from typing import Any

from reportlab.lib.units import mm
from reportlab.platypus import Spacer

from backend.core.pdf_exporter import (
    STYLE_MONO,
    build_pdf_document,
    make_data_table,
    make_kv_table,
    make_paragraph,
    make_section_heading,
)


def _format_dpia_status(screening: dict[str, Any] | None) -> str:
    if not screening:
        return "Sin cribado"
    if screening.get("dpo_decision") == "exempted_with_rationale":
        return "Exenta DPO"
    outcome = screening.get("outcome")
    if outcome == "dpia_required":
        return "EIPD Req."
    if outcome == "dpia_recommended":
        return "Revisar"
    return "No req."


def _format_ai_act_status(assessment: dict[str, Any] | None) -> str:
    if not assessment:
        return "N/A"
    tier = assessment.get("risk_tier")
    if tier == "prohibited":
        return "Prohibida"
    if tier == "high_risk":
        return "Alto riesgo (FRIA)" if assessment.get("fria_required") else "Alto riesgo"
    if tier == "limited_risk":
        return "Limitado"
    if tier == "minimal_risk":
        return "Mínimo"
    return "N/A"


def build_rat_pdf(
    evaluated_entries: list[dict[str, Any]],
    workspace_name: str,
    rules_version: str,
) -> bytes:
    flowables: list[Any] = [
        make_section_heading(f"Inventario de Actividades de Tratamiento ({len(evaluated_entries)})"),
    ]
    if not evaluated_entries:
        flowables.append(make_paragraph("No hay actividades de tratamiento registradas en este workspace."))
    else:
        headers = [
            "ID",
            "Tratamiento / Dept.",
            "Base Legal",
            "Art. 9",
            "Conservación",
            "Señales Art. 32",
            "EIPD Art. 35",
            "EU AI Act",
            "DPO",
        ]
        rows: list[list[Any]] = []
        for entry in evaluated_entries:
            act = entry.get("activity", {})
            findings = entry.get("findings", [])
            crit = sum(1 for f in findings if f.get("severity") == "critical")
            sig_txt = "0 (Conforme)" if not findings else f"{len(findings)} ({crit} crít.)"
            rows.append(
                [
                    act.get("id", ""),
                    f"{act.get('name', '')}\n({act.get('department', '')})",
                    act.get("legal_basis", ""),
                    "Sí" if act.get("has_special_categories") else "No",
                    act.get("retention_period", ""),
                    sig_txt,
                    _format_dpia_status(entry.get("latest_dpia_screening")),
                    _format_ai_act_status(entry.get("latest_ai_act_assessment")),
                    "Validado" if act.get("dpo_validated") else "Pendiente",
                ]
            )
        # Ancho útil en A4 landscape: 297 - 28 = 269 mm (tabla usa 249 mm)
        col_widths = [17 * mm, 46 * mm, 36 * mm, 12 * mm, 38 * mm, 25 * mm, 22 * mm, 32 * mm, 21 * mm]
        flowables.append(make_data_table(headers, rows, col_widths))

        # Detalle de señales abiertas Art. 32
        all_findings = [
            (entry.get("activity", {}).get("id", ""), f)
            for entry in evaluated_entries
            for f in entry.get("findings", [])
        ]
        if all_findings:
            flowables.append(make_section_heading("Anexo de Señales Art. 32 (ISO 27001 / ENS)"))
            f_rows = [
                [
                    act_id,
                    f.get("rule_triggered", ""),
                    f.get("severity", ""),
                    f.get("legal_ref", ""),
                    f.get("explanation", ""),
                ]
                for act_id, f in all_findings
            ]
            flowables.append(
                make_data_table(
                    ["RAT ID", "Regla", "Severidad", "Referencia", "Explicación"],
                    f_rows,
                    [20 * mm, 22 * mm, 20 * mm, 40 * mm, 147 * mm],
                )
            )

    return build_pdf_document(
        title="Registro de Actividades de Tratamiento (Art. 30 RGPD)",
        subtitle="Incluye evaluación de controles técnicos Art. 32 y cribado EIPD Art. 35 (WP248 / AEPD).",
        workspace_name=workspace_name,
        rules_version=rules_version,
        payload_for_hash=evaluated_entries,
        flowables=flowables,
        landscape_mode=True,
    )


def build_vendors_pdf(
    evaluated_items: list[dict[str, Any]],
    workspace_name: str,
    rules_version: str,
) -> bytes:
    flowables: list[Any] = [
        make_section_heading(f"Encargados del Tratamiento registrados ({len(evaluated_items)})"),
    ]
    if not evaluated_items:
        flowables.append(make_paragraph("No hay encargados del tratamiento registrados en este workspace."))
    else:
        rows: list[list[Any]] = []
        for item in evaluated_items:
            v = item.get("vendor", {})
            sigs = item.get("signals", [])
            chk = v.get("art28_clauses_checklist", {})
            breach_h = (
                "N/D" if chk.get("breach_notification_hours") is None else f"{chk['breach_notification_hours']}h"
            )
            trans_txt = (
                f"Sí ({v.get('transfer_safeguard') or 'sin salvaguarda'})"
                if v.get("international_transfer")
                else "No"
            )
            latest_tia = item.get("latest_tia")
            if latest_tia:
                outcome_map = {
                    "transfer_allowed_adequate": "Adecuada",
                    "transfer_allowed_with_measures": "Con medidas",
                    "transfer_high_risk_action_required": "Alto riesgo",
                    "transfer_blocked_unmitigated": "Bloqueada",
                }
                tia_txt = outcome_map.get(latest_tia.get("outcome", ""), "Evaluada")
            elif v.get("international_transfer"):
                tia_txt = "Sin TIA"
            else:
                tia_txt = "EEE"
            rows.append(
                [
                    v.get("id", ""),
                    f"{v.get('name', '')}\n({v.get('service_category', '')})",
                    v.get("country", ""),
                    v.get("dpa_status", ""),
                    breach_h,
                    trans_txt,
                    tia_txt,
                    ", ".join(v.get("linked_rat_ids", [])) or "-",
                    str(len(v.get("subprocessors", []))),
                    str(len(sigs)),
                ]
            )
        col_widths = [18 * mm, 48 * mm, 12 * mm, 22 * mm, 16 * mm, 36 * mm, 26 * mm, 33 * mm, 18 * mm, 20 * mm]
        flowables.append(
            make_data_table(
                ["ID", "Proveedor / Servicio", "País", "DPA", "Brecha", "Transf. Int.", "TIA", "RAT", "Sub.", "Señales"],
                rows,
                col_widths,
            )
        )

    return build_pdf_document(
        title="Registro de Encargados del Tratamiento (Art. 28 RGPD)",
        subtitle="Control contractual Art. 28.3, transferencias internacionales Arts. 44-49 y cruce con RAT.",
        workspace_name=workspace_name,
        rules_version=rules_version,
        payload_for_hash=evaluated_items,
        flowables=flowables,
        landscape_mode=True,
    )


def build_incident_pdf(
    evaluated_detail: dict[str, Any],
    workspace_name: str,
    rules_version: str,
) -> bytes:
    ticket = evaluated_detail.get("ticket", {})
    risk = evaluated_detail.get("risk_breakdown", {})
    deadlines = evaluated_detail.get("deadlines", [])
    decisions = evaluated_detail.get("decisions", [])

    flowables: list[Any] = [
        make_section_heading("1. Ficha Técnica del Incidente"),
        make_kv_table(
            [
                ("ID / Título", f"{ticket.get('incident_id', '')} - {ticket.get('title', '')}"),
                ("Sistema origen", ticket.get("source_system", "")),
                ("Detección (UTC)", ticket.get("detected_at_utc", "")),
                ("Constancia responsable (UTC)", ticket.get("controller_awareness_at_utc") or "Pendiente"),
                ("Contención / Afectados est.", f"{ticket.get('containment_status', '')} / {ticket.get('estimated_affected_subjects', 0)}"),
                ("RAT vinculados", ", ".join(ticket.get("linked_rat_ids", [])) or "-"),
                ("Resumen técnico", ticket.get("technical_summary", "")),
            ],
            [52 * mm, 130 * mm],
        ),
        make_section_heading("2. Puntuación Explicable ENISA / AEPD"),
        make_kv_table(
            [
                ("Nivel / Score total", f"{risk.get('risk_level', '')} ({risk.get('total_score', 0)})"),
                ("Desglose (DPC * EI + CB)", f"DPC={risk.get('dpc_score', 0)} | EI={risk.get('ei_score', 0)} | CB={risk.get('cb_score', 0)}"),
                ("Factores", "; ".join(risk.get("factor_explanations", [])) or "-"),
            ],
            [52 * mm, 130 * mm],
        ),
        make_section_heading("3. Relojes Normativos Condicionales"),
        make_data_table(
            ["Reloj", "Régimen", "Obligación", "Estado", "Vence (UTC)"],
            [
                [
                    d.get("clock_id", ""),
                    d.get("regime", ""),
                    d.get("obligation_name", ""),
                    d.get("status", ""),
                    d.get("due_at_utc") or "-",
                ]
                for d in deadlines
            ],
            [24 * mm, 18 * mm, 66 * mm, 32 * mm, 42 * mm],
        ),
        make_section_heading(f"4. Decisiones DPO / CISO (append-only: {len(decisions)})"),
    ]
    if not decisions:
        flowables.append(make_paragraph("Sin decisiones registradas todavía."))
    else:
        flowables.append(
            make_data_table(
                ["Fecha UTC", "Actor / Rol", "AEPD / CSIRT / Titulares", "Motivación"],
                [
                    [
                        str(d.get("decided_at_utc", ""))[:19],
                        f"{d.get('decided_by', '')} ({d.get('role', '')})",
                        f"{'Sí' if d.get('notify_aepd') else 'No'} / {'Sí' if d.get('notify_csirt_nis2') else 'No'} / {'Sí' if d.get('notify_data_subjects') else 'No'}",
                        d.get("rationale", ""),
                    ]
                    for d in decisions
                ],
                [32 * mm, 38 * mm, 36 * mm, 76 * mm],
            )
        )

    art34 = evaluated_detail.get("latest_art34_exemption")
    if art34:
        flowables.append(make_section_heading("5. Exención Art. 34.3 RGPD"))
        flowables.append(
            make_kv_table(
                [
                    ("ID / Resultado", f"{art34.get('eval_id')} / {art34.get('outcome')}"),
                    ("Advertencia disponibilidad", "Sí" if art34.get("availability_impact_warning") else "No"),
                    ("Decisión DPO", f"{art34.get('dpo_decision')} ({art34.get('decided_by') or '-'})"),
                    ("Explicación", art34.get("explanation") or "-"),
                ],
                [52 * mm, 130 * mm],
            )
        )

    return build_pdf_document(
        title=f"Dossier de Incidente SOC ↔ DPO: {ticket.get('incident_id', '')}",
        subtitle="Triaje técnico-legal RGPD (Art. 33/34) y NIS2 (alerta temprana 24h CSIRT).",
        workspace_name=workspace_name,
        rules_version=rules_version,
        payload_for_hash=evaluated_detail,
        flowables=flowables,
        landscape_mode=False,
    )


def build_dsar_pdf(
    evaluated_detail: dict[str, Any],
    draft_text: str,
    workspace_name: str,
    rules_version: str,
) -> bytes:
    req = evaluated_detail.get("request", {})
    ev = evaluated_detail.get("evaluation", {})
    alerts = evaluated_detail.get("alerts", [])
    events = evaluated_detail.get("events", [])

    flowables: list[Any] = [
        make_section_heading("1. Datos de la Solicitud (Seudonimizada)"),
        make_kv_table(
            [
                ("ID / Ref. titular", f"{req.get('request_id', '')} / {req.get('requester_ref', '')}"),
                ("Derecho / Departamento", f"{req.get('right_type', '')} / {req.get('department_assigned', '')}"),
                ("Recibida / Estado", f"{req.get('received_at', '')} / {req.get('status', '')}"),
                ("Vencimiento base / efectivo", f"{ev.get('base_due_date', '')} / {ev.get('effective_due_date', '')} ({ev.get('sla_status', '')})"),
                ("Bloqueo Art. 32 LOPDGDD", "Sí" if req.get("lodge_lock_art32_lopdgdd") else "No"),
                ("Resumen (sin PII)", req.get("summary_note", "") or "-"),
            ],
            [52 * mm, 130 * mm],
        ),
        make_section_heading(f"2. Alertas Deterministas ({len(alerts)})"),
    ]
    if not alerts:
        flowables.append(make_paragraph("Sin alertas abiertas."))
    else:
        flowables.append(
            make_data_table(
                ["Regla", "Severidad", "Referencia", "Explicación"],
                [
                    [a.get("rule_triggered", ""), a.get("severity", ""), a.get("legal_ref", ""), a.get("explanation", "")]
                    for a in alerts
                ],
                [22 * mm, 20 * mm, 38 * mm, 102 * mm],
            )
        )
    flowables.append(make_section_heading(f"3. Histórico de Eventos (append-only: {len(events)})"))
    if not events:
        flowables.append(make_paragraph("Sin eventos registrados."))
    else:
        flowables.append(
            make_data_table(
                ["Fecha UTC", "Actor / Acción", "Nota"],
                [
                    [str(e.get("event_at_utc", ""))[:19], f"{e.get('actor', '')} / {e.get('action', '')}", e.get("note", "")]
                    for e in events
                ],
                [32 * mm, 46 * mm, 104 * mm],
            )
        )
    flowables.extend(
        [
            make_section_heading("4. Borrador Determinista de Contestación"),
            make_paragraph(draft_text, style=STYLE_MONO),
        ]
    )

    return build_pdf_document(
        title=f"Expediente DSAR (ARSOPOL): {req.get('request_id', '')}",
        subtitle="Control de plazos Art. 12.3 RGPD, trazabilidad append-only y borrador de respuesta.",
        workspace_name=workspace_name,
        rules_version=rules_version,
        payload_for_hash=evaluated_detail,
        flowables=flowables,
        landscape_mode=False,
    )


def build_executive_analytics_pdf(
    kpis: dict[str, Any],
    workspace_name: str,
    rules_version: str,
) -> bytes:
    flowables: list[Any] = [
        make_section_heading("Pulso Ejecutivo de los 5 Pilares"),
        make_data_table(
            ["Pilar Privacy Ops", "Métrica principal", "Detalle operativo"],
            [
                [
                    "1. RAT Vivo + EIPD + AI Act",
                    f"{kpis.get('rat_validated_pct', 0)}% validados",
                    f"{kpis.get('rat_total_activities', 0)} tratamientos | {kpis.get('rat_critical_findings', 0)} críticas | {kpis.get('rat_dpia_required', 0)} EIPD req. | {kpis.get('rat_dpia_art36_required', 0)} Art. 36 | {kpis.get('rat_lia_missing_or_failed', 0)} LIA pend. | {kpis.get('rat_toms_critical_gaps', 0)} TOMs crít. | {kpis.get('rat_ai_act_high_risk', 0)} IA alto riesgo",
                ],
                [
                    "2. Shadow Data (CSV / Excel)",
                    f"{kpis.get('shadow_pending_dispositions', 0)} pendientes DPO",
                    f"{kpis.get('shadow_total_scans', 0)} escaneos | {kpis.get('shadow_critical_findings', 0)} hallazgos críticos",
                ],
                [
                    "3. SOC ↔ DPO (RGPD + NIS2)",
                    f"{kpis.get('incidents_urgent_clocks', 0)} relojes urgentes",
                    f"{kpis.get('incidents_total_tickets', 0)} tickets | {kpis.get('incidents_high_risk', 0)} riesgo alto/muy alto",
                ],
                [
                    "4. DSAR ARSOPOL (Art. 12.3)",
                    f"{kpis.get('dsar_sla_compliance_pct', 100)}% SLA",
                    f"{kpis.get('dsar_open_requests', 0)} abiertas | {kpis.get('dsar_overdue_count', 0)} vencidas | prórroga {kpis.get('dsar_extension_rate_pct', 0)}%",
                ],
                [
                    "5. Proveedores (Art. 28 RGPD)",
                    f"{kpis.get('vendors_total', 0)} encargados",
                    f"{kpis.get('vendors_dpa_gaps', 0)} DPA ausente/vencido | {kpis.get('vendors_critical_signals', 0)} críticas | {kpis.get('vendors_rat_impacted', 0)} RAT imp. | {kpis.get('vendors_tia_high_risk', 0)} TIA riesgo | {kpis.get('vendors_tia_blocked', 0)} TIA bloq. | {kpis.get('vendors_nis2_security_gaps', 0)} NIS2",
                ],
                [
                    "6. Planes de Acción (CAPA)",
                    f"{kpis.get('capa_open_count', 0)} abiertas",
                    f"{kpis.get('capa_overdue_count', 0)} vencidas | {kpis.get('retention_overdue_count', 0)} retenc. Art. 32 | {kpis.get('training_expired_count', 0)} form. caduc. ({kpis.get('training_avg_completion_pct', 0)}% cob.)",
                ],
            ],
            [52 * mm, 36 * mm, 94 * mm],
        ),
        Spacer(1, 2 * mm),
        make_section_heading("Cuellos de Botella por Departamento (DSAR)"),
    ]
    depts = kpis.get("department_bottlenecks", [])
    if not depts:
        flowables.append(make_paragraph("Sin solicitudes DSAR registradas para calcular cuellos de botella."))
    else:
        flowables.append(
            make_data_table(
                ["Departamento", "Total", "Abiertas", "Vencidas", "Prórrogas", "TM días", "SLA %", "Estado"],
                [
                    [
                        d.get("department", ""),
                        str(d.get("total_requests", 0)),
                        str(d.get("open_requests", 0)),
                        str(d.get("overdue_count", 0)),
                        str(d.get("extended_count", 0)),
                        "-" if d.get("avg_resolution_days") is None else f"{d['avg_resolution_days']:.1f}",
                        f"{d.get('sla_compliance_pct', 100):.1f}%",
                        "Cuello de botella" if d.get("is_bottleneck") else "En rango",
                    ]
                    for d in depts
                ],
                [44 * mm, 16 * mm, 18 * mm, 18 * mm, 20 * mm, 18 * mm, 18 * mm, 30 * mm],
            )
        )

    fw_scores = kpis.get("framework_scores", [])
    if fw_scores:
        flowables.append(make_section_heading("Madurez por Marco Normativo (Crosswalk)"))
        flowables.append(
            make_data_table(
                ["Marco", "Cobertura", "Cubiertos", "Parciales", "Brechas", "Aplicables"],
                [
                    [
                        f.get("label", f.get("framework", "")),
                        f"{f.get('coverage_pct', 0):.1f}%",
                        str(f.get("covered_count", 0)),
                        str(f.get("partial_count", 0)),
                        str(f.get("gap_count", 0)),
                        str(f.get("applicable_total", 0)),
                    ]
                    for f in fw_scores
                ],
                [62 * mm, 24 * mm, 24 * mm, 24 * mm, 24 * mm, 24 * mm],
            )
        )
        flowables.append(Spacer(1, 2 * mm))

    return build_pdf_document(
        title="Informe Ejecutivo Privacy Ops — Dirección",
        subtitle=f"Resumen determinista transversal generado el {kpis.get('generated_on', '')}.",
        workspace_name=workspace_name,
        rules_version=rules_version,
        payload_for_hash=kpis,
        flowables=flowables,
        landscape_mode=False,
    )
