export type AppViewId =
  | "pulse"
  | "opinions"
  | "privacy_gate"
  | "fine_estimator"
  | "crosswalk"
  | "rat"
  | "lineage"
  | "shadow"
  | "retention"
  | "vendors"
  | "dsar"
  | "incidents"
  | "capa"
  | "ledger"
  | "vault"
  | "training"
  | "audit"
  | "consultancy";

export const DEFAULT_VIEW: AppViewId = "pulse";
export const SIDEBAR_STORAGE_KEY = "dataledger-sidebar-collapsed";

export interface NavItemConfig {
  id: AppViewId;
  label: string;
  shortLabel: string;
  sectionLabel: string;
}

export interface NavSectionConfig {
  id: string;
  label: string;
  items: NavItemConfig[];
}

export const NAV_SECTIONS: NavSectionConfig[] = [
  {
    id: "governance",
    label: "Gobierno y Dirección",
    items: [
      {
        id: "pulse",
        label: "Pulso Ejecutivo",
        shortLabel: "Pulso",
        sectionLabel: "Gobierno y Dirección",
      },
      {
        id: "opinions",
        label: "Dictámenes DPO (Art. 39)",
        shortLabel: "Dictámenes",
        sectionLabel: "Gobierno y Dirección",
      },
      {
        id: "privacy_gate",
        label: "Privacy Gate (Art. 25)",
        shortLabel: "Privacy Gate",
        sectionLabel: "Gobierno y Dirección",
      },
      {
        id: "fine_estimator",
        label: "Simulador CEPD",
        shortLabel: "CEPD",
        sectionLabel: "Gobierno y Dirección",
      },
      {
        id: "crosswalk",
        label: "Matriz Multinormativa",
        shortLabel: "Crosswalk",
        sectionLabel: "Gobierno y Dirección",
      },
    ],
  },
  {
    id: "inventory",
    label: "Inventario y Flujos",
    items: [
      {
        id: "rat",
        label: "RAT Vivo (Art. 30)",
        shortLabel: "RAT Vivo",
        sectionLabel: "Inventario y Flujos",
      },
      {
        id: "lineage",
        label: "Mapa de Flujos",
        shortLabel: "Mapa",
        sectionLabel: "Inventario y Flujos",
      },
      {
        id: "shadow",
        label: "Shadow Data",
        shortLabel: "Shadow",
        sectionLabel: "Inventario y Flujos",
      },
      {
        id: "retention",
        label: "Retención y Bloqueo",
        shortLabel: "Retención",
        sectionLabel: "Inventario y Flujos",
      },
    ],
  },
  {
    id: "third_parties",
    label: "Terceros y Transferencias",
    items: [
      {
        id: "vendors",
        label: "Proveedores Art. 28",
        shortLabel: "Proveedores",
        sectionLabel: "Terceros y Transferencias",
      },
    ],
  },
  {
    id: "operations",
    label: "Operaciones y Derechos",
    items: [
      {
        id: "dsar",
        label: "DSAR / ARSOPOL",
        shortLabel: "DSAR",
        sectionLabel: "Operaciones y Derechos",
      },
      {
        id: "incidents",
        label: "SOC ↔ DPO",
        shortLabel: "SOC ↔ DPO",
        sectionLabel: "Operaciones y Derechos",
      },
      {
        id: "capa",
        label: "Planes de Acción (CAPA)",
        shortLabel: "CAPA",
        sectionLabel: "Operaciones y Derechos",
      },
    ],
  },
  {
    id: "audit",
    label: "Auditoría y Evidencias",
    items: [
      {
        id: "ledger",
        label: "Libro Mayor SHA-256",
        shortLabel: "Libro Mayor",
        sectionLabel: "Auditoría y Evidencias",
      },
      {
        id: "vault",
        label: "Bóveda de Evidencias",
        shortLabel: "Bóveda",
        sectionLabel: "Auditoría y Evidencias",
      },
      {
        id: "training",
        label: "Formación Art. 39",
        shortLabel: "Formación",
        sectionLabel: "Auditoría y Evidencias",
      },
      {
        id: "audit",
        label: "Dossier AEPD & Backups",
        shortLabel: "Dossier AEPD",
        sectionLabel: "Auditoría y Evidencias",
      },
    ],
  },
];

export function getViewMeta(viewId: AppViewId): NavItemConfig {
  if (viewId === "consultancy") {
    return {
      id: "consultancy",
      label: "Vista Multi-Empresa",
      shortLabel: "Multi-Empresa",
      sectionLabel: "Modo Consultoría",
    };
  }
  for (const section of NAV_SECTIONS) {
    for (const item of section.items) {
      if (item.id === viewId) {
        return item;
      }
    }
  }
  return NAV_SECTIONS[0].items[0];
}

export function readSidebarCollapsed(): boolean {
  if (typeof window === "undefined") {
    return false;
  }
  try {
    return window.localStorage.getItem(SIDEBAR_STORAGE_KEY) === "1";
  } catch {
    return false;
  }
}

export function writeSidebarCollapsed(collapsed: boolean): void {
  if (typeof window === "undefined") {
    return;
  }
  try {
    window.localStorage.setItem(SIDEBAR_STORAGE_KEY, collapsed ? "1" : "0");
  } catch {
    // Ignore storage quota or restricted environments
  }
}
