import csv
import hashlib
import io
import re
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

import openpyxl

MAX_FILE_SIZE_BYTES = 5 * 1024 * 1024
MAX_XLSX_UNCOMPRESSED_BYTES = 20 * 1024 * 1024
MAX_ROWS_PER_SHEET = 500
MAX_COLUMNS_PER_SHEET = 150
MAX_SHEETS = 5
ALLOWED_EXTENSIONS = {".csv", ".xlsx"}
XLSX_MAGIC = b"PK\x03\x04"

SAFE_FILENAME_RE = re.compile(r"[^A-Za-z0-9._-]+")


class FileValidationError(ValueError):
    def __init__(self, message: str, status_code: int = 422) -> None:
        super().__init__(message)
        self.status_code = status_code


@dataclass
class ParsedSheet:
    name: str
    headers: list[str]
    rows: list[list[str]]


@dataclass
class ParsedFileSample:
    filename_sanitized: str
    file_format: Literal["csv", "xlsx"]
    file_size_bytes: int
    file_sha256: str
    sheets: list[ParsedSheet]

    @property
    def total_rows_sampled(self) -> int:
        return sum(len(sheet.rows) for sheet in self.sheets)

    @property
    def total_columns_analyzed(self) -> int:
        return sum(len(sheet.headers) for sheet in self.sheets)


def sanitize_filename(raw_name: str) -> str:
    base = Path(raw_name or "archivo.csv").name
    cleaned = SAFE_FILENAME_RE.sub("_", base).strip("._")
    return cleaned or "archivo"


def _parse_csv(content: bytes) -> list[ParsedSheet]:
    if b"\x00" in content:
        raise FileValidationError("El archivo CSV contiene bytes NUL no válidos.", status_code=422)

    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = content.decode("latin-1")

    sample = text[:4096]
    delimiter = ","
    if sample.count(";") > sample.count(","):
        delimiter = ";"

    reader = csv.reader(io.StringIO(text), delimiter=delimiter)
    try:
        raw_headers = next(reader)
    except StopIteration:
        return [ParsedSheet(name="csv", headers=[], rows=[])]

    headers = [str(h).strip() for h in raw_headers[:MAX_COLUMNS_PER_SHEET]]
    col_count = len(headers)
    rows: list[list[str]] = []
    for raw_row in reader:
        if len(rows) >= MAX_ROWS_PER_SHEET:
            break
        normalized = [str(cell).strip() for cell in raw_row[:col_count]]
        if len(normalized) < col_count:
            normalized.extend([""] * (col_count - len(normalized)))
        rows.append(normalized)

    return [ParsedSheet(name="csv", headers=headers, rows=rows)]


def _validate_xlsx_zip_safety(content: bytes) -> None:
    if not content.startswith(XLSX_MAGIC):
        raise FileValidationError(
            "El archivo .xlsx no tiene una cabecera mágica ZIP válida.",
            status_code=422,
        )
    try:
        with zipfile.ZipFile(io.BytesIO(content), mode="r") as archive:
            total_uncompressed = sum(info.file_size for info in archive.infolist())
    except zipfile.BadZipFile as exc:
        raise FileValidationError("El archivo .xlsx está corrupto o no es legible.", status_code=422) from exc

    if total_uncompressed > MAX_XLSX_UNCOMPRESSED_BYTES:
        raise FileValidationError(
            "El contenido descomprimido del .xlsx supera el límite de seguridad de 20 MB.",
            status_code=422,
        )


def _parse_xlsx(content: bytes) -> list[ParsedSheet]:
    _validate_xlsx_zip_safety(content)
    wb = None
    sheets: list[ParsedSheet] = []
    try:
        wb = openpyxl.load_workbook(io.BytesIO(content), read_only=True, data_only=True)
        for sheet_name in wb.sheetnames[:MAX_SHEETS]:
            ws = wb[sheet_name]
            row_iter = ws.iter_rows(values_only=True)
            try:
                raw_headers = next(row_iter)
            except StopIteration:
                sheets.append(ParsedSheet(name=sheet_name, headers=[], rows=[]))
                continue

            headers = [
                "" if cell is None else str(cell).strip()
                for cell in raw_headers[:MAX_COLUMNS_PER_SHEET]
            ]
            col_count = len(headers)
            rows: list[list[str]] = []
            for raw_row in row_iter:
                if len(rows) >= MAX_ROWS_PER_SHEET:
                    break
                normalized = [
                    "" if cell is None else str(cell).strip()
                    for cell in raw_row[:col_count]
                ]
                if len(normalized) < col_count:
                    normalized.extend([""] * (col_count - len(normalized)))
                rows.append(normalized)

            sheets.append(ParsedSheet(name=sheet_name, headers=headers, rows=rows))
    except FileValidationError:
        raise
    except Exception as exc:
        raise FileValidationError("No se pudo leer la estructura del archivo .xlsx.", status_code=422) from exc
    finally:
        if wb is not None:
            wb.close()

    return sheets


def parse_uploaded_file(filename: str, content: bytes) -> ParsedFileSample:
    ext = Path(filename or "").suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise FileValidationError(
            f"Formato no admitido ({ext or 'sin extensión'}). Solo se permiten .csv y .xlsx.",
            status_code=415,
        )

    if not content:
        raise FileValidationError("El archivo está vacío.", status_code=422)

    if len(content) > MAX_FILE_SIZE_BYTES:
        raise FileValidationError("El archivo supera el tamaño máximo permitido de 5 MB.", status_code=422)

    file_format: Literal["csv", "xlsx"] = "csv" if ext == ".csv" else "xlsx"
    sheets = _parse_csv(content) if file_format == "csv" else _parse_xlsx(content)

    return ParsedFileSample(
        filename_sanitized=sanitize_filename(filename),
        file_format=file_format,
        file_size_bytes=len(content),
        file_sha256=hashlib.sha256(content).hexdigest(),
        sheets=sheets,
    )
