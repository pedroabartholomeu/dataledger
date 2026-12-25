import csv
import io

from backend.core.exporters import sanitize_csv_cell
from backend.modules.capa.models import CAPAAction


def export_capa_to_csv(actions: list[CAPAAction]) -> str:
    """Exporta acciones CAPA a CSV con UTF-8 BOM y proteccion contra formula injection."""
    buf = io.StringIO()
    buf.write("\ufeff")
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow(
        [
            "capa_id",
            "title",
            "source_module",
            "source_entity_id",
            "severity",
            "status",
            "owner_role",
            "due_date_utc",
            "evidence_note",
            "created_at_utc",
            "updated_at_utc",
            "closed_at_utc",
        ]
    )
    for a in actions:
        writer.writerow(
            [
                sanitize_csv_cell(a.capa_id),
                sanitize_csv_cell(a.title),
                sanitize_csv_cell(a.source_module),
                sanitize_csv_cell(a.source_entity_id),
                sanitize_csv_cell(a.severity),
                sanitize_csv_cell(a.status),
                sanitize_csv_cell(a.owner_role),
                sanitize_csv_cell(a.due_date_utc or ""),
                sanitize_csv_cell(a.evidence_note),
                sanitize_csv_cell(a.created_at_utc),
                sanitize_csv_cell(a.updated_at_utc),
                sanitize_csv_cell(a.closed_at_utc or ""),
            ]
        )
    return buf.getvalue()
