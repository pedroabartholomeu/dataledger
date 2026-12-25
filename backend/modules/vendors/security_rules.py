from datetime import UTC, date, datetime

from backend.modules.rat_grc.models import TreatmentActivity
from backend.modules.vendors.models import VendorProcessor
from backend.modules.vendors.security_posture import (
    VendorSecurityPostureRecord,
    VendorSecuritySignal,
)

VENDOR_SEC_RULES_VERSION = "1.0.0"


def _has_art9_linkage(vendor: VendorProcessor, rat_activities: list[TreatmentActivity]) -> bool:
    linked = set(vendor.linked_rat_ids)
    return any(act.id in linked and act.has_special_categories for act in rat_activities)


def _is_cert_expired(cert_expiry_utc: str | None, reference_date: date) -> bool:
    if not cert_expiry_utc:
        return False
    raw = cert_expiry_utc.strip()
    try:
        parsed = datetime.fromisoformat(raw).date() if "T" in raw else date.fromisoformat(raw[:10])
    except ValueError:
        return False
    return parsed < reference_date


def evaluate_vendor_security_posture(
    vendor: VendorProcessor,
    rat_activities: list[TreatmentActivity],
    posture: VendorSecurityPostureRecord | None,
    *,
    reference_date: date | None = None,
) -> list[VendorSecuritySignal]:
    """Evalua deterministamente la postura de seguridad del encargado (Art. 28.1 / NIS2 Art. 21.2.d)."""
    if posture is None:
        return []

    today = reference_date or datetime.now(UTC).date()
    signals: list[VendorSecuritySignal] = []
    high_exposure = vendor.criticality == "high" or _has_art9_linkage(vendor, rat_activities)
    has_any_cert = (
        posture.iso_27001_certified
        or posture.soc2_type2_certified
        or posture.ens_certified_level != "none"
    )

    if high_exposure and not has_any_cert:
        signals.append(
            VendorSecuritySignal(
                rule_triggered="R-VND-SEC-01",
                severity="critical",
                legal_ref="Art. 28.1 RGPD / NIS2 Art. 21.2.d",
                explanation=(
                    "Encargado de criticidad alta o con datos Art. 9 sin certificacion "
                    "ISO 27001, ENS ni SOC 2 Type II declarada."
                ),
            )
        )

    if has_any_cert and _is_cert_expired(posture.cert_expiry_utc, today):
        signals.append(
            VendorSecuritySignal(
                rule_triggered="R-VND-SEC-02",
                severity="high",
                legal_ref="Art. 28.1 RGPD / NIS2 Art. 21.2.d",
                explanation=(
                    f"La certificacion de seguridad declarada caduco el {posture.cert_expiry_utc[:10]}."
                ),
            )
        )

    if high_exposure:
        if not posture.supports_sso_mfa:
            signals.append(
                VendorSecuritySignal(
                    rule_triggered="R-VND-SEC-03",
                    severity="high",
                    legal_ref="Art. 32 RGPD / NIS2 Art. 21.2.d",
                    explanation="Proveedor critico o Art. 9 sin soporte declarado de SSO / MFA.",
                )
            )
        if not posture.pentest_last_12m:
            signals.append(
                VendorSecuritySignal(
                    rule_triggered="R-VND-SEC-03",
                    severity="medium",
                    legal_ref="Art. 32.1.d RGPD / NIS2 Art. 21.2.d",
                    explanation="Proveedor critico o Art. 9 sin pentest independiente en los ultimos 12 meses.",
                )
            )

    return signals
