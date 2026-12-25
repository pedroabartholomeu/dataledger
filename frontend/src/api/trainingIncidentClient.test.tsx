import { renderToStaticMarkup } from "react-dom/server";
import { afterEach, describe, expect, it, vi } from "vitest";

import {
  createTrainingSession,
  listTrainingSessions,
  updateTrainingSession,
} from "./trainingClient";
import { IncidentArt34Section } from "../components/IncidentArt34Section";
import { IncidentNotificationBlocksSection } from "../components/IncidentNotificationBlocksSection";
import { TrainingPanel } from "../components/TrainingPanel";
import { NAV_SECTIONS } from "../utils/navigation";

describe("v6.5.0 training & breach response", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("registers training inside Audit section of sidebar", () => {
    expect(NAV_SECTIONS).toHaveLength(5);
    const audit = NAV_SECTIONS.find((s) => s.id === "audit");
    expect(audit?.items.map((i) => i.id)).toContain("training");
  });

  it("calls training list, create and update endpoints", async () => {
    const sample = {
      session: {
        session_id: "TRN-001",
        title: "RGPD",
        target_group: "Toda la plantilla",
        regulatory_scope: "rgpd_lopdgdd",
        delivered_at_utc: "2026-09-15",
        renewal_period_months: 12,
        next_renewal_utc: "2027-09-15",
        attendee_count: 90,
        target_headcount: 100,
        completion_rate_pct: 90.0,
        evidence_reference: "LMS-1",
        notes: "",
        updated_at_utc: "2026-12-25T12:00:00Z",
      },
      evaluation: {
        status: "valid",
        low_completion_warning: false,
        triggered_rules: [],
        days_to_renewal: 264,
        explanation: "OK",
        requires_human_review: true,
      },
    };
    const fetchMock = vi.spyOn(globalThis, "fetch").mockImplementation(async (_input, init) => {
      const method = init?.method ?? "GET";
      return new Response(JSON.stringify({ data: method === "GET" ? [sample] : sample }), {
        status: method === "POST" ? 201 : 200,
      });
    });

    expect((await listTrainingSessions())[0].session.session_id).toBe("TRN-001");
    expect(
      (
        await createTrainingSession({
          title: "RGPD",
          target_group: "Toda la plantilla",
          regulatory_scope: "rgpd_lopdgdd",
          delivered_at_utc: "2026-09-15",
          renewal_period_months: 12,
          attendee_count: 90,
          target_headcount: 100,
        })
      ).session.session_id,
    ).toBe("TRN-001");
    expect(
      (await updateTrainingSession("TRN-001", { attendee_count: 95 })).session.session_id,
    ).toBe("TRN-001");
    expect(fetchMock).toHaveBeenCalledTimes(3);
  });

  it("renders TrainingPanel, IncidentArt34Section and IncidentNotificationBlocksSection via SSR", () => {
    const trnHtml = renderToStaticMarkup(
      <TrainingPanel
        items={[
          {
            session: {
              session_id: "TRN-001",
              title: "Fundamentos RGPD",
              target_group: "Toda la plantilla",
              regulatory_scope: "rgpd_lopdgdd",
              delivered_at_utc: "2026-09-15",
              renewal_period_months: 12,
              next_renewal_utc: "2027-09-15",
              attendee_count: 92,
              target_headcount: 100,
              completion_rate_pct: 92.0,
              evidence_reference: "LMS-2026",
              notes: "",
              updated_at_utc: "2026-12-25T12:00:00Z",
            },
            evaluation: {
              status: "valid",
              low_completion_warning: false,
              triggered_rules: [],
              days_to_renewal: 264,
              explanation: "OK",
              requires_human_review: true,
            },
          },
        ]}
        loading={false}
        onEdit={() => {}}
      />,
    );
    expect(trnHtml).toContain("TRN-001");
    expect(trnHtml).toContain("92.0%");

    expect(
      renderToStaticMarkup(<IncidentArt34Section incidentId="INC-001" onUpdated={async () => {}} />),
    ).toContain("Art. 34.3");
    expect(
      renderToStaticMarkup(<IncidentNotificationBlocksSection incidentId="INC-001" />),
    ).toContain("Cargando bloques");
  });
});
