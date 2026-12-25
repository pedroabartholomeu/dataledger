import { afterEach, describe, expect, it, vi } from "vitest";

import {
  addVendorEvent,
  downloadVendorsExport,
  listVendors,
  upsertVendor,
} from "./vendorsClient";
import { computeVendorKpis, sortVendorsByRisk } from "../utils/vendorMetrics";
import type { EvaluatedVendor } from "../types/vendors";

function makeVendor(overrides: Partial<EvaluatedVendor> = {}): EvaluatedVendor {
  return {
    vendor: {
      id: "VND-001",
      name: "CloudSalud EU S.L.",
      service_category: "Cloud Sanitaria",
      country: "IE",
      processing_locations: ["IE", "ES"],
      linked_rat_ids: ["RAT-001"],
      dpa_status: "signed",
      dpa_signed_at: "2026-02-10",
      dpa_review_cycle_months: 12,
      last_assessed_at: "2026-08-20",
      subprocessors: [],
      art28_clauses_checklist: {
        documented_instructions: true,
        confidentiality_commitment: true,
        security_art32: true,
        subprocessor_authorization: true,
        dsar_and_breach_assistance: true,
        breach_notification_hours: 24,
        deletion_or_return_on_exit: true,
        audit_rights: true,
      },
      international_transfer: false,
      transfer_safeguard: null,
      transfer_documentation_ref: null,
      criticality: "high",
      rules_version: "1.0.0",
    },
    signals_count: 0,
    signals: [],
    ...overrides,
  };
}

describe("vendorsClient", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("lists vendors from /api/v1/vendors/processors", async () => {
    const fetchSpy = vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response(
        JSON.stringify({
          module: "vendors",
          rules_version: "1.0.0",
          data: [makeVendor()],
        }),
        { status: 200, headers: { "Content-Type": "application/json" } },
      ),
    );

    const res = await listVendors();
    expect(res.data).toHaveLength(1);
    expect(fetchSpy).toHaveBeenCalledWith("http://127.0.0.1:8000/api/v1/vendors/processors");
  });

  it("surfaces ApiError 422 on invalid vendor payload", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response(
        JSON.stringify({ detail: [{ loc: ["body"], msg: "last_assessed_at no puede ser futura" }] }),
        { status: 422, headers: { "Content-Type": "application/json" } },
      ),
    );

    await expect(upsertVendor(makeVendor().vendor, false)).rejects.toMatchObject({
      name: "ApiError",
      status: 422,
    });
  });

  it("records append-only event via POST /events", async () => {
    const fetchSpy = vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response(JSON.stringify({ status: "recorded", event: {} }), {
        status: 201,
        headers: { "Content-Type": "application/json" },
      }),
    );

    await addVendorEvent("VND-001", {
      event_id: "EV-1",
      vendor_id: "VND-001",
      actor: "DPO Interno",
      event_type: "review",
      notes: "Revisión anual completada sin incidencias.",
    });
    expect(fetchSpy).toHaveBeenCalledWith(
      "http://127.0.0.1:8000/api/v1/vendors/processors/VND-001/events",
      expect.objectContaining({ method: "POST" }),
    );
  });

  it("downloads vendors registry as PDF", async () => {
    const click = vi.fn();
    const anchor = { href: "", download: "", click, remove: vi.fn() };
    vi.stubGlobal("window", {
      URL: { createObjectURL: vi.fn(() => "blob:vnd"), revokeObjectURL: vi.fn() },
    });
    vi.stubGlobal("document", {
      createElement: vi.fn(() => anchor),
      body: { appendChild: vi.fn() },
    });
    const fetchSpy = vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response(new Blob(["%PDF-1.4"], { type: "application/pdf" }), { status: 200 }),
    );
    try {
      await downloadVendorsExport("pdf");
      expect(fetchSpy).toHaveBeenCalledWith("http://127.0.0.1:8000/api/v1/vendors/export?format=pdf");
      expect(anchor.download).toBe("encargados_art28.pdf");
      expect(click).toHaveBeenCalledOnce();
    } finally {
      vi.unstubAllGlobals();
    }
  });
});

describe("vendorMetrics", () => {
  it("computes deterministic KPIs and sorts by risk", () => {
    const okVendor = makeVendor({
      vendor: { ...makeVendor().vendor, id: "VND-OK" },
    });
    const critVendor = makeVendor({
      vendor: {
        ...makeVendor().vendor,
        id: "VND-CRIT",
        dpa_status: "missing",
        international_transfer: true,
        linked_rat_ids: ["RAT-001", "RAT-003"],
      },
      signals_count: 2,
      signals: [
        {
          vendor_id: "VND-CRIT",
          rule_triggered: "R-VND-01",
          severity: "critical",
          legal_ref: "Art. 28.3 RGPD",
          explanation: "Sin DPA",
          affected_rat_ids: ["RAT-001"],
          requires_human_review: true,
        },
        {
          vendor_id: "VND-CRIT",
          rule_triggered: "R-VND-03",
          severity: "high",
          legal_ref: "Arts. 44-49 RGPD",
          explanation: "Sin TIA",
          affected_rat_ids: ["RAT-003"],
          requires_human_review: true,
        },
      ],
    });

    const kpis = computeVendorKpis([okVendor, critVendor]);
    expect(kpis.total).toBe(2);
    expect(kpis.dpaGaps).toBe(1);
    expect(kpis.internationalTransfers).toBe(1);
    expect(kpis.impactedRatCount).toBe(2);

    const sorted = sortVendorsByRisk([okVendor, critVendor]);
    expect(sorted.map((item) => item.vendor.id)).toEqual(["VND-CRIT", "VND-OK"]);
  });
});
