import { afterEach, describe, expect, it, vi } from "vitest";

import { recordDisposition, scanFile } from "./shadowClient";
import { buildRatDraftFromScan, computeShadowKpis } from "../utils/shadowMetrics";
import type { ShadowDataScanRecord } from "../types/shadow";

function makeScan(overrides: Partial<ShadowDataScanRecord> = {}): ShadowDataScanRecord {
  return {
    scan_id: "SHD-TEST01",
    scanned_at_utc: "2026-12-24T18:00:00+00:00",
    filename_sanitized: "encuesta_salud.csv",
    file_format: "csv",
    file_size_bytes: 2048,
    file_sha256: "a".repeat(64),
    department_declared: "Marketing",
    linked_rat_id: null,
    rows_sampled: 3,
    columns_analyzed: 4,
    rules_version: "1.0.0",
    column_findings: [
      {
        column_name: "diagnostico_cie10",
        sheet_name: "csv",
        detected_pii_types: ["health_indicator"],
        inferred_rat_category: "Salud",
        detection_method: "header_keyword",
        match_ratio: 0.0,
        sample_hits_count: 0,
        is_special_category_art9: true,
        confidence: "medium",
      },
      {
        column_name: "iban_cuenta",
        sheet_name: "csv",
        detected_pii_types: ["iban"],
        inferred_rat_category: "Financieros",
        detection_method: "both",
        match_ratio: 1.0,
        sample_hits_count: 3,
        is_special_category_art9: false,
        confidence: "high",
      },
      {
        column_name: "edad",
        sheet_name: "csv",
        detected_pii_types: ["minor_indicator"],
        inferred_rat_category: "Menores",
        detection_method: "both",
        match_ratio: 0.66,
        sample_hits_count: 2,
        is_special_category_art9: false,
        confidence: "high",
      },
    ],
    shadow_findings: [
      {
        finding_id: "SHD-TEST01-F001",
        scan_id: "SHD-TEST01",
        rule_triggered: "R-SHD-01",
        severity: "critical",
        column_name: "diagnostico_cie10",
        inferred_category: "Salud",
        legal_ref: "Art. 9 / Art. 30 RGPD",
        explanation: "Art. 9 sin cobertura RAT.",
        candidate_rat_ids: [],
        requires_human_review: true,
      },
    ],
    dpo_disposition: "pending",
    reviewed_by: null,
    review_note: null,
    ...overrides,
  };
}

describe("shadowClient", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("uploads FormData without overriding Content-Type header", async () => {
    const scanRecord = makeScan();
    const fetchMock = vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response(JSON.stringify(scanRecord), {
        status: 201,
        headers: { "Content-Type": "application/json" },
      }),
    );

    const file = new File(["email\na@b.es\n"], "prueba.csv", { type: "text/csv" });
    const result = await scanFile(file, {
      departmentDeclared: "Marketing",
      linkedRatId: "RAT-003",
    });

    expect(fetchMock).toHaveBeenCalledTimes(1);
    const [url, init] = fetchMock.mock.calls[0];
    expect(url).toBe("http://127.0.0.1:8000/api/v1/shadow-data/scan");
    expect(init?.method).toBe("POST");
    expect(init?.body).toBeInstanceOf(FormData);
    expect(init?.headers).toBeUndefined();
    const fd = init?.body as FormData;
    expect(fd.get("department_declared")).toBe("Marketing");
    expect(fd.get("linked_rat_id")).toBe("RAT-003");
    expect(result.scan_id).toBe("SHD-TEST01");
  });

  it("throws ApiError 415 for rejected file extensions", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response(JSON.stringify({ detail: "Formato no admitido (.xlsm)." }), {
        status: 415,
        headers: { "Content-Type": "application/json" },
      }),
    );

    const file = new File(["dummy"], "macro.xlsm", { type: "application/octet-stream" });
    await expect(scanFile(file)).rejects.toMatchObject({ name: "ApiError", status: 415 });
  });

  it("posts DPO disposition and surfaces 422 errors", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response(
        JSON.stringify({ detail: [{ loc: ["body", "review_note"], msg: "String too short" }] }),
        { status: 422, headers: { "Content-Type": "application/json" } },
      ),
    );

    await expect(
      recordDisposition("SHD-TEST01", {
        dpo_disposition: "confirmed_shadow_data",
        reviewed_by: "DPO",
        review_note: "corto",
      }),
    ).rejects.toMatchObject({
      name: "ApiError",
      status: 422,
      fieldErrors: { review_note: "String too short" },
    });
  });
});

describe("shadowMetrics", () => {
  it("computes deterministic KPIs across scans", () => {
    const scans = [
      makeScan({ scan_id: "S1", dpo_disposition: "pending" }),
      makeScan({
        scan_id: "S2",
        dpo_disposition: "mapped_to_rat",
        shadow_findings: [],
        column_findings: [],
      }),
    ];
    expect(computeShadowKpis(scans)).toEqual({
      totalScans: 2,
      criticalFindings: 1,
      pendingDispositions: 1,
      totalPiiColumns: 3,
    });
  });

  it("builds a pre-filled RAT draft from detected categories and risk flags", () => {
    const draft = buildRatDraftFromScan(makeScan());
    expect(draft.department).toBe("Marketing");
    expect(draft.has_special_categories).toBe(true);
    expect(draft.involves_financial_data).toBe(true);
    expect(draft.involves_minors).toBe(true);
    expect(draft.data_categories).toEqual(expect.arrayContaining(["Salud", "Financieros", "Menores"]));
    expect(draft.review_cycle_months).toBe(6);
    expect(draft.id).toMatch(/^RAT-/);
  });
});
