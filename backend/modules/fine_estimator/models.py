from typing import Any, Literal

from pydantic import BaseModel, Field

InfringementTier = Literal["art_83_4", "art_83_5"]
SeriousnessLevel = Literal["low", "medium", "high"]


class AggravatingFactors(BaseModel):
    intentional_or_gross_negligence: bool = False
    previous_infringements: bool = False
    delayed_or_omitted_aepd_notification: bool = False
    lack_of_dpa_or_invalid_transfer: bool = False
    affects_special_categories_or_minors: bool = False
    lack_of_cooperation: bool = False


class MitigatingFactors(BaseModel):
    prompt_mitigation_and_containment: bool = False
    proactive_voluntary_notification: bool = False
    certified_toms_and_encryption: bool = False
    full_cooperation_with_aepd: bool = False
    adherence_to_codes_or_certifications: bool = False


class FineSimulationInput(BaseModel):
    scenario_name: str = Field(
        default="Escenario de exposición RGPD",
        min_length=3,
        max_length=160,
    )
    infringement_tier: InfringementTier = "art_83_5"
    annual_turnover_eur: float = Field(..., ge=0, le=1_000_000_000_000)
    seriousness_level: SeriousnessLevel = "medium"
    aggravating: AggravatingFactors = Field(default_factory=AggravatingFactors)
    mitigating: MitigatingFactors = Field(default_factory=MitigatingFactors)
    source_incident_id: str | None = None
    source_activity_id: str | None = None
    notes: str = Field(default="", max_length=2000)


class FineStepBreakdown(BaseModel):
    step_number: int
    rule_id: str
    title: str
    detail: str
    min_eur: float
    mid_eur: float
    max_eur: float


class FineEstimationResult(BaseModel):
    estimation_id: str | None = None
    rules_version: str
    evaluated_at_utc: str
    input_snapshot: FineSimulationInput
    legal_cap_fixed_eur: float
    legal_cap_turnover_eur: float
    legal_max_eur: float
    turnover_bracket_label: str
    turnover_factor_min_pct: float
    turnover_factor_max_pct: float
    starting_min_eur: float
    starting_mid_eur: float
    starting_max_eur: float
    adjustment_multiplier: float
    estimated_min_eur: float
    estimated_mid_eur: float
    estimated_max_eur: float
    pct_of_legal_cap: float
    applied_factors: list[dict[str, Any]] = Field(default_factory=list)
    step_breakdown: list[FineStepBreakdown] = Field(default_factory=list)
    triggered_rules: list[str] = Field(default_factory=list)
    disclaimer: str
    requires_human_review: bool = True
