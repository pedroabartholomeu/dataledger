import hashlib
import io
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

# Paleta alineada estrictamente con frontend/design_tokens.json
COLOR_INK = colors.HexColor("#121316")
COLOR_TEXT = colors.HexColor("#141517")
COLOR_MUTED = colors.HexColor("#5C6066")
COLOR_BORDER = colors.HexColor("#E5E3DC")
COLOR_SURFACE = colors.HexColor("#F7F6F2")
COLOR_WHITE = colors.white
COLOR_OK = colors.HexColor("#16A34A")
COLOR_WARN = colors.HexColor("#D97706")
COLOR_CRIT = colors.HexColor("#DC2626")

_REPO_ROOT = Path(__file__).resolve().parent.parent.parent
_PDF_BRAND_ICON_CANDIDATES = (
    _REPO_ROOT / "frontend" / "public" / "dataledger-icon-light.png",
    _REPO_ROOT / "assets" / "dataledger-icon-light.png",
)


def _resolve_pdf_brand_icon() -> Path | None:
    for candidate in _PDF_BRAND_ICON_CANDIDATES:
        if candidate.is_file():
            return candidate
    return None

_NON_WINANSI_MAP = {
    "↔": "<->",
    "—": "-",
    "–": "-",
    "•": "*",
    "“": '"',
    "”": '"',
    "‘": "'",
    "’": "'",
    "…": "...",
    "\u00a0": " ",
}

STYLE_TITLE = ParagraphStyle(
    "DpoTitle",
    fontName="Helvetica-Bold",
    fontSize=15,
    leading=19,
    textColor=COLOR_INK,
    spaceAfter=2 * mm,
)
STYLE_SUBTITLE = ParagraphStyle(
    "DpoSubtitle",
    fontName="Helvetica",
    fontSize=8.5,
    leading=11.5,
    textColor=COLOR_MUTED,
    spaceAfter=5 * mm,
)
STYLE_SECTION = ParagraphStyle(
    "DpoSection",
    fontName="Helvetica-Bold",
    fontSize=10,
    leading=13,
    textColor=COLOR_INK,
    spaceBefore=4 * mm,
    spaceAfter=2 * mm,
)
STYLE_BODY = ParagraphStyle(
    "DpoBody",
    fontName="Helvetica",
    fontSize=8,
    leading=11,
    textColor=COLOR_TEXT,
)
STYLE_CELL = ParagraphStyle(
    "DpoCell",
    fontName="Helvetica",
    fontSize=7.2,
    leading=9.4,
    textColor=COLOR_TEXT,
)
STYLE_CELL_BOLD = ParagraphStyle(
    "DpoCellBold",
    fontName="Helvetica-Bold",
    fontSize=7.2,
    leading=9.4,
    textColor=COLOR_INK,
)
STYLE_HEADER_CELL = ParagraphStyle(
    "DpoHeaderCell",
    fontName="Helvetica-Bold",
    fontSize=7.2,
    leading=9.4,
    textColor=COLOR_WHITE,
)
STYLE_MONO = ParagraphStyle(
    "DpoMono",
    fontName="Courier",
    fontSize=6.8,
    leading=9.2,
    textColor=COLOR_TEXT,
)


def safe_pdf_text(value: Any) -> str:
    """Normaliza símbolos no WinAnsi y escapa XML para ReportLab Paragraph."""
    if value is None:
        return "-"
    text = str(value)
    for src, dst in _NON_WINANSI_MAP.items():
        text = text.replace(src, dst)
    # Conserva Latin-1/tildes/ñ/ü/¿/¡; sustituye otros glifos exóticos
    text = text.encode("cp1252", errors="replace").decode("cp1252")
    return escape(text).replace("\n", "<br/>")


def compute_payload_sha256(payload: Any) -> str:
    canonical = json.dumps(payload, sort_keys=True, ensure_ascii=False, default=str)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _make_numbered_canvas_class(
    workspace_name: str,
    rules_version: str,
    generated_at: str,
    digest: str,
):
    class NumberedCanvas(canvas.Canvas):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            self._saved_page_states: list[dict[str, Any]] = []

        def showPage(self):
            self._saved_page_states.append(dict(self.__dict__))
            self._startPage()

        def save(self):
            total_pages = len(self._saved_page_states)
            for state in self._saved_page_states:
                self.__dict__.update(state)
                self._draw_chrome(total_pages)
                super().showPage()
            super().save()

        def _draw_chrome(self, total_pages: int) -> None:
            width, height = self._pagesize
            margin_x = 14 * mm

            # Cabecera corporativa minimalista con logotipo DataLedger
            self.saveState()
            icon_path = _resolve_pdf_brand_icon()
            text_x = margin_x
            if icon_path is not None:
                icon_size = 5 * mm
                self.drawImage(
                    str(icon_path),
                    margin_x,
                    height - 11.4 * mm,
                    width=icon_size,
                    height=icon_size,
                    preserveAspectRatio=True,
                    mask="auto",
                )
                text_x = margin_x + 6.5 * mm
            self.setFont("Helvetica-Bold", 7.5)
            self.setFillColor(COLOR_INK)
            self.drawString(text_x, height - 10 * mm, f"DataLedger  |  Workspace: {workspace_name}")

            self.setFont("Helvetica", 7)
            self.setFillColor(COLOR_MUTED)
            self.drawRightString(
                width - margin_x,
                height - 10 * mm,
                f"Reglas v{rules_version}  |  {generated_at}",
            )
            self.setStrokeColor(COLOR_BORDER)
            self.setLineWidth(0.6)
            self.line(margin_x, height - 12.2 * mm, width - margin_x, height - 12.2 * mm)

            # Pie de página con aviso Human-in-the-loop, hash SHA-256 y numeración
            self.line(margin_x, 12.5 * mm, width - margin_x, 12.5 * mm)
            self.setFont("Helvetica", 6.5)
            self.setFillColor(COLOR_MUTED)
            self.drawString(
                margin_x,
                9 * mm,
                f"Requiere validacion humana (DPO/CISO)  |  SHA-256: {digest[:16]}...",
            )
            self.drawRightString(
                width - margin_x,
                9 * mm,
                f"Pagina {self._pageNumber} de {total_pages}",
            )
            self.restoreState()

    return NumberedCanvas


def make_section_heading(title: str) -> Paragraph:
    return Paragraph(safe_pdf_text(title), STYLE_SECTION)


def make_paragraph(text: Any, style: ParagraphStyle = STYLE_BODY) -> Paragraph:
    return Paragraph(safe_pdf_text(text), style)


def make_kv_table(rows: list[tuple[str, Any]], col_widths: list[float]) -> Table:
    data = [
        [Paragraph(safe_pdf_text(k), STYLE_CELL_BOLD), Paragraph(safe_pdf_text(v), STYLE_CELL)]
        for k, v in rows
    ]
    tbl = Table(data, colWidths=col_widths, hAlign="LEFT")
    tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, -1), COLOR_SURFACE),
                ("GRID", (0, 0), (-1, -1), 0.4, COLOR_BORDER),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 5),
                ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                ("TOPPADDING", (0, 0), (-1, -1), 3.5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5),
            ]
        )
    )
    return tbl


def make_data_table(
    headers: list[str],
    rows: list[list[Any]],
    col_widths: list[float],
) -> Table:
    table_data = [[Paragraph(safe_pdf_text(h), STYLE_HEADER_CELL) for h in headers]]
    for row in rows:
        table_data.append([Paragraph(safe_pdf_text(cell), STYLE_CELL) for cell in row])
    tbl = Table(table_data, colWidths=col_widths, repeatRows=1, hAlign="LEFT")
    style_cmds: list[tuple[Any, ...]] = [
        ("BACKGROUND", (0, 0), (-1, 0), COLOR_INK),
        ("GRID", (0, 0), (-1, -1), 0.4, COLOR_BORDER),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 3.5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5),
    ]
    for idx in range(1, len(table_data)):
        if idx % 2 == 0:
            style_cmds.append(("BACKGROUND", (0, idx), (-1, idx), COLOR_SURFACE))
    tbl.setStyle(TableStyle(style_cmds))
    return tbl


def build_pdf_document(
    *,
    title: str,
    subtitle: str,
    workspace_name: str,
    rules_version: str,
    payload_for_hash: Any,
    flowables: list[Any],
    landscape_mode: bool = False,
) -> bytes:
    """Renderiza un documento PDF A4 en memoria con cabecera, pie, SHA-256 y Página X de Y."""
    buffer = io.BytesIO()
    pagesize = landscape(A4) if landscape_mode else A4
    doc = SimpleDocTemplate(
        buffer,
        pagesize=pagesize,
        leftMargin=14 * mm,
        rightMargin=14 * mm,
        topMargin=17 * mm,
        bottomMargin=17 * mm,
        title=title,
        author="DataLedger",
    )
    generated_at = datetime.now(UTC).strftime("%Y-%m-%d %H:%M UTC")
    digest = compute_payload_sha256(payload_for_hash)
    story: list[Any] = [
        Paragraph(safe_pdf_text(title), STYLE_TITLE),
        Paragraph(safe_pdf_text(subtitle), STYLE_SUBTITLE),
        *flowables,
        Spacer(1, 3 * mm),
    ]
    canvas_cls = _make_numbered_canvas_class(workspace_name, rules_version, generated_at, digest)
    doc.build(story, canvasmaker=canvas_cls)
    return buffer.getvalue()
