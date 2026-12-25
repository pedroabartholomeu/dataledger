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


def build_layered_notice_pdf(data: dict[str, Any], workspace_name: str) -> bytes:
    flowables: list[Any] = [
        make_paragraph(data["banner"]),
        Spacer(1, 2 * mm),
        make_section_heading("1.ª Capa — Información básica (Art. 11.2 LOPDGDD)"),
        make_kv_table(
            [(r["field"], r["value"]) for r in data["layer_1"]],
            col_widths=[52 * mm, 130 * mm],
        ),
        Spacer(1, 3 * mm),
        make_section_heading("2.ª Capa — Información detallada (Arts. 13/14 RGPD)"),
    ]
    for sec in data["layer_2"]:
        flowables.append(make_kv_table([(sec["section"], sec["content"])], col_widths=[52 * mm, 130 * mm]))
    return build_pdf_document(
        title=f"Información por Capas (Art. 11 LOPDGDD): {data['activity_id']}",
        subtitle=data["activity_name"],
        workspace_name=workspace_name,
        rules_version=data["rules_version"],
        payload_for_hash=data,
        flowables=flowables,
        landscape_mode=False,
    )


def build_dpa_draft_pdf(data: dict[str, Any], workspace_name: str) -> bytes:
    flowables: list[Any] = [
        make_paragraph(data["banner"]),
        Spacer(1, 2 * mm),
    ]
    for cl in data["clauses"]:
        flowables.append(make_section_heading(f"Cláusula {cl['number']}. {cl['title']}"))
        flowables.append(make_paragraph(cl["body"]))
    flowables.append(Spacer(1, 3 * mm))
    flowables.append(make_section_heading("Anexo I — Subencargados Autorizados"))
    subs = data["annex_i_subprocessors"]
    if not subs:
        flowables.append(make_paragraph("No hay subencargados declarados."))
    else:
        flowables.append(
            make_data_table(
                headers=["Nombre", "País", "Finalidad"],
                rows=[[s["name"], s["country"], s["purpose"]] for s in subs],
                col_widths=[60 * mm, 24 * mm, 98 * mm],
            )
        )
    return build_pdf_document(
        title=f"Borrador DPA (Art. 28 RGPD): {data['vendor_id']}",
        subtitle=data["vendor_name"],
        workspace_name=workspace_name,
        rules_version=data["rules_version"],
        payload_for_hash=data,
        flowables=flowables,
        landscape_mode=False,
    )
