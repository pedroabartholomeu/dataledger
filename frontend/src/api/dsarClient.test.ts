import { afterEach, describe, expect, it, vi } from "vitest";

import {
  downloadAnalyticsExport,
  generateDsarDraft,
  getPrivacyOpsAnalytics,
  upsertDsarRequest,
} from "./dsarClient";
import { formatDaysRemaining, sortDsarByUrgency } from "../utils/dsarMetrics";
import type { EvaluatedDSAR } from "../types/dsar";

function makeDsar(overrides: Partial<EvaluatedDSAR> = {}): EvaluatedDSAR {
  return {
    request: {
      request_id: "DSAR-001",
      requester_ref: "TIT-2026-0041",
      right_type: "access",
      department_assigned: "Atención al Cliente",
      channel: "web_form",
      received_at: "2026-12-10",
      identity_status: "verified",
      identity_verified_at: "2026-12-11",
      status: "in_progress",
      extended: false,
      extension_notified_at: null,
      extension_reason: null,
      responded_at: null,
      refusal_basis: null,
      linked_rat_ids: ["RAT-001"],
      lodge_lock_art32_lopdgdd: false,
      summary_note: "Solicitud de acceso a copia de datos.",
      rules_version: "1.0.0",
    },
    evaluation: {
      base_due_date: "2027-01-10",
      effective_due_date: "2027-01-10",
      days_elapsed: 14,
      days_remaining: 17,
      sla_status: "on_track",
      extension_valid: null,
      legal_basis_note: "Art. 12.3 RGPD: plazo general de 1 mes.",
    },
    alerts: [],
    ...overrides,
  };
}

describe("dsarClient", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("posts DSAR request to /api/v1/dsar/requests and surfaces ApiError 422", async () => {
    const fetchSpy = vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response(
        JSON.stringify({
          detail: [{ loc: ["body"], msg: "responded_at no puede ser anterior a received_at" }],
        }),
        { status: 422, headers: { "Content-Type": "application/json" } },
      ),
    );

    const req = makeDsar().request;
    await expect(upsertDsarRequest(req)).rejects.toMatchObject({
      name: "ApiError",
      status: 422,
    });
    expect(fetchSpy).toHaveBeenCalledWith(
      "http://127.0.0.1:8000/api/v1/dsar/requests",
      expect.objectContaining({ method: "POST" }),
    );
  });

  it("loads executive analytics from /api/v1/dsar/analytics", async () => {
    const fetchSpy = vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response(
        JSON.stringify({
          module: "dsar_ops",
          rules_version: "1.0.0",
          generated_at_utc: "2026-12-24T12:00:00Z",
          data: {
            generated_on: "2026-12-24",
            rat_total_activities: 3,
            rat_critical_findings: 1,
            rat_validated_pct: 66.7,
            shadow_total_scans: 2,
            shadow_critical_findings: 1,
            shadow_pending_dispositions: 1,
            incidents_total_tickets: 3,
            incidents_urgent_clocks: 2,
            incidents_high_risk: 1,
            dsar_total_requests: 4,
            dsar_open_requests: 3,
            dsar_overdue_count: 1,
            dsar_sla_compliance_pct: 75.0,
            dsar_avg_resolution_days: 12.0,
            dsar_extension_rate_pct: 25.0,
            department_bottlenecks: [],
          },
        }),
        { status: 200, headers: { "Content-Type": "application/json" } },
      ),
    );

    const res = await getPrivacyOpsAnalytics();
    expect(res.data.dsar_total_requests).toBe(4);
    expect(res.data.rat_total_activities).toBe(3);
    expect(fetchSpy).toHaveBeenCalledWith("http://127.0.0.1:8000/api/v1/dsar/analytics");
  });

  it("calls draft-response endpoint and returns deterministic fallback", async () => {
    const fetchSpy = vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response(
        JSON.stringify({
          request_id: "DSAR-001",
          source: "deterministic_fallback",
          draft: "BORRADOR CONTESTACION DSAR-001",
          requires_human_review: true,
        }),
        { status: 200, headers: { "Content-Type": "application/json" } },
      ),
    );

    const res = await generateDsarDraft("DSAR-001");
    expect(res.source).toBe("deterministic_fallback");
    expect(res.draft).toContain("DSAR-001");
    expect(fetchSpy).toHaveBeenCalledWith(
      "http://127.0.0.1:8000/api/v1/dsar/requests/DSAR-001/draft-response",
      expect.objectContaining({ method: "POST" }),
    );
  });

  it("downloads executive analytics as PDF", async () => {
    const click = vi.fn();
    const anchor = { href: "", download: "", click, remove: vi.fn() };
    vi.stubGlobal("window", {
      URL: { createObjectURL: vi.fn(() => "blob:an"), revokeObjectURL: vi.fn() },
    });
    vi.stubGlobal("document", {
      createElement: vi.fn(() => anchor),
      body: { appendChild: vi.fn() },
    });
    const fetchSpy = vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response(new Blob(["%PDF-1.4"], { type: "application/pdf" }), { status: 200 }),
    );
    try {
      await downloadAnalyticsExport("pdf");
      expect(fetchSpy).toHaveBeenCalledWith(
        "http://127.0.0.1:8000/api/v1/dsar/analytics/export?format=pdf",
      );
      expect(anchor.download).toBe("privacy_ops_analytics.pdf");
      expect(click).toHaveBeenCalledOnce();
    } finally {
      vi.unstubAllGlobals();
    }
  });
});

describe("dsarMetrics", () => {
  it("sorts DSAR requests by urgency overdue > due_soon > breached > on_track > met", () => {
    const items = [
      makeDsar({
        request: { ...makeDsar().request, request_id: "MET" },
        evaluation: { ...makeDsar().evaluation, sla_status: "met", days_remaining: null },
      }),
      makeDsar({
        request: { ...makeDsar().request, request_id: "ON_TRACK" },
        evaluation: { ...makeDsar().evaluation, sla_status: "on_track", days_remaining: 15 },
      }),
      makeDsar({
        request: { ...makeDsar().request, request_id: "BREACHED" },
        evaluation: { ...makeDsar().evaluation, sla_status: "breached", days_remaining: null },
      }),
      makeDsar({
        request: { ...makeDsar().request, request_id: "DUE_SOON" },
        evaluation: { ...makeDsar().evaluation, sla_status: "due_soon", days_remaining: 4 },
      }),
      makeDsar({
        request: { ...makeDsar().request, request_id: "OVERDUE" },
        evaluation: { ...makeDsar().evaluation, sla_status: "overdue", days_remaining: -5 },
      }),
    ];

    const sorted = sortDsarByUrgency(items);
    expect(sorted.map((i) => i.request.request_id)).toEqual([
      "OVERDUE",
      "DUE_SOON",
      "BREACHED",
      "ON_TRACK",
      "MET",
    ]);
  });

  it("formats remaining days accurately", () => {
    expect(formatDaysRemaining(makeDsar().evaluation)).toBe("+17d");
    expect(
      formatDaysRemaining({ ...makeDsar().evaluation, sla_status: "overdue", days_remaining: -5 }),
    ).toBe("-5d vencida");
    expect(
      formatDaysRemaining({ ...makeDsar().evaluation, sla_status: "met", days_remaining: null }),
    ).toBe("Cumplido");
    expect(
      formatDaysRemaining({ ...makeDsar().evaluation, sla_status: "breached", days_remaining: null }),
    ).toBe("Fuera de plazo");
  });
});
