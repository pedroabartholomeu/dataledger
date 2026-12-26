import re
import shutil
import sqlite3
from datetime import UTC, datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any

from backend.core.config import settings
from backend.core.database import resolve_sqlite_target
from backend.core.workspace_templates import WorkspaceTemplateId, apply_workspace_template

WORKSPACE_NAME_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{1,39}$")
WINDOWS_RESERVED_NAMES = {
    "con",
    "prn",
    "aux",
    "nul",
    *(f"com{i}" for i in range(1, 10)),
    *(f"lpt{i}" for i in range(1, 10)),
}
SQLITE_MAGIC_HEADER = b"SQLite format 3\x00"
MAX_BACKUP_BYTES = 25 * 1024 * 1024
EXPECTED_SCHEMA_TABLES = {
    "rat_activities",
    "rat_reviews",
    "rat_dpia_screenings",
    "rat_dpia_full_assessments",
    "rat_lia_assessments",
    "rat_toms_controls",
    "rat_ai_act_assessments",
    "shadow_scans",
    "incidents",
    "incidents_decisions",
    "dsar_requests",
    "dsar_events",
    "vendor_processors",
    "vendor_events",
    "vendor_tia_assessments",
    "vendor_security_posture",
    "audit_ledger_events",
    "capa_actions",
    "retention_schedules",
    "retention_certificates",
    "training_sessions",
    "incident_art34_exemptions",
    "privacy_gate_assessments",
    "fine_estimations",
    "dpo_opinions",
    "evidence_vault_items",
    "audit_snapshots",
}
ACTIVE_MARKER_FILE = ".active_workspace"
DEFAULT_WORKSPACE = "demo"


class BackupValidationError(ValueError):
    def __init__(self, message: str, status_code: int = 422) -> None:
        super().__init__(message)
        self.status_code = status_code


def validate_workspace_name(name: str) -> str:
    """Valida que el nombre de workspace sea un slug seguro sin path traversal."""
    cleaned = name.strip()
    if not WORKSPACE_NAME_RE.fullmatch(cleaned):
        raise ValueError(
            "El nombre debe tener entre 2 y 40 caracteres en minúscula (a-z, 0-9, '-' o '_')."
        )
    if cleaned.lower() in WINDOWS_RESERVED_NAMES:
        raise ValueError(f"El nombre '{cleaned}' está reservado por el sistema operativo.")
    return cleaned


def init_all_module_schemas(database_url: str) -> None:
    """Inicializa los esquemas de los 4 módulos sobre la BD SQLite indicada."""
    from backend.core.audit_ledger import SQLiteAuditLedgerRepository
    from backend.modules.annual_report.snapshots import SQLiteAuditSnapshotRepository
    from backend.modules.capa.repository import SQLiteCAPARepository
    from backend.modules.dpo_opinions.repository import SQLiteDPOOpinionRepository
    from backend.modules.dsar_ops.repository import SQLiteDSARRepository
    from backend.modules.evidence_vault.repository import SQLiteEvidenceVaultRepository
    from backend.modules.fine_estimator.repository import SQLiteFineEstimatorRepository
    from backend.modules.incidents.repository import SQLiteIncidentRepository
    from backend.modules.privacy_gate.repository import SQLitePrivacyGateRepository
    from backend.modules.rat_grc.repository import SQLiteRATRepository
    from backend.modules.rat_grc.risk_repository import SQLiteRATRiskRepository
    from backend.modules.retention.repository import SQLiteRetentionRepository
    from backend.modules.shadow_data.repository import SQLiteShadowDataRepository
    from backend.modules.training.repository import SQLiteTrainingRepository
    from backend.modules.vendors.repository import SQLiteVendorRepository

    SQLiteRATRepository(database_url=database_url).init_schema()
    SQLiteRATRiskRepository(database_url=database_url).init_schema()
    SQLiteShadowDataRepository(database_url=database_url).init_schema()
    SQLiteIncidentRepository(database_url=database_url).init_schema()
    SQLiteDSARRepository(database_url=database_url).init_schema()
    SQLiteVendorRepository(database_url=database_url).init_schema()
    SQLiteAuditLedgerRepository(database_url=database_url).init_schema()
    SQLiteCAPARepository(database_url=database_url).init_schema()
    SQLiteRetentionRepository(database_url=database_url).init_schema()
    SQLiteTrainingRepository(database_url=database_url).init_schema()
    SQLitePrivacyGateRepository(database_url=database_url).init_schema()
    SQLiteFineEstimatorRepository(database_url=database_url).init_schema()
    SQLiteDPOOpinionRepository(database_url=database_url).init_schema()
    SQLiteEvidenceVaultRepository(database_url=database_url).init_schema()
    SQLiteAuditSnapshotRepository(database_url=database_url).init_schema()


class WorkspaceManager:
    """Gestiona workspaces SQLite aislados en data/workspaces/."""

    def __init__(
        self,
        base_dir: Path | None = None,
        legacy_demo_db: Path | None = None,
    ) -> None:
        self.base_dir = (base_dir or Path(settings.workspaces_dir)).resolve()
        self.base_dir.mkdir(parents=True, exist_ok=True)
        self._marker_path = self.base_dir / ACTIVE_MARKER_FILE

        if legacy_demo_db is not None:
            self._legacy_demo_db: Path | None = legacy_demo_db
        else:
            try:
                target = resolve_sqlite_target(settings.database_url)
                self._legacy_demo_db = None if target == ":memory:" else Path(target)
            except ValueError:
                self._legacy_demo_db = None

        self._ensure_demo_workspace()

    def _resolve_workspace_path(self, name: str) -> Path:
        valid = validate_workspace_name(name)
        candidate = (self.base_dir / f"{valid}.db").resolve()
        if candidate.parent != self.base_dir:
            raise ValueError("Ruta de workspace no permitida.")
        return candidate

    def get_workspace_database_url(self, name: str) -> str:
        path = self._resolve_workspace_path(name)
        return f"sqlite:///{path.as_posix()}"

    def get_workspace_evidences_dir(self, name: str) -> Path:
        valid = validate_workspace_name(name)
        candidate = (self.base_dir / valid / "evidences").resolve()
        if not candidate.is_relative_to(self.base_dir):
            raise ValueError("Ruta de evidencias no permitida.")
        candidate.mkdir(parents=True, exist_ok=True)
        return candidate

    def _ensure_demo_workspace(self) -> None:
        demo_path = self._resolve_workspace_path(DEFAULT_WORKSPACE)
        if not demo_path.exists():
            if self._legacy_demo_db and self._legacy_demo_db.is_file():
                shutil.copy2(self._legacy_demo_db, demo_path)
            init_all_module_schemas(self.get_workspace_database_url(DEFAULT_WORKSPACE))
        if not self._marker_path.exists():
            self._marker_path.write_text(DEFAULT_WORKSPACE, encoding="utf-8")

    def get_active_workspace(self) -> str:
        if self._marker_path.is_file():
            raw = self._marker_path.read_text(encoding="utf-8").strip()
            try:
                valid = validate_workspace_name(raw)
                if self._resolve_workspace_path(valid).is_file():
                    return valid
            except ValueError:
                pass
        return DEFAULT_WORKSPACE

    def get_active_database_url(self) -> str:
        return self.get_workspace_database_url(self.get_active_workspace())

    def _workspace_metadata(self, name: str, path: Path, active_name: str) -> dict[str, Any]:
        stat = path.stat()
        return {
            "name": name,
            "is_demo": name == DEFAULT_WORKSPACE,
            "is_active": name == active_name,
            "size_bytes": stat.st_size,
            "updated_at_utc": datetime.fromtimestamp(stat.st_mtime, tz=UTC).isoformat(),
        }

    def list_workspaces(self) -> list[dict[str, Any]]:
        active_name = self.get_active_workspace()
        items: list[dict[str, Any]] = []
        for entry in self.base_dir.glob("*.db"):
            try:
                valid = validate_workspace_name(entry.stem)
            except ValueError:
                continue
            items.append(self._workspace_metadata(valid, entry, active_name))
        items.sort(key=lambda item: (0 if item["is_demo"] else 1, item["name"]))
        return items

    def create_workspace(
        self,
        name: str,
        template: WorkspaceTemplateId = "empty",
    ) -> dict[str, Any]:
        valid = validate_workspace_name(name)
        path = self._resolve_workspace_path(valid)
        if path.exists():
            raise FileExistsError(f"El workspace '{valid}' ya existe.")
        db_url = f"sqlite:///{path.as_posix()}"
        init_all_module_schemas(db_url)
        seeded_counts = apply_workspace_template(db_url, template)
        meta = self._workspace_metadata(valid, path, self.get_active_workspace())
        return {**meta, "template": template, "seeded_counts": seeded_counts}

    def activate_workspace(self, name: str) -> str:
        valid = validate_workspace_name(name)
        path = self._resolve_workspace_path(valid)
        if not path.is_file():
            raise FileNotFoundError(f"Workspace '{valid}' no encontrado.")
        init_all_module_schemas(f"sqlite:///{path.as_posix()}")
        self._marker_path.write_text(valid, encoding="utf-8")
        return valid

    def export_backup_bytes(self, name: str) -> bytes:
        valid = validate_workspace_name(name)
        src_path = self._resolve_workspace_path(valid)
        if not src_path.is_file():
            raise FileNotFoundError(f"Workspace '{valid}' no encontrado.")

        with TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            dst_path = Path(tmp) / f"{valid}_backup.db"
            src_conn = sqlite3.connect(str(src_path))
            dst_conn = sqlite3.connect(str(dst_path))
            try:
                src_conn.backup(dst_conn)
            finally:
                dst_conn.close()
                src_conn.close()
            return dst_path.read_bytes()

    def restore_backup_bytes(self, name: str, payload: bytes) -> dict[str, Any]:
        valid = validate_workspace_name(name)
        dst_path = self._resolve_workspace_path(valid)
        if not dst_path.is_file():
            raise FileNotFoundError(f"Workspace '{valid}' no encontrado.")
        if len(payload) > MAX_BACKUP_BYTES:
            raise BackupValidationError(
                "El archivo supera el límite máximo permitido de 25 MB.",
                status_code=413,
            )
        if not payload.startswith(SQLITE_MAGIC_HEADER):
            raise BackupValidationError(
                "El archivo no es una base de datos SQLite válida.",
                status_code=422,
            )

        with TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            tmp_path = Path(tmp) / "restore_candidate.db"
            tmp_path.write_bytes(payload)

            check_conn: sqlite3.Connection | None = None
            try:
                check_conn = sqlite3.connect(str(tmp_path))
                row = check_conn.execute("PRAGMA integrity_check").fetchone()
                if not row or row[0] != "ok":
                    raise BackupValidationError(
                        "La copia de seguridad no superó la comprobación de integridad SQLite.",
                        status_code=422,
                    )
                table_rows = check_conn.execute(
                    "SELECT name FROM sqlite_master WHERE type = 'table'"
                ).fetchall()
                tables = {r[0] for r in table_rows}
                if not tables.intersection(EXPECTED_SCHEMA_TABLES):
                    raise BackupValidationError(
                        "La base de datos no contiene el esquema de DataLedger.",
                        status_code=422,
                    )
            except sqlite3.DatabaseError as exc:
                raise BackupValidationError(
                    "El archivo SQLite está corrupto o no se pudo leer.",
                    status_code=422,
                ) from exc
            finally:
                if check_conn is not None:
                    check_conn.close()

            init_all_module_schemas(f"sqlite:///{tmp_path.as_posix()}")

            src_conn = sqlite3.connect(str(tmp_path))
            dst_conn = sqlite3.connect(str(dst_path))
            try:
                src_conn.backup(dst_conn)
            finally:
                dst_conn.close()
                src_conn.close()

        return self._workspace_metadata(valid, dst_path, self.get_active_workspace())


_default_manager: WorkspaceManager | None = None


def get_workspace_manager() -> WorkspaceManager:
    global _default_manager
    if _default_manager is None:
        _default_manager = WorkspaceManager()
    return _default_manager
