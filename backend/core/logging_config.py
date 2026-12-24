import logging
import re

# Defensa en profundidad: patrones básicos de PII española/UE.
# NOTA: El filtrado regex NO garantiza "cero PII" universal; la política principal
# es loguear únicamente IDs técnicos, códigos de regla y conteos (allowlist).
PII_PATTERNS = [
    (re.compile(r"\b[0-9]{8}[A-Za-z]\b"), "[REDACTED_DNI]"),
    (re.compile(r"\b[XYZxyz][0-9]{7}[A-Za-z]\b"), "[REDACTED_NIE]"),
    (re.compile(r"\bES\d{2}[\s-]?\d{4}[\s-]?\d{4}[\s-]?\d{2}[\s-]?\d{10}\b", re.IGNORECASE), "[REDACTED_IBAN]"),
    (re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"), "[REDACTED_EMAIL]"),
    (re.compile(r"(?:\+34[\s-]?)?\b[6789]\d{2}[\s-]?\d{3}[\s-]?\d{3}\b"), "[REDACTED_PHONE]"),
]


def sanitize_log_text(message: str) -> str:
    sanitized = str(message)
    for pattern, replacement in PII_PATTERNS:
        sanitized = pattern.sub(replacement, sanitized)
    return sanitized


class SanitizingFormatter(logging.Formatter):
    """Formatea y sanitiza el mensaje final sin mutar el LogRecord compartido."""

    def format(self, record: logging.LogRecord) -> str:
        rendered = super().format(record)
        return sanitize_log_text(rendered)


def get_logger(name: str) -> logging.Logger:
    logger = logging.getLogger(name)
    if not logger.handlers:
        handler = logging.StreamHandler()
        formatter = SanitizingFormatter("%(asctime)s | %(levelname)s | %(name)s | %(message)s")
        handler.setFormatter(formatter)
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
        logger.propagate = False
    return logger
