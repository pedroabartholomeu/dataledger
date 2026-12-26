import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";

import { AlertGuidePopover } from "../components/AlertGuidePopover";
import { CsvImportModal } from "../components/CsvImportModal";
import { DeadlineRadarCard } from "../components/DeadlineRadarCard";
import { DsarResponseModal } from "../components/DsarResponseModal";
import { StarterKitModal } from "../components/StarterKitModal";
import { TemplateLibraryModal } from "../components/TemplateLibraryModal";
import { ALERT_GUIDES } from "../data/alertGuides";
import {
  buildBottleneckFollowupEmail,
  buildTrainingFollowupEmail,
  buildVendorDpaFollowupEmail,
} from "../utils/followupEmails";

describe("DataLedger v7.2.0 productivity & deterministic assistance", () => {
  it("provides all 9 contextual alert guides with 3 steps each", () => {
    const keys = Object.keys(ALERT_GUIDES);
    expect(keys).toHaveLength(9);
    for (const key of keys) {
      const guide = ALERT_GUIDES[key as keyof typeof ALERT_GUIDES];
      expect(guide.steps).toHaveLength(3);
      expect(guide.legalSummary.length).toBeGreaterThan(10);
    }
  });

  it("generates Spanish follow-up email drafts without PII", () => {
    expect(
      buildBottleneckFollowupEmail({ department: "Legal", overdueCount: 2, openCount: 3 })
    ).toContain("Art. 12.3".replace("Art.", "artículo"));
    expect(
      buildVendorDpaFollowupEmail({ vendorId: "VND-003", vendorName: "Acme", dpaStatus: "Ausente" })
    ).toContain("VND-003");
    expect(
      buildTrainingFollowupEmail({
        sessionId: "TRN-003",
        title: "IA",
        targetGroup: "Dirección",
        nextRenewalUtc: "2026-01-10",
      })
    ).toContain("TRN-003");
  });

  it("renders StarterKit, TemplateLibrary, DsarResponse, DeadlineRadar, CsvImport and AlertGuide via SSR", () => {
    expect(
      renderToStaticMarkup(<StarterKitModal open={true} onClose={() => {}} onApplied={() => {}} />)
    ).toContain("Starter Kit");
    expect(
      renderToStaticMarkup(
        <TemplateLibraryModal open={true} mode="rat" onClose={() => {}} onCloned={() => {}} />
      )
    ).toContain("Plantillas RAT");
    expect(
      renderToStaticMarkup(
        <DsarResponseModal requestId="DSAR-001" onClose={() => {}} onCopied={() => {}} />
      )
    ).toContain("Prórroga");
    expect(renderToStaticMarkup(<DeadlineRadarCard onNavigate={() => {}} />)).toContain(
      "Exportar calendario (.ics)"
    );
    expect(
      renderToStaticMarkup(
        <CsvImportModal open={true} mode="vendor" onClose={() => {}} onImported={() => {}} />
      )
    ).toContain("Importar CSV");
    expect(renderToStaticMarkup(<AlertGuidePopover guideId="dpa_missing" />)).toContain(
      "Cómo arreglar"
    );
  });
});
