import { afterEach, describe, expect, it, vi } from "vitest";

import {
  ApiError,
  downloadRatExport,
  listActivities,
  listAiActAssessments,
  parseApiErrorDetail,
  resolveApiBaseUrl,
  runAiActAssessment,
  runDpiaScreening,
  saveAiActDecision,
  saveDpiaDecision,
  upsertActivity,
} from "./ratClient";
import { computeRatKpis, filterActivities, getAiActBadgeMeta, getDpiaBadgeMeta } from "../utils/metrics";
import type { EvaluatedActivity, TreatmentActivity } from "../types/rat";

function makeActivity(overrides: Partial<TreatmentActivity> = {}): TreatmentActivity {
  return {
    id: "RAT-001",
    name: "Historiales Clínicos",
    department: "Dirección Médica",
    controller_name: "Clínica Demo S.L.",
    controller_contact: "privacidad@demo.invalid",
    purpose_bases: [],
    purpose: "Prestación sanitaria",
    legal_basis: "Art. 6.1.b RGPD",
    special_category_basis: "Art. 9.2.h RGPD",
    data_subjects: ["Pacientes"],
    data_categories: ["Identificativos", "Salud"],
    recipients: ["Personal sanitario"],
    has_special_categories: true,
    involves_minors: false,
    involves_financial_data: false,
    international_transfers: false,
    transfer_destinations: [],
    transfer_mechanism: null,
    retention_period: "5 años (Ley 41/2002)",
    review_cycle_months: 6,
    last_reviewed_at: "2026-10-15",
    implemented_controls: ["CTRL-RBAC", "CTRL-BACKUP"],
    control_assessments: [],
    dpo_validated: false,
    ...overrides,
  };
}

describe("parseApiErrorDetail", () => {
  it("parses FastAPI 422 validation errors into readable message and fieldErrors", () => {
    const parsed = parseApiErrorDetail({
      detail: [
        { loc: ["body", "transfer_mechanism"], msg: "Field required" },
        { loc: ["body", "implemented_controls"], msg: "Unknown control" },
      ],
    });
    expect(parsed.fieldErrors).toEqual({
      transfer_mechanism: "Field required",
      implemented_controls: "Unknown control",
    });
    expect(parsed.message).toContain("transfer_mechanism: Field required");
    expect(parsed.message).toContain("implemented_controls: Unknown control");
  });

  it("handles string detail and unknown payloads cleanly", () => {
    expect(parseApiErrorDetail({ detail: "No encontrada" }).message).toBe("No encontrada");
    expect(parseApiErrorDetail(null).message).toBe("Error inesperado al comunicar con la API.");
  });
});

describe("resolveApiBaseUrl", () => {
  it("uses relative path in production build and loopback in dev", () => {
    expect(resolveApiBaseUrl({ PROD: true })).toBe("");
    expect(resolveApiBaseUrl({ PROD: false })).toBe("http://127.0.0.1:8000");
    expect(resolveApiBaseUrl({ PROD: true, VITE_API_BASE_URL: "http://127.0.0.1:9000/" })).toBe(
      "http://127.0.0.1:9000",
    );
  });
});

describe("DPIA screening client and badge helper", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("maps all DPIA states to compact badge labels and tones", () => {
    expect(getDpiaBadgeMeta(null).label).toBe("Sin cribado");
    expect(
      getDpiaBadgeMeta({ outcome: "dpia_required", dpo_decision: "pending" } as never),
    ).toEqual({ label: "EIPD Req.", tone: "critical" });
    expect(
      getDpiaBadgeMeta({ outcome: "dpia_recommended", dpo_decision: "pending" } as never),
    ).toEqual({ label: "Revisar", tone: "warning" });
    expect(
      getDpiaBadgeMeta({ outcome: "dpia_not_required", dpo_decision: "pending" } as never),
    ).toEqual({ label: "No req.", tone: "ok" });
    expect(
      getDpiaBadgeMeta({ outcome: "dpia_required", dpo_decision: "exempted_with_rationale" } as never),
    ).toEqual({ label: "Exenta DPO", tone: "neutral" });
  });

  it("posts DPIA screening and surfaces ApiError 422 on invalid exemption", async () => {
    const fetchSpy = vi
      .spyOn(globalThis, "fetch")
      .mockResolvedValueOnce(
        new Response(JSON.stringify({ status: "recorded", screening: { screening_id: "D1" } }), {
          status: 201,
          headers: { "Content-Type": "application/json" },
        }),
      )
      .mockResolvedValueOnce(
        new Response(JSON.stringify({ detail: "Justificación mínima de 15 caracteres" }), {
          status: 422,
          headers: { "Content-Type": "application/json" },
        }),
      );

    const created = await runDpiaScreening("RAT-001", {
      evaluation_or_scoring: false,
      automated_decision_legal_effect: false,
      systematic_monitoring: false,
      large_scale: true,
      dataset_matching_or_combining: false,
      vulnerable_subjects: false,
      innovative_tech_or_ai: false,
      prevents_right_or_service: false,
      biometric_or_genetic_identification: false,
      geolocation_tracking: false,
      justification_notes: "",
    });
    expect(created.screening.screening_id).toBe("D1");
    expect(fetchSpy).toHaveBeenCalledWith(
      "http://127.0.0.1:8000/api/v1/rat/activities/RAT-001/dpia-screening",
      expect.objectContaining({ method: "POST" }),
    );

    await expect(
      saveDpiaDecision("RAT-001", "D1", {
        dpo_decision: "exempted_with_rationale",
        dpo_rationale: "corto",
        decided_by: "DPO",
      }),
    ).rejects.toMatchObject({ name: "ApiError", status: 422 });
  });

  it("downloads RAT export as PDF blob", async () => {
    const click = vi.fn();
    const remove = vi.fn();
    const anchor = { href: "", download: "", click, remove };
    vi.stubGlobal("window", {
      URL: { createObjectURL: vi.fn(() => "blob:rat"), revokeObjectURL: vi.fn() },
    });
    vi.stubGlobal("document", {
      createElement: vi.fn(() => anchor),
      body: { appendChild: vi.fn() },
    });
    const fetchSpy = vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response(new Blob(["%PDF-1.4"], { type: "application/pdf" }), { status: 200 }),
    );
    try {
      await downloadRatExport("pdf");
      expect(fetchSpy).toHaveBeenCalledWith("http://127.0.0.1:8000/api/v1/rat/export?format=pdf");
      expect(anchor.download).toBe("rat_art30_export.pdf");
      expect(click).toHaveBeenCalledOnce();
    } finally {
      vi.unstubAllGlobals();
    }
  });
});

describe("ratClient", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("calls GET /api/v1/rat/activities and returns audit envelope", async () => {
    const envelope = {
      exported_at_utc: "2026-12-24T17:00:00+00:00",
      module: "rat_grc",
      rules_version: "1.0.0",
      deterministic_engine: true,
      data: [],
    };
    const fetchMock = vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response(JSON.stringify(envelope), {
        status: 200,
        headers: { "Content-Type": "application/json" },
      }),
    );

    const result = await listActivities();
    expect(fetchMock).toHaveBeenCalledWith("http://127.0.0.1:8000/api/v1/rat/activities", undefined);
    expect(result.rules_version).toBe("1.0.0");
    expect(result.data).toEqual([]);
  });

  it("throws ApiError with status 422 on validation failure", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response(
        JSON.stringify({
          detail: [{ loc: ["body", "retention_period"], msg: "Invalid value" }],
        }),
        { status: 422, headers: { "Content-Type": "application/json" } },
      ),
    );

    await expect(upsertActivity(makeActivity())).rejects.toMatchObject({
      name: "ApiError",
      status: 422,
      fieldErrors: { retention_period: "Invalid value" },
    });
    expect(new ApiError(422, "err")).toBeInstanceOf(Error);
  });
});

describe("metrics helpers", () => {
  const sampleEntries: EvaluatedActivity[] = [
    {
      activity: makeActivity({ id: "RAT-001", department: "Médico", dpo_validated: false }),
      findings_count: 2,
      findings: [
        {
          treatment_id: "RAT-001",
          rule_triggered: "R-RAT-03",
          severity: "critical",
          control_id: "CTRL-ENC-REST",
          legal_ref: "Art. 32.1.a",
          explanation: "Falta cifrado",
          requires_human_review: true,
        },
        {
          treatment_id: "RAT-001",
          rule_triggered: "R-RAT-06",
          severity: "medium",
          legal_ref: "Art. 5.1.e",
          explanation: "Plazo vago",
          requires_human_review: true,
        },
      ],
    },
    {
      activity: makeActivity({
        id: "RAT-002",
        name: "Nóminas",
        department: "RRHH",
        purpose: "Pago de salarios",
        has_special_categories: false,
        dpo_validated: true,
      }),
      findings_count: 0,
      findings: [],
    },
  ];

  it("computes deterministic KPIs", () => {
    expect(computeRatKpis(sampleEntries)).toEqual({
      totalActivities: 2,
      totalFindings: 2,
      criticalFindings: 1,
      compliantActivities: 1,
      validatedByDpo: 1,
    });
  });

  it("filters by search, department and compliance status", () => {
    expect(filterActivities(sampleEntries, { search: "salarios", department: "ALL", status: "all" })).toHaveLength(1);
    expect(filterActivities(sampleEntries, { search: "", department: "Médico", status: "all" })).toHaveLength(1);
    expect(filterActivities(sampleEntries, { search: "", department: "ALL", status: "compliant" })).toHaveLength(1);
    expect(filterActivities(sampleEntries, { search: "", department: "ALL", status: "with_gaps" })).toHaveLength(1);
  });
});

describe("EU AI Act client and badge helper", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("maps EU AI Act risk tiers to compact badges", () => {
    expect(getAiActBadgeMeta(null)).toBeNull();
    expect(getAiActBadgeMeta({ risk_tier: "not_applicable" } as never)).toBeNull();
    expect(getAiActBadgeMeta({ risk_tier: "prohibited" } as never)).toEqual({
      label: "IA Prohibida",
      tone: "critical",
    });
    expect(getAiActBadgeMeta({ risk_tier: "high_risk" } as never)).toEqual({
      label: "IA Alto Riesgo",
      tone: "critical",
    });
    expect(getAiActBadgeMeta({ risk_tier: "limited_risk" } as never)).toEqual({
      label: "IA Limitado",
      tone: "accent",
    });
    expect(getAiActBadgeMeta({ risk_tier: "minimal_risk" } as never)).toEqual({
      label: "IA Mínimo",
      tone: "ok",
    });
  });

  it("runs, lists and saves decisions for EU AI Act assessments", async () => {
    const mockAssessment = {
      assessment_id: "AIA-1",
      activity_id: "RAT-001",
      rules_version: "1.0.0",
      evaluated_at_utc: "2026-12-25T00:00:00Z",
      input_snapshot: {
        uses_ai_system: true,
        ai_system_name: "Triaje IA",
        ai_role: "deployer" as const,
        is_public_authority_or_public_service: true,
        subliminal_or_manipulative_harm: false,
        exploits_vulnerability: false,
        social_scoring: false,
        biometric_categorization_sensitive: false,
        emotion_recognition_workplace_education: false,
        untargeted_facial_scraping: false,
        high_risk_domain: "essential_services_credit_insurance" as const,
        profiling_natural_persons: true,
        art6_3_exception_claimed: false,
        direct_human_interaction_chatbot: false,
        generates_synthetic_content_or_deepfakes: false,
        human_oversight_defined: false,
        fria_completed: false,
        notes: "",
      },
      inherited_rat_signals: [],
      risk_tier: "high_risk" as const,
      fria_required: true,
      dpia_linkage_warning: false,
      art6_3_exception_overridden: false,
      triggered_rules: ["R-AIA-03" as const],
      obligations_checklist: ["Completar FRIA"],
      explanation: "Alto riesgo.",
      dpo_decision: "pending" as const,
      dpo_rationale: null,
      decided_by: null,
      decided_at_utc: null,
      requires_human_review: true,
    };

    const fetchSpy = vi
      .spyOn(globalThis, "fetch")
      .mockResolvedValueOnce(
        new Response(JSON.stringify({ status: "recorded", assessment: mockAssessment }), {
          status: 201,
          headers: { "Content-Type": "application/json" },
        }),
      )
      .mockResolvedValueOnce(
        new Response(
          JSON.stringify({ module: "rat_grc", rules_version: "1.0.0", data: [mockAssessment] }),
          { status: 200, headers: { "Content-Type": "application/json" } },
        ),
      )
      .mockResolvedValueOnce(
        new Response(
          JSON.stringify({
            status: "updated",
            assessment: { ...mockAssessment, dpo_decision: "approved_with_controls" },
          }),
          { status: 200, headers: { "Content-Type": "application/json" } },
        ),
      );

    const created = await runAiActAssessment("RAT-001", mockAssessment.input_snapshot);
    expect(created.assessment.risk_tier).toBe("high_risk");
    const listed = await listAiActAssessments("RAT-001");
    expect(listed.data).toHaveLength(1);
    const decided = await saveAiActDecision("RAT-001", "AIA-1", {
      dpo_decision: "approved_with_controls",
      dpo_rationale: "Aprobado con controles y FRIA Art. 27 en ejecución.",
      decided_by: "DPO Interno",
    });
    expect(decided.assessment.dpo_decision).toBe("approved_with_controls");
    expect(fetchSpy).toHaveBeenCalledTimes(3);
  });
});
