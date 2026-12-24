import csv
import io
from typing import Any

from backend.core.exporters import _escape_md_cell, sanitize_csv_cell

VENDOR_CSV_HEADERS = [
    "id",
    "name",
    "service_category",
    "country",
    "dpa_status",
    "criticality",
    "international_transfer",
    "transfer_safeguard",
    "breach_notification_hours",
    "subprocessors_count",
    "linked_rat_ids",
    "last_assessed_at",
    "signals_count",
]


def export_vendors_to_csv(evaluated_items: list[dict[str, Any]]) -> str:
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=VENDOR_CSV_HEADERS, lineterminator="\n")
    writer.writeheader()
    for item in evaluated_items:
        vendor = item.get("vendor", {})
        signals = item.get("signals", [])
        checklist = vendor.get("art28_clauses_checklist", {})
        row = {
            "id": vendor.get("id", ""),
            "name": vendor.get("name", ""),
            "service_category": vendor.get("service_category", ""),
            "country": vendor.get("country", ""),
            "dpa_status": vendor.get("dpa_status", ""),
            "criticality": vendor.get("criticality", ""),
            "international_transfer": vendor.get("international_transfer", False),
            "transfer_safeguard": vendor.get("transfer_safeguard") or "",
            "breach_notification_hours": (
                "" if checklist.get("breach_notification_hours") is None else checklist["breach_notification_hours"]
            ),
            "subprocessors_count": len(vendor.get("subprocessors", [])),
            "linked_rat_ids": ", ".join(vendor.get("linked_rat_ids", [])),
            "last_assessed_at": vendor.get("last_assessed_at", ""),
            "signals_count": len(signals),
        }
        writer.writerow({k: sanitize_csv_cell(v) for k, v in row.items()})
    return "\ufeff" + buffer.getvalue()


def export_vendors_to_markdown(evaluated_items: list[dict[str, Any]]) -> str:
    lines = [
        "# Registro de Encargados del Tratamiento (Art. 28 RGPD)",
        "",
        f"- **Total de encargados:** `{len(evaluated_items)}`",
        "",
    ]
    if not evaluated_items:
        lines.append("_Sin encargados registrados._")
        lines.append("")
        return "\n".join(lines)

    lines.extend(
        [
            "| ID | Proveedor | País | DPA | Criticidad | RAT vinculados | Señales |",
            "| :--- | :--- | :--- | :--- | :--- | :--- | ---: |",
        ]
    )
    for item in evaluated_items:
        vendor = item.get("vendor", {})
        signals = item.get("signals", [])
        lines.append(
            "| "
            + " | ".join(
                [
                    _escape_md_cell(vendor.get("id", "")),
                    _escape_md_cell(vendor.get("name", "")),
                    _escape_md_cell(vendor.get("country", "")),
                    _escape_md_cell(vendor.get("dpa_status", "")),
                    _escape_md_cell(vendor.get("criticality", "")),
                    _escape_md_cell(", ".join(vendor.get("linked_rat_ids", [])) or "—"),
                    str(len(signals)),
                ]
            )
            + " |"
        )
    lines.append("")
    return "\n".join(lines)
