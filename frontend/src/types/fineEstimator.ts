export type InfringementTier = "art_83_4" | "art_83_5";
export type SeriousnessLevel = "low" | "medium" | "high";

export interface AggravatingFactors {
  intentional_or_gross_negligence: boolean;
  previous_infringements: boolean;
  delayed_or_omitted_aepd_notification: boolean;
  lack_of_dpa_or_invalid_transfer: boolean;
  affects_special_categories_or_minors: boolean;
  lack_of_cooperation: boolean;
}

export interface MitigatingFactors {
  prompt_mitigation_and_containment: boolean;
  proactive_voluntary_notification: boolean;
  certified_toms_and_encryption: boolean;
  full_cooperation_with_aepd: boolean;
  adherence_to_codes_or_certifications: boolean;
}

export interface FineSimulationInput {
  scenario_name: string;
  infringement_tier: InfringementTier;
  annual_turnover_eur: number;
  seriousness_level: SeriousnessLevel;
  aggravating: AggravatingFactors;
  mitigating: MitigatingFactors;
  source_incident_id?: string | null;
  source_activity_id?: string | null;
  notes?: string;
}

export interface FineStepBreakdown {
  step_number: number;
  rule_id: string;
  title: string;
  detail: string;
  min_eur: number;
  mid_eur: number;
  max_eur: number;
}

export interface AppliedFactor {
  code: string;
  label: string;
  type: "aggravating" | "mitigating";
  delta_pct: number;
}

export interface FineEstimationResult {
  estimation_id: string | null;
  rules_version: string;
  evaluated_at_utc: string;
  input_snapshot: FineSimulationInput;
  legal_cap_fixed_eur: number;
  legal_cap_turnover_eur: number;
  legal_max_eur: number;
  turnover_bracket_label: string;
  turnover_factor_min_pct: number;
  turnover_factor_max_pct: number;
  starting_min_eur: number;
  starting_mid_eur: number;
  starting_max_eur: number;
  adjustment_multiplier: number;
  estimated_min_eur: number;
  estimated_mid_eur: number;
  estimated_max_eur: number;
  pct_of_legal_cap: number;
  applied_factors: AppliedFactor[];
  step_breakdown: FineStepBreakdown[];
  triggered_rules: string[];
  disclaimer: string;
  requires_human_review: boolean;
}

export interface FinePrefillResponse {
  scenario_name: string;
  seriousness_level: SeriousnessLevel;
  aggravating: AggravatingFactors;
  mitigating: MitigatingFactors;
  rationale_notes: string[];
}
