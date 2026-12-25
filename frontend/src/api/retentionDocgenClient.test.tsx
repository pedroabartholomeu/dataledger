import { renderToStaticMarkup } from "react-dom/server";
import { afterEach, describe, expect, it, vi } from "vitest";

import { fetchDpaDraft, fetchLayeredNotice } from "./docgenClient";
import { emitRetentionCertificate, listRetentionSchedules } from "./retentionClient";
import { LayeredNoticeSection } from "../components/LayeredNoticeSection";
import { RetentionPanel } from "../components/RetentionPanel";
import { VendorDpaDraftSection } from "../components/VendorDpaDraftSection";
import { NAV_SECTIONS } from "../utils/navigation";

describe("v6.4.0 retention & docgen clients", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("registers retention inside Inventory section of sidebar", () => {
    expect(NAV_SECTIONS).toHaveLength(5);
    const inv = NAV_SECTIONS.find((s) => s.id === "inventory");
    expect(inv?.items.map((i) => i.id)).toContain("retention");
  });

  it("calls retention and docgen API endpoints", async () => {
    const fetchMock = vi.spyOn(globalThis, "fetch").mockImplementation(async (input, init) => {
      const url = String(input);
      const method = init?.method ?? "GET";
      if (url.includes("/certificates") && method === "POST") {
        return new Response(
          JSON.stringify({ certificate: { cert_id: "RET-CERT-001" } }),
          { status: 201 },
        );
      }
      if (url.includes("/retention/schedules")) {
        return new Response(
          JSON.stringify({ data: [{ activity_id: "RAT-001", certificates_count: 0 }] }),
          { status: 200 },
        );
      }
      if (url.includes("/layered-notice")) {
        return new Response(
          JSON.stringify({ data: { activity_id: "RAT-001", layer_1: [], layer_2: [] } }),
          { status: 200 },
        );
      }
      return new Response(
        JSON.stringify({
          data: { vendor_id: "VND-001", clauses: [], annex_i_subprocessors: [] },
        }),
        { status: 200 },
      );
    });

    expect((await listRetentionSchedules())[0].activity_id).toBe("RAT-001");
    expect(
      (
        await emitRetentionCertificate("RAT-001", {
          cert_type: "block_art32",
          executed_by_role: "Legal",
          technical_method: "Aislamiento",
          scope_summary: "Alcance",
        })
      ).cert_id,
    ).toBe("RET-CERT-001");
    expect((await fetchLayeredNotice("RAT-001", true)).activity_id).toBe("RAT-001");
    expect((await fetchDpaDraft("VND-001", true)).vendor_id).toBe("VND-001");
    expect(fetchMock).toHaveBeenCalledTimes(4);
  });

  it("renders RetentionPanel, LayeredNoticeSection and VendorDpaDraftSection cleanly via SSR", () => {
    const retHtml = renderToStaticMarkup(
      <RetentionPanel
        items={[
          {
            activity_id: "RAT-001",
            activity_name: "Historiales",
            department: "Salud",
            retention_period: "5 años",
            schedule: {
              activity_id: "RAT-001",
              active_period_label: "Asistencia",
              next_block_review_utc: "2027-06-30",
              prescription_basis: "civil_5y",
              prescription_years: 5,
              scheduled_deletion_utc: "2032-06-30",
              lifecycle_state: "active",
              custodian_role: "Legal",
              notes: "",
              updated_at_utc: "2026-12-25T12:00:00Z",
            },
            evaluation: {
              alert_status: "on_track",
              rule_triggered: null,
              severity: "ok",
              days_to_milestone: 180,
              explanation: "OK",
              requires_human_review: true,
            },
            certificates_count: 0,
            latest_certificate: null,
          },
        ]}
        loading={false}
        onSaveSchedule={async () => {}}
        onEmitCertificate={async () => "RET-CERT-001"}
      />,
    );
    expect(retHtml).toContain("RAT-001");
    expect(retHtml).toContain("Bloqueados Art. 32");

    expect(
      renderToStaticMarkup(<LayeredNoticeSection activityId="RAT-001" />),
    ).toContain("Generando vista previa");
    expect(
      renderToStaticMarkup(<VendorDpaDraftSection vendorId="VND-001" />),
    ).toContain("Generando borrador DPA");
  });
});
