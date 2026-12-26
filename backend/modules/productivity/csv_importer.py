from datetime import date

from pydantic import BaseModel, Field, ValidationError

from backend.modules.rat_grc.models import LegalBasisArt6, PurposeLegalBasis, TreatmentActivity
from backend.modules.rat_grc.repository import RATRepository
from backend.modules.vendors.models import DPAStatus, VendorCriticality, VendorProcessor
from backend.modules.vendors.repository import VendorRepository


class RatCsvImportRow(BaseModel):
    id: str | None = None
    name: str
    department: str
    purpose: str = "Finalidad operativa pendiente de detallar"
    legal_basis_code: str = "art_6_1_b"
    has_special_categories: bool = False
    retention_period: str = "Pendiente de definir"


class VendorCsvImportRow(BaseModel):
    id: str | None = None
    name: str
    service_category: str = "Servicios externos"
    country: str = "ES"
    dpa_status: str = "missing"
    criticality: str = "medium"
    international_transfer: bool = False


class BulkRatImportRequest(BaseModel):
    rows: list[RatCsvImportRow] = Field(..., max_length=200)


class BulkVendorImportRequest(BaseModel):
    rows: list[VendorCsvImportRow] = Field(..., max_length=200)


class BulkImportResult(BaseModel):
    imported_count: int
    skipped_count: int
    created_ids: list[str]
    errors: list[str]


def _next_id(existing: list[str], prefix: str) -> str:
    max_num = 0
    for item_id in existing:
        if item_id.startswith(prefix):
            try:
                max_num = max(max_num, int(item_id.removeprefix(prefix)))
            except ValueError:
                continue
    return f"{prefix}{max_num + 1:03d}"


def _parse_legal_basis(raw: str) -> LegalBasisArt6:
    cleaned = raw.strip().lower()
    mapping = {
        "art_6_1_a": LegalBasisArt6.CONSENT,
        "consentimiento": LegalBasisArt6.CONSENT,
        "consent": LegalBasisArt6.CONSENT,
        "art_6_1_b": LegalBasisArt6.CONTRACT,
        "contrato": LegalBasisArt6.CONTRACT,
        "contract": LegalBasisArt6.CONTRACT,
        "art_6_1_c": LegalBasisArt6.LEGAL_OBLIGATION,
        "obligacion legal": LegalBasisArt6.LEGAL_OBLIGATION,
        "legal_obligation": LegalBasisArt6.LEGAL_OBLIGATION,
        "art_6_1_e": LegalBasisArt6.PUBLIC_INTEREST,
        "art_6_1_f": LegalBasisArt6.LEGITIMATE_INTEREST,
        "interes legitimo": LegalBasisArt6.LEGITIMATE_INTEREST,
        "interés legítimo": LegalBasisArt6.LEGITIMATE_INTEREST,
        "legitimate_interest": LegalBasisArt6.LEGITIMATE_INTEREST,
    }
    return mapping.get(cleaned, LegalBasisArt6.CONTRACT)


def import_rat_rows(rows: list[RatCsvImportRow], rat_repo: RATRepository) -> BulkImportResult:
    today = date.today()
    existing_ids = [a.id for a in rat_repo.list_all()]
    created_ids: list[str] = []
    errors: list[str] = []

    for idx, row in enumerate(rows, start=1):
        name = row.name.strip()
        dept = row.department.strip()
        if len(name) < 2 or len(dept) < 2:
            errors.append(f"Fila {idx}: nombre y departamento son obligatorios (mín. 2 caracteres).")
            continue
        rat_id = (row.id or "").strip() or _next_id(existing_ids, "RAT-CSV-")
        existing_ids.append(rat_id)
        try:
            activity = TreatmentActivity(
                id=rat_id,
                name=name,
                department=dept,
                purpose_bases=[
                    PurposeLegalBasis(
                        purpose=row.purpose.strip() or "Finalidad operativa",
                        legal_basis_code=_parse_legal_basis(row.legal_basis_code),
                    )
                ],
                has_special_categories=row.has_special_categories,
                retention_period=row.retention_period.strip() or "Pendiente de definir",
                last_reviewed_at=today,
                dpo_validated=False,
            )
            rat_repo.upsert(activity)
            created_ids.append(rat_id)
        except (ValidationError, ValueError) as exc:
            errors.append(f"Fila {idx}: {exc}")

    return BulkImportResult(
        imported_count=len(created_ids),
        skipped_count=len(errors),
        created_ids=created_ids,
        errors=errors,
    )


def import_vendor_rows(rows: list[VendorCsvImportRow], vendor_repo: VendorRepository) -> BulkImportResult:
    today = date.today()
    existing_ids = [v.id for v in vendor_repo.list_all()]
    created_ids: list[str] = []
    errors: list[str] = []
    valid_dpa = {"signed", "in_negotiation", "missing", "expired"}
    valid_crit = {"low", "medium", "high"}

    for idx, row in enumerate(rows, start=1):
        name = row.name.strip()
        country = row.country.strip().upper()[:2]
        if len(name) < 2 or len(country) != 2:
            errors.append(f"Fila {idx}: nombre (mín. 2) y país ISO-2 son obligatorios.")
            continue
        dpa: DPAStatus = row.dpa_status.strip().lower() if row.dpa_status.strip().lower() in valid_dpa else "missing"  # type: ignore[assignment]
        crit: VendorCriticality = row.criticality.strip().lower() if row.criticality.strip().lower() in valid_crit else "medium"  # type: ignore[assignment]
        vid = (row.id or "").strip() or _next_id(existing_ids, "VND-CSV-")
        existing_ids.append(vid)
        try:
            vendor = VendorProcessor(
                id=vid,
                name=name,
                service_category=row.service_category.strip() or "Servicios externos",
                country=country,
                dpa_status=dpa,
                criticality=crit,
                international_transfer=row.international_transfer,
                last_assessed_at=today,
            )
            vendor_repo.upsert(vendor)
            created_ids.append(vid)
        except (ValidationError, ValueError) as exc:
            errors.append(f"Fila {idx}: {exc}")

    return BulkImportResult(
        imported_count=len(created_ids),
        skipped_count=len(errors),
        created_ids=created_ids,
        errors=errors,
    )
