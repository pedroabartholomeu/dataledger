import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";

import { AnimatedNumber } from "../components/AnimatedNumber";
import { AuthLockScreen } from "../components/AuthLockScreen";
import { CommandPalette } from "../components/CommandPalette";
import { EmptyState } from "../components/EmptyState";
import { LegalArticleTag } from "../components/LegalArticleTag";
import { ViewSkeleton } from "../components/Skeleton";
import { ToastContainer } from "../components/ToastContainer";
import { TopBar } from "../components/TopBar";
import { lookupLegalArticle } from "../data/legalArticles";

describe("DataLedger v7.1.0 polish, legal tooltips & local lock", () => {
  it("looks up official legal article titles across RGPD, LOPDGDD, NIS2, ENS and EU AI Act", () => {
    expect(lookupLegalArticle("Art. 30", "RGPD")).toContain("Registro de las actividades");
    expect(lookupLegalArticle("Art. 32", "LOPDGDD")).toContain("Bloqueo de los datos");
    expect(lookupLegalArticle("Art. 21.2", "NIS2")).toContain("gestión de riesgos");
    expect(lookupLegalArticle("Art. 50", "EU_AI_ACT")).toContain("transparencia");
    expect(lookupLegalArticle("op.ext.1", "ENS")).toContain("terceros");
  });

  it("renders LegalArticleTag with tooltip text, AnimatedNumber, Skeleton, EmptyState and ToastContainer", () => {
    const tagHtml = renderToStaticMarkup(
      <LegalArticleTag framework="RGPD" reference="Art. 30" label="RGPD Art. 30" />
    );
    expect(tagHtml).toContain("RGPD Art. 30");
    expect(tagHtml).toContain("Registro de las actividades");

    const numHtml = renderToStaticMarkup(
      <AnimatedNumber value={180000} format={(v) => `${Math.round(v)} EUR`} />
    );
    expect(numHtml).toContain("180000 EUR");

    const skelHtml = renderToStaticMarkup(<ViewSkeleton />);
    expect(skelHtml).toContain("animate-pulse");

    const emptyHtml = renderToStaticMarkup(
      <EmptyState title="Sin datos" description="Empieza creando un registro." actionLabel="Crear" onAction={() => {}} />
    );
    expect(emptyHtml).toContain("Sin datos");

    const toastHtml = renderToStaticMarkup(
      <ToastContainer
        toasts={[{ id: "t1", message: "CAPA creada", actionLabel: "Ir", onAction: () => {} }]}
        onDismiss={() => {}}
      />
    );
    expect(toastHtml).toContain("CAPA creada");
  });

  it("renders AuthLockScreen in setup and unlock modes", () => {
    const setupHtml = renderToStaticMarkup(
      <AuthLockScreen
        configured={false}
        theme="light"
        timeoutMinutes={30}
        onToggleTheme={() => {}}
        onUnlocked={() => {}}
      />
    );
    expect(setupHtml).toContain("Contraseña");
    expect(setupHtml).toContain("Llave local");

    const unlockHtml = renderToStaticMarkup(
      <AuthLockScreen
        configured={true}
        theme="dark"
        timeoutMinutes={30}
        onToggleTheme={() => {}}
        onUnlocked={() => {}}
      />
    );
    expect(unlockHtml).toContain("Desbloquear sesión");
  });

  it("renders ENTORNO DEMO badge and lock/search controls in TopBar and CommandPalette", () => {
    const topBarHtml = renderToStaticMarkup(
      <TopBar
        activeView="pulse"
        health={null}
        connected={true}
        theme="light"
        exportingFormat={null}
        activeWorkspace="demo"
        workspaces={[]}
        onSwitchWorkspace={async () => {}}
        onCreateWorkspace={async () => {}}
        onDownloadWorkspaceBackup={async () => {}}
        onRestoreWorkspaceBackup={async () => {}}
        onShutdownServer={async () => {}}
        onToggleTheme={() => {}}
        onCreateNew={() => {}}
        onCreateIncident={() => {}}
        onCreateDsar={() => {}}
        onCreateVendor={() => {}}
        onCreateCapa={() => {}}
        onCreateTraining={() => {}}
        onOpenPrivacyGate={() => {}}
        onOpenCommandPalette={() => {}}
        onLockSession={() => {}}
        onDownloadDossier={() => {}}
        downloadingDossier={false}
        onExport={() => {}}
      />
    );
    expect(topBarHtml).toContain("ENTORNO DEMO");
    expect(topBarHtml).toContain("Bloquear sesión");
    expect(topBarHtml).toContain("Ctrl+K");

    const palHtml = renderToStaticMarkup(
      <CommandPalette
        open={true}
        records={[{ id: "RAT-001", label: "Historiales", meta: "RAT", view: "rat" }]}
        actions={[{ id: "a1", label: "Nuevo RAT", onRun: () => {} }]}
        onClose={() => {}}
        onNavigate={() => {}}
      />
    );
    expect(palHtml).toContain("RAT-001");
    expect(palHtml).toContain("Nuevo RAT");
  });
});
