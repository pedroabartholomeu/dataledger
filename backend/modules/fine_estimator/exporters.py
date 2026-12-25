from reportlab.lib.units import mm
from reportlab.platypus import Spacer

from backend.core.pdf_exporter import (
    build_pdf_document,
    make_data_table,
    make_kv_table,
    make_paragraph,
    make_section_heading,
)
from backend.modules.fine_estimator.models import FineEstimationResult


def _fmt_eur(amount: float) -> str:
    return f"{amount:,.2f} EUR".replace(",", " ").replace(".", ",")


def build_fine_estimation_pdf(result: FineEstimationResult, workspace_name: str) -> bytes:
    """Genera informe PDF ejecutivo para Direccion/CFO con los 5 pasos CEPD 04/2022."""
    inp = result.input_snapshot
    content_w = 182 * mm
    flowables = [
        make_section_heading("1. Resumen ejecutivo de exposicion sancionadora"),
        make_kv_table(
            [
                ("ID Estimacion", result.estimation_id or "Simulacion"),
                ("Escenario", inp.scenario_name),
                ("Marco legal", "Art. 83.4 (10 M / 2%)" if inp.infringement_tier == "art_83_4" else "Art. 83.5 (20 M / 4%)"),
                ("Volumen de negocio anual", _fmt_eur(inp.annual_turnover_eur)),
                ("Techo legal maximo", _fmt_eur(result.legal_max_eur)),
                ("Rango estimado (min - max)", f"{_fmt_eur(result.estimated_min_eur)}  a  {_fmt_eur(result.estimated_max_eur)}"),
                ("Valor esperado (punto medio)", f"{_fmt_eur(result.estimated_mid_eur)} ({result.pct_of_legal_cap:.2f}% del techo legal)"),
                ("Multiplicador Art. 83.2", f"{result.adjustment_multiplier:.2f}x"),
                ("Origen vinculado", f"INC: {inp.source_incident_id or '-'} | RAT: {inp.source_activity_id or '-'}"),
            ],
            [56 * mm, content_w - 56 * mm],
        ),
        Spacer(1, 3 * mm),
        make_section_heading("2. Desglose determinista (5 pasos CEPD 04/2022)"),
        make_data_table(
            ["Paso", "Regla", "Concepto y detalle", "Minimo", "Medio", "Maximo"],
            [
                [
                    str(s.step_number),
                    s.rule_id,
                    f"{s.title}: {s.detail}",
                    _fmt_eur(s.min_eur),
                    _fmt_eur(s.mid_eur),
                    _fmt_eur(s.max_eur),
                ]
                for s in result.step_breakdown
            ],
            [11 * mm, 19 * mm, 74 * mm, 26 * mm, 26 * mm, 26 * mm],
        ),
        Spacer(1, 3 * mm),
        make_section_heading("3. Factores agravantes y atenuantes (Art. 83.2)"),
    ]

    if result.applied_factors:
        flowables.append(
            make_data_table(
                ["Tipo", "Factor", "Impacto"],
                [
                    [
                        "Agravante" if f["type"] == "aggravating" else "Atenuante",
                        f["label"],
                        f"{'+' if f['delta_pct'] > 0 else ''}{f['delta_pct']:.1f}%",
                    ]
                    for f in result.applied_factors
                ],
                [26 * mm, 126 * mm, 30 * mm],
            )
        )
    else:
        flowables.append(
            make_paragraph("No se aplicaron factores agravantes ni atenuantes adicionales (multiplicador 1.00x).")
        )

    flowables.extend(
        [
            Spacer(1, 3 * mm),
            make_section_heading("4. Aviso legal"),
            make_paragraph(result.disclaimer),
        ]
    )

    return build_pdf_document(
        title=f"Informe de Exposicion Sancionadora {result.estimation_id or ''}".strip(),
        subtitle=f"Metodologia CEPD 04/2022 | Escenario: {inp.scenario_name}",
        workspace_name=workspace_name,
        rules_version=result.rules_version,
        payload_for_hash=result.model_dump(mode="json"),
        flowables=flowables,
    )
