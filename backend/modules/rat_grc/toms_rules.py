from backend.modules.rat_grc.models import TreatmentActivity
from backend.modules.rat_grc.toms import TOMSControlsRecord, TOMSSignal

TOMS_RULES_VERSION = "1.0.0"


def evaluate_toms_controls(
    activity: TreatmentActivity,
    record: TOMSControlsRecord | None,
) -> list[TOMSSignal]:
    """Evalua deterministamente el catalogo TOMs (Art. 32 RGPD / ENS) de un tratamiento."""
    if record is None:
        return []

    signals: list[TOMSSignal] = []
    sensitive = activity.has_special_categories or activity.involves_minors

    if sensitive and (not record.encryption_at_rest or not record.mfa_enforced):
        missing = []
        if not record.encryption_at_rest:
            missing.append("cifrado en reposo")
        if not record.mfa_enforced:
            missing.append("MFA obligatorio")
        signals.append(
            TOMSSignal(
                rule_triggered="R-TOM-01",
                severity="critical",
                legal_ref="Art. 32.1.a RGPD / ENS",
                explanation=(
                    f"Tratamiento sensible (Art. 9 o menores) sin {', '.join(missing)}."
                ),
            )
        )

    resilience_required = sensitive or record.ens_category_reference in {"medio", "alto"}
    if resilience_required and (not record.immutable_backups or not record.restore_tested):
        missing_res = []
        if not record.immutable_backups:
            missing_res.append("copias inmutables")
        if not record.restore_tested:
            missing_res.append("pruebas de restauracion")
        signals.append(
            TOMSSignal(
                rule_triggered="R-TOM-02",
                severity="high",
                legal_ref="Art. 32.1.c RGPD / ENS",
                explanation=(
                    f"Nivel de criticidad/ENS exige {', '.join(missing_res)}."
                ),
            )
        )

    missing_base = []
    if not record.encryption_in_transit:
        missing_base.append("cifrado en transito")
    if not record.least_privilege_rbac:
        missing_base.append("RBAC de minimo privilegio")
    if not record.access_logging:
        missing_base.append("registro de accesos")

    if missing_base:
        sev = "high" if (sensitive or record.ens_category_reference == "alto") else "medium"
        signals.append(
            TOMSSignal(
                rule_triggered="R-TOM-03",
                severity=sev,
                legal_ref="Art. 32.1.b/d RGPD / ENS",
                explanation=f"Controles base pendientes: {', '.join(missing_base)}.",
            )
        )

    return signals
