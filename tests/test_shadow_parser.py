import io
import zipfile

import openpyxl
import pytest

from backend.modules.shadow_data.parser import (
    MAX_COLUMNS_PER_SHEET,
    MAX_FILE_SIZE_BYTES,
    MAX_ROWS_PER_SHEET,
    MAX_SHEETS,
    FileValidationError,
    parse_uploaded_file,
    sanitize_filename,
)


def _make_xlsx_bytes(sheet_count: int = 1, rows_per_sheet: int = 3) -> bytes:
    wb = openpyxl.Workbook()
    for idx in range(sheet_count):
        ws = wb.active if idx == 0 else wb.create_sheet(title=f"Hoja{idx + 1}")
        ws.title = f"Hoja{idx + 1}"
        ws.append(["id", "email", "nota"])
        for r in range(rows_per_sheet):
            ws.append([r + 1, f"user{r}@demo.invalid", f"fila_{r}"])
    buf = io.BytesIO()
    wb.save(buf)
    wb.close()
    return buf.getvalue()


def _make_zip_bomb_xlsx_bytes(uncompressed_mb: int = 21) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, mode="w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("xl/worksheets/sheet1.xml", b"0" * (uncompressed_mb * 1024 * 1024))
    return buf.getvalue()


def test_rejects_unsupported_extension_xlsm_and_pdf():
    for filename in ("macro.xlsm", "informe.pdf", "legacy.xls"):
        with pytest.raises(FileValidationError) as exc:
            parse_uploaded_file(filename, b"dummy")
        assert exc.value.status_code == 415


def test_rejects_file_larger_than_5mb():
    oversized = b"a,b\n1,2\n" + (b"x" * (MAX_FILE_SIZE_BYTES + 1))
    with pytest.raises(FileValidationError) as exc:
        parse_uploaded_file("grande.csv", oversized)
    assert exc.value.status_code == 422


def test_rejects_csv_with_nul_bytes():
    with pytest.raises(FileValidationError) as exc:
        parse_uploaded_file("corrupto.csv", b"col1,col2\nval\x00,ok\n")
    assert exc.value.status_code == 422


def test_rejects_xlsx_with_invalid_magic_header():
    with pytest.raises(FileValidationError) as exc:
        parse_uploaded_file("falso.xlsx", b"NOT_A_ZIP_HEADER")
    assert exc.value.status_code == 422


def test_rejects_xlsx_zip_bomb_over_20mb_uncompressed():
    bomb = _make_zip_bomb_xlsx_bytes(uncompressed_mb=21)
    assert len(bomb) < MAX_FILE_SIZE_BYTES
    with pytest.raises(FileValidationError) as exc:
        parse_uploaded_file("bomb.xlsx", bomb)
    assert exc.value.status_code == 422


def test_csv_enforces_max_500_rows_and_150_columns():
    headers = [f"col_{i}" for i in range(170)]
    lines = [",".join(headers)]
    for r in range(520):
        lines.append(",".join([f"v{r}_{i}" for i in range(170)]))
    payload = "\n".join(lines).encode("utf-8")

    parsed = parse_uploaded_file("ancho.csv", payload)
    assert parsed.file_format == "csv"
    assert len(parsed.sheets) == 1
    assert parsed.total_columns_analyzed == MAX_COLUMNS_PER_SHEET
    assert parsed.total_rows_sampled == MAX_ROWS_PER_SHEET


def test_xlsx_enforces_max_5_sheets_and_reads_values_cleanly():
    raw = _make_xlsx_bytes(sheet_count=6, rows_per_sheet=4)
    parsed = parse_uploaded_file("../../secret;test.xlsx", raw)
    assert parsed.file_format == "xlsx"
    assert len(parsed.sheets) == MAX_SHEETS
    assert len(parsed.file_sha256) == 64
    assert sanitize_filename("../../secret;test.xlsx") == "secret_test.xlsx"
    assert parsed.filename_sanitized == "secret_test.xlsx"
    assert parsed.total_rows_sampled == MAX_SHEETS * 4
