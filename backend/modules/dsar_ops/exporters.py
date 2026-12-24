import csv
import io
from typing import Any

from backend.core.exporters import _escape_md_cell, sanitize_csv_cell

DSAR_CSV_HEADERS = [
    "request_id",
    "requester_ref",
    "right_type",
    "department_assigned",
    "channel",
    "received_at",
    "status",
    "identity_status",
    "extended",
    "base_due_date",
    "effective_due_date",
    "days_remaining",
    "sla_status",
    "lodge_lock_art32_lopdgdd",
    "alerts_count",
]


def export_dsar_request_to_csv(evaluated: dict[str, Any]) -> str:
    req = evaluated.get("request", {})
    ev = evaluated.get("evaluation", {})
    alerts = evaluated.get("alerts", [])
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=DSAR_CSV_HEADERS, lineterminator="\n")
    writer.writeheader()
    row = {
        "request_id": req.get("request_id", ""),
        "requester_ref": req.get("requester_ref", ""),
        "right_type": req.get("right_type", ""),
        "department_assigned": req.get("department_assigned", ""),
        "channel": req.get("channel", ""),
        "received_at": req.get("received_at", ""),
        "status": req.get("status", ""),
        "identity_status": req.get("identity_status", ""),
        "extended": req.get("extended", False),
        "base_due_date": ev.get("base_due_date", ""),
        "effective_due_date": ev.get("effective_due_date", ""),
        "days_remaining": "" if ev.get("days_remaining") is None else ev.get("days_remaining"),
        "sla_status": ev.get("sla_status", ""),
        "lodge_lock_art32_lopdgdd": req.get("lodge_lock_art32_lopdgdd", False),
        "alerts_count": len(alerts),
    }
    writer.writerow({k: sanitize_csv_cell(v) for k, v in row.items()})
    return "\ufeff" + buffer.getvalue()


def export_dsar_request_to_markdown(evaluated: dict[str, Any]) -> str:
    req = evaluated.get("request", {})
    ev = evaluated.get("evaluation", {})
    alerts = evaluated.get("alerts", [])
    events = evaluated.get("events", [])
    lines = [
        f"# Expediente DSAR (ARSOPOL) — `{req.get('request_id', '')}`",
        "",
        f"- **Referencia seudonimizada:** `{req.get('requester_ref', '')}`",
        f"- **Derecho / Departamento:** `{req.get('right_type', '')}` / `{req.get('department_assigned', '')}`",
        f"- **Recibida / Estado:** `{req.get('received_at', '')}` / `{req.get('status', '')}`",
        f"- **Plazo base / efectivo:** `{ev.get('base_due_date', '')}` / `{ev.get('effective_due_date', '')}` (`{ev.get('sla_status', '')}`)",
        f"- **Bloqueo Art. 32 LOPDGDD:** `{req.get('lodge_lock_art32_lopdgdd', False)}`",
        "",
        "## Alertas Deterministas",
        "",
    ]
    if not alerts:
        lines.append("_Sin alertas abiertas._")
    else:
        for alert in alerts:
            lines.append(
                f"- **`{alert.get('rule_triggered', '')}` ({alert.get('severity', '')})** — "
                f"{alert.get('explanation', '')} (`{alert.get('legal_ref', '')}`)"
            )
    lines.extend(["", "## Histórico de Eventos (append-only)", ""])
    if not events:
        lines.append("_Sin eventos registrados._")
    else:
        for ev_item in events:
            lines.append(
                f"- `{ev_item.get('event_at_utc', '')}` · **{ev_item.get('actor', '')}** "
                f"(`{ev_item.get('action', '')}`) — {ev_item.get('note', '')}"
            )
    lines.append("")
    return "\n".join(lines)


ANALYTICS_CSV_HEADERS = [
    "department",
    "total_requests",
    "open_requests",
    "overdue_count",
    "extended_count",
    "avg_resolution_days",
    "sla_compliance_pct",
    "is_bottleneck",
]


def export_analytics_to_csv(kpis: dict[str, Any]) -> str:
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=ANALYTICS_CSV_HEADERS, lineterminator="\n")
    writer.writeheader()
    for dept in kpis.get("department_bottlenecks", []):
        writer.writerow({k: sanitize_csv_cell(dept.get(k, "")) for k in ANALYTICS_CSV_HEADERS})
    return "\ufeff" + buffer.getvalue()


def export_analytics_to_markdown(kpis: dict[str, Any]) -> str:
    lines = [
        "# Informe Ejecutivo Privacy Ops (Dirección)",
        "",
        f"- **Generado:** `{kpis.get('generated_on', '')}`",
        "",
        "## Pulso Transversal (5 Pilares)",
        "",
        f"- **RAT Vivo (Fase 1):** `{kpis.get('rat_total_activities', 0)}` tratamientos · `{kpis.get('rat_critical_findings', 0)}` críticas · `{kpis.get('rat_validated_pct', 0)}%` validados DPO · `{kpis.get('rat_dpia_required', 0)}` EIPD req. (`{kpis.get('rat_dpia_pending_decisions', 0)}` pend.).",
        f"- **Shadow Data (Fase 2):** `{kpis.get('shadow_total_scans', 0)}` escaneos · `{kpis.get('shadow_critical_findings', 0)}` críticas · `{kpis.get('shadow_pending_dispositions', 0)}` pendientes DPO.",
        f"- **SOC ↔ DPO (Fase 3):** `{kpis.get('incidents_total_tickets', 0)}` tickets · `{kpis.get('incidents_urgent_clocks', 0)}` relojes urgentes/vencidos · `{kpis.get('incidents_high_risk', 0)}` riesgo alto/muy alto.",
        f"- **DSAR ARSOPOL (Fase 4):** `{kpis.get('dsar_total_requests', 0)}` solicitudes · `{kpis.get('dsar_open_requests', 0)}` abiertas · `{kpis.get('dsar_overdue_count', 0)}` vencidas · SLA `{kpis.get('dsar_sla_compliance_pct', 100)}%` · prórroga `{kpis.get('dsar_extension_rate_pct', 0)}%`.",
        f"- **Proveedores Art. 28 (Fase 5):** `{kpis.get('vendors_total', 0)}` encargados · `{kpis.get('vendors_dpa_gaps', 0)}` DPA pendientes/vencidos · `{kpis.get('vendors_critical_signals', 0)}` señales críticas · `{kpis.get('vendors_rat_impacted', 0)}` RAT impactados.",
        "",
        "## Cuellos de Botella por Departamento",
        "",
    ]
    depts = kpis.get("department_bottlenecks", [])
    if not depts:
        lines.append("_Sin solicitudes DSAR registradas._")
    else:
        lines.extend(
            [
                "| Departamento | Total | Abiertas | Vencidas | Prórrogas | Días med. | SLA % | Cuello botella |",
                "| :--- | ---: | ---: | ---: | ---: | ---: | ---: | :--- |",
            ]
        )
        for d in depts:
            avg = "—" if d.get("avg_resolution_days") is None else f"{d['avg_resolution_days']:.1f}"
            lines.append(
                "| "
                + " | ".join(
                    [
                        _escape_md_cell(d.get("department", "")),
                        str(d.get("total_requests", 0)),
                        str(d.get("open_requests", 0)),
                        str(d.get("overdue_count", 0)),
                        str(d.get("extended_count", 0)),
                        avg,
                        f"{d.get('sla_compliance_pct', 100):.1f}%",
                        "Sí" if d.get("is_bottleneck") else "No",
                    ]
                )
                + " |"
            )
    lines.append("")
    return "\n".join(lines)
