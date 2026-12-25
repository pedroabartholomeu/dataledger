import { renderToStaticMarkup } from "react-dom/server";
import { afterEach, describe, expect, it, vi } from "vitest";

import {
  createDpiaFull,
  createLia,
  getToms,
  getVendorSecurityPosture,
  listDpiaFull,
  listLia,
  saveToms,
  saveVendorSecurityPosture,
} from "./riskClient";
import { DpiaFullSection } from "../components/DpiaFullSection";
import { LiaAssessmentSection } from "../components/LiaAssessmentSection";
import { TomsControlsSection } from "../components/TomsControlsSection";
import { VendorSecuritySection } from "../components/VendorSecuritySection";

describe("v6.3.0 risk, LIA, TOMs & NIS2 clients", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("calls DPIA full, LIA, TOMs and vendor security endpoints", async () => {
    const fetchMock = vi.spyOn(globalThis, "fetch").mockImplementation(async (input, init) => {
      const url = String(input);
      const method = init?.method ?? "GET";
      if (url.includes("/dpia-full")) {
        return new Response(
          JSON.stringify(
            method === "POST"
              ? { assessment: { assessment_id: "DPIA-FULL-1" } }
              : { data: [{ assessment_id: "DPIA-FULL-1" }] },
          ),
          { status: 200 },
        );
      }
      if (url.includes("/lia")) {
        return new Response(
          JSON.stringify(
            method === "POST"
              ? { lia: { lia_id: "LIA-1" } }
              : { data: [{ lia_id: "LIA-1" }] },
          ),
          { status: 200 },
        );
      }
      if (url.includes("/toms")) {
        return new Response(
          JSON.stringify(
            method === "PUT"
              ? { toms: { activity_id: "RAT-001" }, signals: [] }
              : { data: { toms: null, signals: [] } },
          ),
          { status: 200 },
        );
      }
      return new Response(
        JSON.stringify(
          method === "PUT"
            ? { security_posture: { vendor_id: "VND-001" }, security_signals: [] }
            : { data: { security_posture: null, security_signals: [] } },
        ),
        { status: 200 },
      );
    });

    expect((await listDpiaFull("RAT-001"))[0].assessment_id).toBe("DPIA-FULL-1");
    expect(
      (
        await createDpiaFull("RAT-001", {
          purpose_necessity_justified: true,
          data_minimization_verified: true,
          retention_proportionate: true,
          subject_rights_mechanisms: true,
          confidentiality: { probability: 2, impact: 2 },
          integrity: { probability: 2, impact: 2 },
          rights_freedoms: { probability: 2, impact: 2 },
          mitigation_controls: [],
          consultation_notes: "",
        })
      ).assessment_id,
    ).toBe("DPIA-FULL-1");
    expect((await listLia("RAT-001"))[0].lia_id).toBe("LIA-1");
    expect(
      (
        await createLia("RAT-001", {
          legitimate_interest_specific_and_real: true,
          interest_description: "",
          strictly_necessary: true,
          less_intrusive_alternative_exists: false,
          reasonable_expectation_by_subject: true,
          involves_vulnerable_or_minors: false,
          involves_special_categories: false,
          clear_opt_out_mechanism: true,
          additional_safeguards_applied: false,
          safeguards_notes: "",
        })
      ).lia_id,
    ).toBe("LIA-1");
    expect((await getToms("RAT-001")).signals).toEqual([]);
    expect(
      (
        await saveToms("RAT-001", {
          encryption_at_rest: true,
          encryption_in_transit: true,
          mfa_enforced: true,
          least_privilege_rbac: true,
          immutable_backups: true,
          access_logging: true,
          restore_tested: true,
          pseudonymization: false,
          ens_category_reference: "medio",
          notes: "",
        })
      ).toms.activity_id,
    ).toBe("RAT-001");
    expect((await getVendorSecurityPosture("VND-001")).security_signals).toEqual([]);
    expect(
      (
        await saveVendorSecurityPosture("VND-001", {
          iso_27001_certified: true,
          ens_certified_level: "alto",
          soc2_type2_certified: false,
          cert_expiry_utc: "2028-01-01",
          supports_sso_mfa: true,
          pentest_last_12m: true,
          notes: "",
        })
      ).security_posture.vendor_id,
    ).toBe("VND-001");
    expect(fetchMock).toHaveBeenCalledTimes(8);
  });

  it("renders all 4 new risk and NIS2 sections cleanly via SSR", () => {
    const dpiaHtml = renderToStaticMarkup(
      <DpiaFullSection
        activityId="RAT-001"
        activityName="Historia Clínica"
        onUpdated={async () => {}}
      />,
    );
    expect(dpiaHtml).toContain("EIPD Completa");

    const liaHtml = renderToStaticMarkup(
      <LiaAssessmentSection
        activityId="RAT-003"
        activityName="Newsletter"
        usesLegitimateInterest={true}
        onUpdated={async () => {}}
      />,
    );
    expect(liaHtml).toContain("Test de Ponderación LIA");

    const tomsHtml = renderToStaticMarkup(
      <TomsControlsSection
        activityId="RAT-001"
        activityName="Historia Clínica"
        onUpdated={async () => {}}
      />,
    );
    expect(tomsHtml).toContain("Catálogo TOMs");

    const vndHtml = renderToStaticMarkup(
      <VendorSecuritySection
        vendorId="VND-003"
        vendorName="MailBlast LLC"
        onUpdated={async () => {}}
      />,
    );
    expect(vndHtml).toContain("NIS2");
  });
});
