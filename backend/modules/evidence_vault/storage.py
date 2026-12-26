import hashlib
import mimetypes
import re
from pathlib import Path

from backend.modules.evidence_vault.models import (
    EvidenceIntegrityResult,
    EvidenceVaultItem,
)

ALLOWED_EVIDENCE_EXTENSIONS = {".pdf", ".png", ".jpg", ".jpeg", ".docx", ".txt", ".json"}
MAX_EVIDENCE_BYTES = 10 * 1024 * 1024  # 10 MB

_SAFE_CHAR_RE = re.compile(r"[^A-Za-z0-9._-]")


class EvidenceValidationError(ValueError):
    def __init__(self, message: str, status_code: int = 422) -> None:
        super().__init__(message)
        self.status_code = status_code


def compute_bytes_sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sanitize_evidence_filename(raw_name: str | None) -> tuple[str, str]:
    """Valida extensión y sanea el nombre del archivo impidiendo path traversal."""
    if not raw_name or "\x00" in raw_name:
        raise EvidenceValidationError("Nombre de archivo inválido.", status_code=422)
    if ".." in raw_name:
        raise EvidenceValidationError(
            "Ruta no permitida en el nombre del archivo.", status_code=422
        )
    base = Path(raw_name).name.strip()
    if not base or base in {".", ".."}:
        raise EvidenceValidationError("Nombre de archivo vacío o inválido.", status_code=422)

    ext = Path(base).suffix.lower()
    if ext not in ALLOWED_EVIDENCE_EXTENSIONS:
        allowed_str = ", ".join(sorted(ALLOWED_EVIDENCE_EXTENSIONS))
        raise EvidenceValidationError(
            f"Extensión '{ext or 'sin extensión'}' no permitida. Permitidas: {allowed_str}.",
            status_code=422,
        )

    stem = _SAFE_CHAR_RE.sub("_", Path(base).stem).strip("._") or "evidencia"
    stem = stem[:80]
    safe_name = f"{stem}{ext}"
    content_type = mimetypes.guess_type(safe_name)[0] or "application/octet-stream"
    return safe_name, content_type


def validate_evidence_payload(data: bytes) -> None:
    if not data:
        raise EvidenceValidationError("El archivo de evidencia está vacío.", status_code=422)
    if len(data) > MAX_EVIDENCE_BYTES:
        raise EvidenceValidationError(
            "El archivo supera el límite máximo permitido de 10 MB.",
            status_code=413,
        )


def _resolve_target_file(evidences_dir: Path, stored_filename: str) -> Path:
    if ".." in stored_filename or "/" in stored_filename or "\\" in stored_filename:
        raise EvidenceValidationError("Nombre de archivo almacenado no permitido.", status_code=422)
    base_resolved = evidences_dir.resolve()
    target = (base_resolved / stored_filename).resolve()
    if not target.is_relative_to(base_resolved):
        raise EvidenceValidationError("Ruta de evidencia fuera del workspace.", status_code=422)
    return target


def save_evidence_file(
    evidences_dir: Path,
    evidence_id: str,
    safe_original_filename: str,
    data: bytes,
) -> tuple[str, str]:
    evidences_dir.mkdir(parents=True, exist_ok=True)
    stored_filename = f"{evidence_id}_{safe_original_filename}"
    target = _resolve_target_file(evidences_dir, stored_filename)
    digest = compute_bytes_sha256(data)
    target.write_bytes(data)
    return stored_filename, digest


def read_evidence_file(evidences_dir: Path, stored_filename: str) -> bytes:
    target = _resolve_target_file(evidences_dir, stored_filename)
    if not target.is_file():
        raise FileNotFoundError(f"Archivo de evidencia '{stored_filename}' no encontrado en disco.")
    return target.read_bytes()


def delete_evidence_file(evidences_dir: Path, stored_filename: str) -> bool:
    target = _resolve_target_file(evidences_dir, stored_filename)
    if target.is_file():
        target.unlink()
        return True
    return False


def verify_evidence_on_disk(
    evidences_dir: Path,
    item: EvidenceVaultItem,
) -> EvidenceIntegrityResult:
    try:
        raw = read_evidence_file(evidences_dir, item.stored_filename)
    except FileNotFoundError:
        return EvidenceIntegrityResult(
            evidence_id=item.evidence_id,
            original_filename=item.original_filename,
            entity_type=item.entity_type,
            entity_id=item.entity_id,
            expected_sha256=item.sha256_hash,
            actual_sha256=None,
            status="missing",
        )
    actual_hash = compute_bytes_sha256(raw)
    status = "verified" if actual_hash == item.sha256_hash else "tampered"
    return EvidenceIntegrityResult(
        evidence_id=item.evidence_id,
        original_filename=item.original_filename,
        entity_type=item.entity_type,
        entity_id=item.entity_id,
        expected_sha256=item.sha256_hash,
        actual_sha256=actual_hash,
        status=status,
    )
