import re
import unicodedata
from typing import Literal

from backend.modules.shadow_data.models import ColumnFinding, PIIType
from backend.modules.shadow_data.parser import ParsedFileSample

VALUE_PATTERNS: list[tuple[PIIType, re.Pattern[str]]] = [
    (PIIType.DNI, re.compile(r"^\d{8}[A-Za-z]$")),
    (PIIType.NIE, re.compile(r"^[XYZxyz]\d{7}[A-Za-z]$")),
    (PIIType.IBAN, re.compile(r"^ES\d{2}[\s-]?\d{4}[\s-]?\d{4}[\s-]?\d{2}[\s-]?\d{10}$", re.IGNORECASE)),
    (PIIType.EMAIL, re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")),
    (PIIType.PHONE_ES, re.compile(r"^(?:\+34[\s-]?)?[6789]\d{2}[\s-]?\d{3}[\s-]?\d{3}$")),
    (PIIType.IP_ADDRESS, re.compile(r"^(?:\d{1,3}\.){3}\d{1,3}$")),
    (PIIType.BIRTH_DATE, re.compile(r"^(?:\d{4}-\d{2}-\d{2}|\d{2}/\d{2}/\d{4})$")),
]

HEADER_KEYWORDS: list[tuple[PIIType, tuple[str, ...]]] = [
    (PIIType.DNI, ("dni", "nif", "documento")),
    (PIIType.NIE, ("nie",)),
    (PIIType.IBAN, ("iban", "cuenta_bancaria", "ccc", "num_cuenta")),
    (PIIType.FINANCIAL_INDICATOR, ("salario", "nomina", "sueldo", "tarjeta", "facturacion", "importe")),
    (PIIType.EMAIL, ("email", "correo", "mail")),
    (PIIType.PHONE_ES, ("telefono", "movil", "tel_", "phone")),
    (PIIType.FULL_NAME, ("nombre", "apellido", "titular", "paciente", "empleado", "cliente")),
    (PIIType.BIRTH_DATE, ("fecha_nacimiento", "nacimiento", "birth")),
    (PIIType.IP_ADDRESS, ("ip_address", "direccion_ip", "ip")),
    (PIIType.HEALTH_INDICATOR, ("salud", "diagnostico", "cie10", "clinico", "medicacion", "enfermedad", "alergia", "patologia")),
    (PIIType.MINOR_INDICATOR, ("menor", "tutor", "colegio", "escolar", "edad")),
    (PIIType.CREDENTIALS, ("password", "contrasena", "clave", "token", "secret", "api_key", "hash")),
    (PIIType.QUASI_IDENTIFIER, ("codigo_postal", "cp", "fecha_nacimiento", "sexo", "genero", "cargo", "municipio", "provincia", "ciudad")),
]

CATEGORY_PRIORITY: list[tuple[PIIType, str]] = [
    (PIIType.HEALTH_INDICATOR, "Salud"),
    (PIIType.CREDENTIALS, "Credenciales"),
    (PIIType.MINOR_INDICATOR, "Menores"),
    (PIIType.IBAN, "Financieros"),
    (PIIType.FINANCIAL_INDICATOR, "Financieros"),
    (PIIType.EMAIL, "Contacto"),
    (PIIType.PHONE_ES, "Contacto"),
    (PIIType.DNI, "Identificativos"),
    (PIIType.NIE, "Identificativos"),
    (PIIType.FULL_NAME, "Identificativos"),
    (PIIType.BIRTH_DATE, "Identificativos"),
    (PIIType.IP_ADDRESS, "Identificativos"),
    (PIIType.QUASI_IDENTIFIER, "Identificativos"),
]


def _normalize(text: str) -> str:
    decomposed = unicodedata.normalize("NFKD", text.lower())
    without_accents = "".join(ch for ch in decomposed if not unicodedata.combining(ch))
    return re.sub(r"[^a-z0-9]+", "_", without_accents).strip("_")


def _header_matches(header_norm: str) -> set[PIIType]:
    matched: set[PIIType] = set()
    tokens = set(header_norm.split("_"))
    for pii_type, keywords in HEADER_KEYWORDS:
        for kw in keywords:
            if kw in tokens or (len(kw) >= 4 and kw in header_norm):
                matched.add(pii_type)
                break
    return matched


def _infer_category(pii_types: set[PIIType]) -> str:
    for pii_type, category in CATEGORY_PRIORITY:
        if pii_type in pii_types:
            return category
    return "Identificativos"


def detect_column_findings(parsed: ParsedFileSample) -> list[ColumnFinding]:
    """Analiza cabeceras y muestras en memoria devolviendo solo métricas agregadas (cero PII)."""
    findings: list[ColumnFinding] = []

    for sheet in parsed.sheets:
        for col_idx, raw_header in enumerate(sheet.headers):
            header_name = raw_header or f"col_{col_idx}"
            header_norm = _normalize(header_name)
            header_types = _header_matches(header_norm)

            non_empty_values = [
                row[col_idx] for row in sheet.rows if col_idx < len(row) and row[col_idx] != ""
            ]
            value_types: set[PIIType] = set()
            matched_row_indices: set[int] = set()

            is_age_column = "edad" in header_norm.split("_") or header_norm == "age"

            for row_idx, cell in enumerate(non_empty_values):
                row_matched = False
                for pii_type, pattern in VALUE_PATTERNS:
                    if pattern.match(cell):
                        value_types.add(pii_type)
                        row_matched = True
                if is_age_column and cell.isdigit() and 0 < int(cell) < 18:
                    value_types.add(PIIType.MINOR_INDICATOR)
                    row_matched = True
                if row_matched:
                    matched_row_indices.add(row_idx)

            # Evitar falso positivo de minor_indicator si columna "edad" solo contiene adultos
            if is_age_column and PIIType.MINOR_INDICATOR not in value_types:
                header_types.discard(PIIType.MINOR_INDICATOR)

            combined = header_types | value_types
            if not combined:
                continue

            if header_types and value_types:
                method: Literal["header_keyword", "value_pattern", "both"] = "both"
            elif value_types:
                method = "value_pattern"
            else:
                method = "header_keyword"

            hits = len(matched_row_indices)
            ratio = round(hits / len(non_empty_values), 4) if non_empty_values else 0.0
            confidence: Literal["high", "medium"] = (
                "high" if method == "both" or (method == "value_pattern" and ratio >= 0.3) else "medium"
            )

            findings.append(
                ColumnFinding(
                    column_name=header_name,
                    sheet_name=sheet.name,
                    detected_pii_types=sorted(combined, key=lambda item: item.value),
                    inferred_rat_category=_infer_category(combined),
                    detection_method=method,
                    match_ratio=ratio,
                    sample_hits_count=hits,
                    is_special_category_art9=PIIType.HEALTH_INDICATOR in combined,
                    confidence=confidence,
                )
            )

    return findings
