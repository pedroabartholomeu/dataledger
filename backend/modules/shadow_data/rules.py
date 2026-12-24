import unicodedata

from backend.modules.rat_grc.models import TreatmentActivity
from backend.modules.shadow_data.models import ColumnFinding, PIIType, ShadowDataFinding

SHADOW_RULES_VERSION = "1.0.0"

DIRECT_OR_FINANCIAL_OR_CREDENTIAL_TYPES = {
    PIIType.DNI,
    PIIType.NIE,
    PIIType.IBAN,
    PIIType.EMAIL,
    PIIType.PHONE_ES,
    PIIType.FULL_NAME,
    PIIType.HEALTH_INDICATOR,
    PIIType.MINOR_INDICATOR,
    PIIType.FINANCIAL_INDICATOR,
    PIIType.CREDENTIALS,
}


def _norm(text: str | None) -> str:
    if not text:
        return ""
    decomposed = unicodedata.normalize("NFKD", text.strip().lower())
    return "".join(ch for ch in decomposed if not unicodedata.combining(ch))


def _covered_categories(activity: TreatmentActivity) -> set[str]:
    cats = {_norm(c) for c in activity.data_categories}
    if activity.has_special_categories:
        cats.add("salud")
    if activity.involves_financial_data:
        cats.add("financieros")
    if activity.involves_minors:
        cats.add("menores")
    return cats


def evaluate_shadow_data(
    scan_id: str,
    column_findings: list[ColumnFinding],
    rat_activities: list[TreatmentActivity],
    department_declared: str | None = None,
    linked_rat_id: str | None = None,
) -> list[ShadowDataFinding]:
    """Cruza deterministamente los hallazgos por columna frente al RAT oficial (R-SHD-01..06)."""
    findings: list[ShadowDataFinding] = []
    counter = 0

    def add_finding(
        rule: str,
        severity: str,
        inferred_category: str,
        legal_ref: str,
        explanation: str,
        column_name: str | None = None,
        candidate_rat_ids: list[str] | None = None,
    ) -> None:
        nonlocal counter
        counter += 1
        findings.append(
            ShadowDataFinding(
                finding_id=f"{scan_id}-F{counter:03d}",
                scan_id=scan_id,
                rule_triggered=rule,  # type: ignore[arg-type]
                severity=severity,  # type: ignore[arg-type]
                column_name=column_name,
                inferred_category=inferred_category,
                legal_ref=legal_ref,
                explanation=explanation,
                candidate_rat_ids=candidate_rat_ids or [],
                requires_human_review=True,
            )
        )

    linked_activity = next((a for a in rat_activities if a.id == linked_rat_id), None)
    dept_norm = _norm(department_declared)
    dept_activities = (
        [a for a in rat_activities if _norm(a.department) == dept_norm] if dept_norm else rat_activities
    )

    candidate_ids = [linked_activity.id] if linked_activity else [a.id for a in dept_activities]

    # R-SHD-01: Datos Art. 9 no declarados
    art9_cols = [c for c in column_findings if c.is_special_category_art9]
    if art9_cols:
        covered_art9 = (
            linked_activity.has_special_categories
            if linked_activity
            else any(a.has_special_categories for a in dept_activities)
        )
        if not covered_art9:
            add_finding(
                rule="R-SHD-01",
                severity="critical",
                inferred_category="Salud",
                legal_ref="Art. 9 / Art. 30 RGPD",
                column_name=art9_cols[0].column_name,
                explanation=(
                    f"Se detectaron posibles datos de categoría especial (Art. 9) en "
                    f"{len(art9_cols)} columna(s) sin cobertura Art. 9 declarada en el RAT."
                ),
                candidate_rat_ids=candidate_ids,
            )

    # R-SHD-02: Shadow Data sin cobertura RAT (sin linked_rat_id)
    if not linked_activity:
        high_pii_cols = [
            c
            for c in column_findings
            if c.confidence == "high"
            and any(t in DIRECT_OR_FINANCIAL_OR_CREDENTIAL_TYPES for t in c.detected_pii_types)
        ]
        if high_pii_cols:
            dept_covered: set[str] = set()
            for act in dept_activities:
                dept_covered |= _covered_categories(act)
            uncovered = sorted({_norm(c.inferred_rat_category) for c in high_pii_cols} - dept_covered)
            if not dept_activities or uncovered:
                add_finding(
                    rule="R-SHD-02",
                    severity="high",
                    inferred_category=high_pii_cols[0].inferred_rat_category,
                    legal_ref="Art. 30 RGPD",
                    column_name=high_pii_cols[0].column_name,
                    explanation=(
                        "Archivo con datos personales de alta confianza sin tratamiento RAT vinculado "
                        "ni cobertura completa en el departamento declarado (posible Shadow Data)."
                    ),
                    candidate_rat_ids=candidate_ids,
                )

    # R-SHD-03: Scope creep frente al linked_rat_id declarado
    if linked_activity:
        rat_cats = _covered_categories(linked_activity)
        for col in column_findings:
            cat_norm = _norm(col.inferred_rat_category)
            if col.is_special_category_art9:
                continue  # Ya cubierto por R-SHD-01 si falta Art. 9
            if cat_norm == "menores":
                continue  # Cubierto específicamente por R-SHD-06
            if cat_norm and cat_norm not in rat_cats:
                add_finding(
                    rule="R-SHD-03",
                    severity="high",
                    inferred_category=col.inferred_rat_category,
                    legal_ref="Art. 5.1.c / Art. 30 RGPD",
                    column_name=col.column_name,
                    explanation=(
                        f"La columna '{col.column_name}' sugiere datos de categoría "
                        f"'{col.inferred_rat_category}', ausente en {linked_activity.id}."
                    ),
                    candidate_rat_ids=[linked_activity.id],
                )

    # R-SHD-04: Datos financieros o credenciales en archivo plano
    for col in column_findings:
        sensitive_flat = {PIIType.IBAN, PIIType.FINANCIAL_INDICATOR, PIIType.CREDENTIALS}
        if sensitive_flat.intersection(col.detected_pii_types):
            add_finding(
                rule="R-SHD-04",
                severity="high",
                inferred_category=col.inferred_rat_category,
                legal_ref="Art. 32 RGPD | ISO A.8.24 | ENS mp.si.2",
                column_name=col.column_name,
                explanation=(
                    f"La columna '{col.column_name}' contiene indicios de datos financieros o "
                    "credenciales expuestos en un archivo plano CSV/Excel sin cifrado garantizado."
                ),
                candidate_rat_ids=candidate_ids,
            )

    # R-SHD-05: Riesgo de reidentificación por >= 3 cuasi-identificadores
    quasi_cols = [c for c in column_findings if PIIType.QUASI_IDENTIFIER in c.detected_pii_types]
    if len(quasi_cols) >= 3:
        add_finding(
            rule="R-SHD-05",
            severity="medium",
            inferred_category="Identificativos",
            legal_ref="Considerando 26 RGPD / Guía AEPD de anonimización",
            column_name=None,
            explanation=(
                f"Coexisten {len(quasi_cols)} columnas clasificadas como cuasi-identificadores, "
                "lo que eleva el riesgo de reidentificación indirecta."
            ),
            candidate_rat_ids=candidate_ids,
        )

    # R-SHD-06: Indicadores de menores no declarados
    minor_cols = [c for c in column_findings if PIIType.MINOR_INDICATOR in c.detected_pii_types]
    if minor_cols:
        covered_minors = (
            linked_activity.involves_minors
            if linked_activity
            else any(a.involves_minors for a in dept_activities)
        )
        if not covered_minors:
            add_finding(
                rule="R-SHD-06",
                severity="high",
                inferred_category="Menores",
                legal_ref="Art. 8 RGPD / Art. 7 LOPDGDD",
                column_name=minor_cols[0].column_name,
                explanation=(
                    "Se detectaron posibles datos de menores en el archivo sin cobertura "
                    "involves_minors=True declarada en el RAT."
                ),
                candidate_rat_ids=candidate_ids,
            )

    return findings
