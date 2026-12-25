import { renderToStaticMarkup } from "react-dom/server";
import { afterEach, describe, expect, it, vi } from "vitest";

import {
  createCapaAction,
  fetchCapaActions,
  fetchSuggestedCapaActions,
  updateCapaAction,
} from "./capaClient";
import { fetchLedgerEvents, verifyLedgerChain } from "./ledgerClient";
import { AuditLedgerPanel } from "../components/AuditLedgerPanel";
import { CapaPanel } from "../components/CapaPanel";
import { NAV_SECTIONS } from "../utils/navigation";

describe("v6.2.0 ledger & CAPA clients", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("includes capa and ledger views inside the 5 sidebar sections", () => {
    expect(NAV_SECTIONS).toHaveLength(5);
    const ids = NAV_SECTIONS.flatMap((s) => s.items.map((i) => i.id));
    expect(ids).toContain("capa");
    expect(ids).toContain("ledger");
    expect(ids).toContain("audit");
  });

  it("calls ledger events and verify endpoints", async () => {
    const fetchMock = vi.spyOn(globalThis, "fetch").mockImplementation(async (input) => {
      const url = String(input);
      if (url.includes("/api/v1/ledger/verify")) {
        return new Response(
          JSON.stringify({
            data: {
              status: "valid",
              total_events: 2,
              first_broken_seq_id: null,
              broken_reason: null,
              head_hash: "abcdef1234567890",
              rules_version: "1.0.0",
              verified_at_utc: "2026-12-25T12:00:00Z",
              requires_human_review: true,
            },
          }),
          { status: 200 },
        );
      }
      return new Response(
        JSON.stringify({
          data: {
            total: 1,
            limit: 50,
            offset: 0,
            head_hash: "abcdef1234567890",
            status: "valid",
            events: [
              {
                seq_id: 1,
                event_id: "ev-1",
                occurred_at_utc: "2026-12-25T12:00:00Z",
                actor: "dpo",
                module: "capa",
                action: "capa.created",
                entity_id: "CAPA-001",
                payload_summary_json: "{}",
                prev_hash: "GENESIS",
                event_hash: "abcdef1234567890",
              },
            ],
          },
        }),
        { status: 200 },
      );
    });

    const events = await fetchLedgerEvents({ module: "capa", limit: 50 });
    expect(events.total).toBe(1);
    expect(events.events[0].entity_id).toBe("CAPA-001");

    const verification = await verifyLedgerChain();
    expect(verification.status).toBe("valid");
    expect(fetchMock).toHaveBeenCalledTimes(2);
  });

  it("calls CAPA list, suggested, create and update endpoints", async () => {
    const sample = {
      capa_id: "CAPA-001",
      title: "Regularizar DPA",
      description: "",
      source_module: "vendors",
      source_entity_id: "VND-003",
      severity: "critical",
      status: "open",
      owner_role: "Legal",
      due_date_utc: null,
      evidence_note: "",
      created_at_utc: "2026-12-25T12:00:00Z",
      updated_at_utc: "2026-12-25T12:00:00Z",
      closed_at_utc: null,
    };

    const fetchMock = vi.spyOn(globalThis, "fetch").mockImplementation(async (_input, init) => {
      const method = init?.method ?? "GET";
      const url = String(_input);
      if (url.includes("/suggested")) {
        return new Response(JSON.stringify({ data: [] }), { status: 200 });
      }
      if (method === "GET") {
        return new Response(JSON.stringify({ data: [sample] }), { status: 200 });
      }
      return new Response(JSON.stringify({ data: { ...sample, status: "verified_closed" } }), {
        status: 200,
      });
    });

    const list = await fetchCapaActions();
    expect(list).toHaveLength(1);
    const sug = await fetchSuggestedCapaActions();
    expect(sug).toHaveLength(0);
    const created = await createCapaAction({
      title: "Regularizar DPA",
      source_module: "vendors",
      source_entity_id: "VND-003",
      severity: "critical",
      owner_role: "Legal",
    });
    expect(created.capa_id).toBe("CAPA-001");
    const updated = await updateCapaAction("CAPA-001", { status: "verified_closed" });
    expect(updated.status).toBe("verified_closed");
    expect(fetchMock).toHaveBeenCalledTimes(4);
  });

  it("renders CapaPanel and AuditLedgerPanel cleanly with SSR", () => {
    const capaHtml = renderToStaticMarkup(
      <CapaPanel
        actions={[
          {
            capa_id: "CAPA-001",
            title: "Regularizar DPA cloud",
            description: "",
            source_module: "vendors",
            source_entity_id: "VND-003",
            severity: "critical",
            status: "open",
            owner_role: "Legal",
            due_date_utc: "2026-12-31T00:00:00Z",
            evidence_note: "",
            created_at_utc: "2026-12-25T12:00:00Z",
            updated_at_utc: "2026-12-25T12:00:00Z",
            closed_at_utc: null,
          },
        ]}
        suggestions={[]}
        loading={false}
        onCreateFromSuggestion={async () => {}}
        onQuickStatus={async () => {}}
        onEdit={() => {}}
      />,
    );
    expect(capaHtml).toContain("CAPA-001");
    expect(capaHtml).toContain("Regularizar DPA cloud");

    const ledgerHtml = renderToStaticMarkup(
      <AuditLedgerPanel
        events={[
          {
            seq_id: 1,
            event_id: "ev-1",
            occurred_at_utc: "2026-12-25T12:00:00Z",
            actor: "dpo",
            module: "capa",
            action: "capa.created",
            entity_id: "CAPA-001",
            payload_summary_json: "{}",
            prev_hash: "GENESIS",
            event_hash: "1234567890abcdef1234567890abcdef",
          },
        ]}
        total={1}
        verification={{
          status: "valid",
          total_events: 1,
          first_broken_seq_id: null,
          broken_reason: null,
          head_hash: "1234567890abcdef1234567890abcdef",
          rules_version: "1.0.0",
          verified_at_utc: "2026-12-25T12:00:00Z",
          requires_human_review: true,
        }}
        loading={false}
        verifying={false}
        moduleFilter=""
        query=""
        onModuleFilterChange={() => {}}
        onQueryChange={() => {}}
        onVerify={async () => {}}
      />,
    );
    expect(ledgerHtml).toContain("Cadena íntegra");
    expect(ledgerHtml).toContain("CAPA-001");
  });
});
