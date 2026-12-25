import { afterEach, describe, expect, it, vi } from "vitest";

import {
  activateWorkspace,
  createWorkspace,
  listWorkspaces,
  restoreWorkspaceBackup,
  shutdownLocalServer,
} from "./workspacesClient";

describe("workspacesClient", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("lists workspaces from /api/v1/workspaces", async () => {
    const fetchSpy = vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response(
        JSON.stringify({
          active_workspace: "demo",
          workspaces: [
            {
              name: "demo",
              is_demo: true,
              is_active: true,
              size_bytes: 12288,
              updated_at_utc: "2026-12-24T19:00:00Z",
            },
          ],
        }),
        { status: 200, headers: { "Content-Type": "application/json" } },
      ),
    );

    const res = await listWorkspaces();
    expect(res.active_workspace).toBe("demo");
    expect(res.workspaces).toHaveLength(1);
    expect(fetchSpy).toHaveBeenCalledWith("http://127.0.0.1:8000/api/v1/workspaces");
  });

  it("surfaces ApiError 409 when creating a duplicate workspace", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response(JSON.stringify({ detail: "El workspace 'cliente-a' ya existe." }), {
        status: 409,
        headers: { "Content-Type": "application/json" },
      }),
    );

    await expect(createWorkspace("cliente-a")).rejects.toMatchObject({
      name: "ApiError",
      status: 409,
    });
  });

  it("sends selected template when creating a workspace", async () => {
    const fetchSpy = vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response(
        JSON.stringify({
          name: "pyme-es",
          is_demo: false,
          is_active: false,
          size_bytes: 16384,
          updated_at_utc: "2026-12-25T12:00:00Z",
          template: "spain_sme_baseline",
          seeded_counts: { rat_activities: 6, vendors: 2 },
        }),
        { status: 201, headers: { "Content-Type": "application/json" } },
      ),
    );

    const res = await createWorkspace("pyme-es", "spain_sme_baseline");
    expect(res.template).toBe("spain_sme_baseline");
    expect(fetchSpy).toHaveBeenCalledWith(
      "http://127.0.0.1:8000/api/v1/workspaces",
      expect.objectContaining({
        method: "POST",
        body: JSON.stringify({ name: "pyme-es", template: "spain_sme_baseline" }),
      }),
    );
  });

  it("activates a workspace via POST /activate", async () => {
    const fetchSpy = vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response(
        JSON.stringify({ active_workspace: "cliente-a", workspaces: [] }),
        { status: 200, headers: { "Content-Type": "application/json" } },
      ),
    );

    const res = await activateWorkspace("cliente-a");
    expect(res.active_workspace).toBe("cliente-a");
    expect(fetchSpy).toHaveBeenCalledWith(
      "http://127.0.0.1:8000/api/v1/workspaces/cliente-a/activate",
      expect.objectContaining({ method: "POST" }),
    );
  });

  it("uploads multipart backup file to /restore", async () => {
    const fetchSpy = vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response(
        JSON.stringify({
          status: "restored",
          workspace: {
            name: "cliente-a",
            is_demo: false,
            is_active: true,
            size_bytes: 16384,
            updated_at_utc: "2026-12-24T19:05:00Z",
          },
        }),
        { status: 200, headers: { "Content-Type": "application/json" } },
      ),
    );

    const file = new File(["SQLite format 3\0"], "backup.db", { type: "application/x-sqlite3" });
    const res = await restoreWorkspaceBackup("cliente-a", file);
    expect(res.status).toBe("restored");
    const [url, init] = fetchSpy.mock.calls[0];
    expect(url).toBe("http://127.0.0.1:8000/api/v1/workspaces/cliente-a/restore");
    expect(init?.method).toBe("POST");
    expect(init?.body).toBeInstanceOf(FormData);
  });

  it("posts shutdown request to /api/v1/system/shutdown", async () => {
    const fetchSpy = vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response(JSON.stringify({ status: "shutting_down" }), {
        status: 200,
        headers: { "Content-Type": "application/json" },
      }),
    );

    const res = await shutdownLocalServer();
    expect(res.status).toBe("shutting_down");
    expect(fetchSpy).toHaveBeenCalledWith(
      "http://127.0.0.1:8000/api/v1/system/shutdown",
      expect.objectContaining({ method: "POST" }),
    );
  });
});
