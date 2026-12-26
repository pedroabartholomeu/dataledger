import {
  Archive,
  Buildings,
  ChartBar,
  ClockCounterClockwise,
  FileMagnifyingGlass,
  Fingerprint,
  FolderLock,
  Globe,
  GraduationCap,
  GridFour,
  ListChecks,
  Scales,
  SealCheck,
  ShieldCheck,
  ShieldPlus,
  SidebarSimple,
  Siren,
  TreeStructure,
  UsersThree,
  type Icon,
} from "@phosphor-icons/react";

import type { ThemeMode } from "../hooks/useTheme";
import { NAV_SECTIONS, type AppViewId } from "../utils/navigation";

interface SidebarNavProps {
  activeView: AppViewId;
  collapsed: boolean;
  theme: ThemeMode;
  badges?: Partial<Record<AppViewId, number>>;
  onSelectView: (view: AppViewId) => void;
  onToggleCollapse: () => void;
}

const VIEW_ICONS: Record<AppViewId, Icon> = {
  pulse: ChartBar,
  opinions: SealCheck,
  privacy_gate: ShieldPlus,
  fine_estimator: Scales,
  crosswalk: GridFour,
  rat: ShieldCheck,
  lineage: TreeStructure,
  shadow: FileMagnifyingGlass,
  retention: ClockCounterClockwise,
  vendors: Buildings,
  dsar: UsersThree,
  incidents: Siren,
  capa: ListChecks,
  ledger: Fingerprint,
  vault: FolderLock,
  training: GraduationCap,
  audit: Archive,
  consultancy: Globe,
};

export function SidebarNav({
  activeView,
  collapsed,
  theme,
  badges,
  onSelectView,
  onToggleCollapse,
}: SidebarNavProps) {
  return (
    <aside
      aria-label="Navegación principal DataLedger"
      className={`sticky top-0 flex h-screen shrink-0 flex-col border-r border-[var(--border)] bg-[var(--surface)] transition-all duration-150 ${
        collapsed ? "w-[64px]" : "w-[224px]"
      }`}
    >
      <div className="flex h-[52px] shrink-0 items-center justify-between gap-2 border-b border-[var(--border)] px-3">
        <button
          type="button"
          onClick={() => onSelectView("pulse")}
          title="DataLedger — Pulso Ejecutivo"
          className="flex min-w-0 cursor-pointer items-center gap-2 text-left"
        >
          <img
            src={theme === "dark" ? "/dataledger-icon-dark.png" : "/dataledger-icon-light.png"}
            alt="DataLedger"
            className="h-7 w-7 shrink-0 rounded object-contain"
          />
          {!collapsed && (
            <span className="truncate font-heading text-sm font-bold tracking-tight text-[var(--text-primary)]">
              DataLedger
            </span>
          )}
        </button>
        {!collapsed && (
          <button
            type="button"
            onClick={onToggleCollapse}
            aria-label="Colapsar barra lateral"
            title="Colapsar barra lateral"
            className="inline-flex h-7 w-7 shrink-0 cursor-pointer items-center justify-center rounded border border-[var(--border)] text-[var(--text-secondary)] hover:bg-[var(--bg)] hover:text-[var(--text-primary)]"
          >
            <SidebarSimple size={15} aria-hidden="true" />
          </button>
        )}
      </div>

      <nav className="flex-1 space-y-4 overflow-y-auto px-2 py-3">
        {NAV_SECTIONS.map((section) => (
          <div key={section.id} className="space-y-1">
            {!collapsed && (
              <p className="px-2 text-[10px] font-semibold uppercase tracking-wider text-[var(--text-secondary)]">
                {section.label}
              </p>
            )}
            <ul className="space-y-0.5">
              {section.items.map((item) => {
                const IconComponent = VIEW_ICONS[item.id];
                const active = activeView === item.id;
                const badgeCount = badges?.[item.id] ?? 0;
                return (
                  <li key={item.id}>
                    <button
                      type="button"
                      onClick={() => onSelectView(item.id)}
                      title={badgeCount > 0 ? `${item.label} (${badgeCount})` : item.label}
                      aria-label={item.label}
                      aria-current={active ? "page" : undefined}
                      className={`relative flex w-full cursor-pointer items-center rounded px-2 py-1.5 text-xs font-medium transition-colors ${
                        collapsed ? "justify-center" : "gap-2"
                      } ${
                        active
                          ? "bg-[var(--text-primary)] text-[var(--surface)]"
                          : "text-[var(--text-secondary)] hover:bg-[var(--bg)] hover:text-[var(--text-primary)]"
                      }`}
                    >
                      <IconComponent
                        size={16}
                        weight={active ? "fill" : "regular"}
                        className="shrink-0"
                        aria-hidden="true"
                      />
                      {!collapsed && <span className="flex-1 truncate text-left">{item.label}</span>}
                      {!collapsed && badgeCount > 0 && (
                        <span
                          className={`ml-auto rounded px-1.5 py-0.5 font-mono text-[10px] font-semibold leading-none tabular-nums ${
                            active
                              ? "bg-[var(--surface)]/20 text-[var(--surface)]"
                              : "border border-amber-500/40 bg-amber-500/15 text-amber-800 dark:border-amber-400/40 dark:text-amber-300"
                          }`}
                        >
                          {badgeCount}
                        </span>
                      )}
                      {collapsed && badgeCount > 0 && (
                        <span className="absolute right-1.5 top-1 h-2 w-2 rounded-full bg-amber-500" />
                      )}
                    </button>
                  </li>
                );
              })}
            </ul>
          </div>
        ))}
      </nav>

      <div className="border-t border-[var(--border)] p-2">
        {collapsed ? (
          <button
            type="button"
            onClick={onToggleCollapse}
            aria-label="Expandir barra lateral"
            title="Expandir barra lateral"
            className="flex h-8 w-full cursor-pointer items-center justify-center rounded border border-[var(--border)] text-[var(--text-secondary)] hover:bg-[var(--bg)] hover:text-[var(--text-primary)]"
          >
            <SidebarSimple size={15} aria-hidden="true" />
          </button>
        ) : (
          <p className="px-2 text-[10px] text-[var(--text-secondary)]">
            Local-First Privacy &amp; GRC Suite
          </p>
        )}
      </div>
    </aside>
  );
}
