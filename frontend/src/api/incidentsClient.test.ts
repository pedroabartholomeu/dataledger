import { afterEach, describe, expect, it, vi } from "vitest";

import { generateIncidentDraft, upsertIncident } from "./incidentsClient";
import {
  computeIncidentKpis,
  formatRemainingHours,
  sortIncidentsByUrgency,
} from "../utils/incidentMetrics";
import type { EvaluatedIncident, RegulatoryDeadline } from "../types/incidents";

function makeIncident(overrides: Partial<EvaluatedIncident> = {}): EvaluatedIncident {
  return {
    ticket: {
      incident_id: "INC-001",
      title: "Ransomware nodo clínico",
      source_system: "EDR",
      detected_at_utc: "2026-12-24T08:00:00Z",
      controller_awareness_at_utc: "2026-12-24T10:00:00Z",
      nis2_significant_awareness_at_utc: "2026-12-24T10:00:00Z",
      entity_in_nis2_scope: true,
      is_significant_service_disruption: true,
      affects_personal_data: true,
      linked_rat_ids: ["RAT-001"],
      affected_data_categories: ["Identificativos", "Salud"],
      has_special_categories_art9: true,
      involves_minors: true,
      involves_financial_data: false,
      estimated_affected_subjects: 1400,
      cia_impact: {
        confidentiality: true,
        integrity: true,
        availability: true,
        encryption_at_rest_intact: false,
        backup_recovery_verified: false,
      },
      malicious_intent: true,
      containment_status: "investigating",
      technical_summary: "Resumen técnico sin PII.",
      rules_version: "1.0.0",
    },
    risk_breakdown: {
      dpc_score: 4.0,
      ei_score: 1.0,
      cb_score: 1.5,
      total_score: 5.5,
      risk_level: "very_high",
      factor_explanations: ["DPC = 4.0"],
      methodology_ref: "ENISA/AEPD",
    },
    deadlines: [
      {
        clock_id: "NIS2-24H",
        regime: "NIS2",
        obligation_name: "Alerta temprana CSIRT (24h)",
        applies: true,
        applicability_reason: "R-INC-01",
        trigger_event: "Constancia NIS2",
        trigger_timestamp_utc: "2026-12-24T10:00:00Z",
        due_at_utc: "2026-12-25T10:00:00Z",
        remaining_hours: 4.5,
        status: "due_soon",
        requires_human_validation: true,
      },
    ],
    rat_cross_checks: [],
    ...overrides,
  };
}

describe("incidentsClient", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("propagates ApiError 422 on chronology validation error", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response(
        JSON.stringify({
          detail: [
            {
              loc: ["body"],
              msg: "controller_awareness_at_utc no puede ser anterior a detected_at_utc",
            },
          ],
        }),
        { status: 422, headers: { "Content-Type": "application/json" } },
      ),
    );

    await expect(upsertIncident(makeIncident().ticket)).rejects.toMatchObject({
      name: "ApiError",
      status: 422,
    });
  });

  it("calls draft-summary endpoint and returns deterministic source", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response(
        JSON.stringify({
          incident_id: "INC-001",
          source: "deterministic_fallback",
          draft: "BORRADOR EJECUTIVO INC-001",
          requires_human_review: true,
        }),
        { status: 200, headers: { "Content-Type": "application/json" } },
      ),
    );

    const res = await generateIncidentDraft("INC-001");
    expect(res.source).toBe("deterministic_fallback");
    expect(res.draft).toContain("INC-001");
    expect(res.requires_human_review).toBe(true);
  });
});

describe("incidentMetrics", () => {
  it("computes deterministic KPIs", () => {
    const overdue = makeIncident({
      deadlines: [
        {
          clock_id: "NIS2-24H",
          regime: "NIS2",
          obligation_name: "24h",
          applies: true,
          applicability_reason: "R-INC-01",
          trigger_event: "Constancia",
          remaining_hours: -2.0,
          status: "overdue",
          requires_human_validation: true,
        },
      ],
    });
    const pending = makeIncident({
      risk_breakdown: {
        ...makeIncident().risk_breakdown,
        risk_level: "medium",
        total_score: 2.1,
      },
      deadlines: [
        {
          clock_id: "RGPD-72H",
          regime: "RGPD",
          obligation_name: "72h",
          applies: true,
          applicability_reason: "R-INC-03",
          trigger_event: "Constancia",
          remaining_hours: null,
          status: "pending_awareness",
          requires_human_validation: true,
        },
      ],
    });

    expect(computeIncidentKpis([overdue, pending])).toEqual({
      totalTickets: 2,
      urgentOrOverdueClocks: 1,
      highOrVeryHighRisk: 1,
      pendingAwarenessCount: 1,
    });
  });

  it("sorts incidents by urgency and formats remaining hours", () => {
    const makeClock = (
      status: RegulatoryDeadline["status"],
      remaining_hours: number | null,
    ): RegulatoryDeadline => ({
      clock_id: "RGPD-72H",
      regime: "RGPD",
      obligation_name: "72h",
      applies: status !== "not_applicable",
      applicability_reason: "R-INC-03",
      trigger_event: "Constancia",
      remaining_hours,
      status,
      requires_human_validation: true,
    });

    const incPending = makeIncident({
      ticket: { ...makeIncident().ticket, incident_id: "PENDING" },
      deadlines: [makeClock("pending_awareness", null)],
    });
    const incActive = makeIncident({
      ticket: { ...makeIncident().ticket, incident_id: "ACTIVE" },
      deadlines: [makeClock("active", 14.5)],
    });
    const incDueSoon = makeIncident({
      ticket: { ...makeIncident().ticket, incident_id: "SOON" },
      deadlines: [makeClock("due_soon", 3.0)],
    });
    const incOverdue = makeIncident({
      ticket: { ...makeIncident().ticket, incident_id: "OVERDUE" },
      deadlines: [makeClock("overdue", -2.0)],
    });

    const sorted = sortIncidentsByUrgency([incPending, incActive, incDueSoon, incOverdue]);
    expect(sorted.map((item) => item.ticket.incident_id)).toEqual([
      "OVERDUE",
      "SOON",
      "ACTIVE",
      "PENDING",
    ]);

    expect(formatRemainingHours(makeClock("active", 14.5))).toBe("+14.5h");
    expect(formatRemainingHours(makeClock("overdue", -2.0))).toBe("-2.0h vencido");
    expect(formatRemainingHours(makeClock("pending_awareness", null))).toBe("Pendiente constancia");
  });
});
