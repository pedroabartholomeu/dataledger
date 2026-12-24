from backend.modules.shadow_data.detector import detect_column_findings
from backend.modules.shadow_data.models import PIIType
from backend.modules.shadow_data.parser import parse_uploaded_file


def test_detects_spanish_pii_by_value_and_header():
    csv_data = (
        "nombre_completo,dni_titular,correo_contacto,telefono,iban_cuenta\n"
        "Ana Pérez,12345678Z,ana.perez@demo.invalid,612345678,ES9121000418450200051332\n"
        "Luis Gómez,X1234567L,luis.gomez@demo.invalid,+34 699 111 222,ES7620770024003102575766\n"
    ).encode()

    parsed = parse_uploaded_file("clientes.csv", csv_data)
    findings = detect_column_findings(parsed)
    by_col = {f.column_name: f for f in findings}

    assert PIIType.FULL_NAME in by_col["nombre_completo"].detected_pii_types
    assert by_col["dni_titular"].detection_method == "both"
    assert by_col["dni_titular"].confidence == "high"
    assert PIIType.DNI in by_col["dni_titular"].detected_pii_types
    assert PIIType.NIE in by_col["dni_titular"].detected_pii_types
    assert by_col["correo_contacto"].inferred_rat_category == "Contacto"
    assert by_col["telefono"].confidence == "high"
    assert by_col["iban_cuenta"].inferred_rat_category == "Financieros"
    assert PIIType.IBAN in by_col["iban_cuenta"].detected_pii_types


def test_detects_art9_health_credentials_minors_and_quasi_identifiers():
    csv_data = (
        "diagnostico_cie10,password_hash,edad,codigo_postal,fecha_nacimiento,sexo\n"
        "Diabetes Tipo 2,$2b$12$hash1,12,28001,2014-05-10,F\n"
        "Hipertensión,$2b$12$hash2,15,28002,2011-08-22,M\n"
    ).encode()

    parsed = parse_uploaded_file("encuesta.csv", csv_data)
    findings = detect_column_findings(parsed)
    by_col = {f.column_name: f for f in findings}

    assert by_col["diagnostico_cie10"].is_special_category_art9 is True
    assert PIIType.HEALTH_INDICATOR in by_col["diagnostico_cie10"].detected_pii_types
    assert PIIType.CREDENTIALS in by_col["password_hash"].detected_pii_types
    assert PIIType.MINOR_INDICATOR in by_col["edad"].detected_pii_types
    assert PIIType.QUASI_IDENTIFIER in by_col["codigo_postal"].detected_pii_types
    assert PIIType.QUASI_IDENTIFIER in by_col["fecha_nacimiento"].detected_pii_types
    assert PIIType.QUASI_IDENTIFIER in by_col["sexo"].detected_pii_types


def test_column_findings_never_leak_raw_cell_values():
    secret_values = [
        "12345678Z",
        "ES9121000418450200051332",
        "paciente.secreto@demo.invalid",
        "Diabetes Tipo 2",
    ]
    csv_data = (
        b"dni,iban,email,diagnostico\n"
        b"12345678Z,ES9121000418450200051332,paciente.secreto@demo.invalid,Diabetes Tipo 2\n"
    )

    parsed = parse_uploaded_file("sensible.csv", csv_data)
    findings = detect_column_findings(parsed)
    serialized = " ".join(f.model_dump_json() for f in findings)

    for secret in secret_values:
        assert secret not in serialized
