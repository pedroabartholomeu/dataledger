from typing import Any

from reportlab.lib.units import mm
from reportlab.platypus import Spacer

from backend.core.pdf_exporter import (
    build_pdf_document,
    make_data_table,
    make_kv_table,
    make_paragraph,
    make_section_heading,
)


def build_ledger_pdf(
    events: list[dict[str, Any]],
    verification: dict[str, Any],
    workspace_name: str,
    rules_version: str,
) -> bytes:
    """Genera el extracto auditable en PDF del Libro Mayor Inmutable SHA-256."""
    status_label = {
        "valid": "Cadena integra",
        "tampered": "Manipulacion detectada",
        "empty": "Sin eventos",
    }.get(str(verification.get("status")), str(verification.get("status")))

    flowables: list[Any] = [
        make_section_heading("Estado criptografico de la cadena (Art. 5.2 RGPD)"),
        make_kv_table(
            [
                ("Estado de integridad", status_label),
                ("Total de eventos", verification.get("total_events", 0)),
                ("Hash cabeza (head_hash)", verification.get("head_hash", "GENESIS")),
                (
                    "Primer seq_id comprometido",
                    verification.get("first_broken_seq_id") or "Ninguno",
                ),
                ("Verificado en UTC", verification.get("verified_at_utc", "-")),
            ],
            col_widths=[62 * mm, 207 * mm],
        ),
        Spacer(1, 3 * mm),
        make_section_heading("Registro secuencial encadenado"),
    ]

    if not events:
        flowables.append(make_paragraph("No hay eventos registrados en este workspace."))
    else:
        rows = [
            [
                ev.get("seq_id"),
                str(ev.get("occurred_at_utc", ""))[:19].replace("T", " "),
                ev.get("module"),
                ev.get("action"),
                ev.get("entity_id"),
                ev.get("actor"),
                f"{str(ev.get('prev_hash', ''))[:10]} -> {str(ev.get('event_hash', ''))[:10]}",
            ]
            for ev in events
        ]
        flowables.append(
            make_data_table(
                headers=[
                    "Seq",
                    "Fecha UTC",
                    "Modulo",
                    "Accion",
                    "Entidad",
                    "Actor",
                    "Cadena SHA-256",
                ],
                rows=rows,
                col_widths=[14 * mm, 33 * mm, 22 * mm, 48 * mm, 34 * mm, 24 * mm, 94 * mm],
            )
        )

    return build_pdf_document(
        title="Libro Mayor Inmutable de Evidencias (SHA-256)",
        subtitle="Extracto auditable append-only del principio de responsabilidad proactiva.",
        workspace_name=workspace_name,
        rules_version=rules_version,
        payload_for_hash={"verification": verification, "events": events},
        flowables=flowables,
        landscape_mode=True,
    )


def build_capa_pdf(
    actions: list[dict[str, Any]],
    workspace_name: str,
    rules_version: str,
) -> bytes:
    """Genera el informe PDF de Planes de Accion y Remediacion (CAPA)."""
    open_count = sum(1 for a in actions if a.get("status") == "open")
    in_progress = sum(1 for a in actions if a.get("status") == "in_progress")
    closed = sum(1 for a in actions if a.get("status") == "verified_closed")

    flowables: list[Any] = [
        make_section_heading("Resumen de remediacion"),
        make_kv_table(
            [
                ("Total de acciones CAPA", len(actions)),
                ("Abiertas", open_count),
                ("En curso", in_progress),
                ("Verificadas y cerradas", closed),
            ],
            col_widths=[62 * mm, 207 * mm],
        ),
        Spacer(1, 3 * mm),
        make_section_heading("Detalle de planes de accion"),
    ]

    if not actions:
        flowables.append(make_paragraph("No hay acciones CAPA registradas en este workspace."))
    else:
        rows = [
            [
                a.get("capa_id"),
                a.get("title"),
                f"{a.get('source_module')} / {a.get('source_entity_id')}",
                a.get("severity"),
                a.get("status"),
                a.get("owner_role"),
                str(a.get("due_date_utc") or "-")[:10],
            ]
            for a in actions
        ]
        flowables.append(
            make_data_table(
                headers=[
                    "ID",
                    "Titulo",
                    "Origen",
                    "Severidad",
                    "Estado",
                    "Rol responsable",
                    "Vencimiento",
                ],
                rows=rows,
                col_widths=[24 * mm, 82 * mm, 44 * mm, 24 * mm, 32 * mm, 35 * mm, 28 * mm],
            )
        )

    return build_pdf_document(
        title="Planes de Accion y Remediacion (CAPA)",
        subtitle="Seguimiento de acciones correctivas y preventivas derivadas del cumplimiento.",
        workspace_name=workspace_name,
        rules_version=rules_version,
        payload_for_hash={"actions": actions},
        flowables=flowables,
        landscape_mode=True,
    )
