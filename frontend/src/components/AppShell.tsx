import type { ReactNode } from "react";

interface AppShellProps {
  sidebar: ReactNode;
  topbar: ReactNode;
  children: ReactNode;
}

export function AppShell({ sidebar, topbar, children }: AppShellProps) {
  return (
    <div className="flex min-h-screen w-full bg-[var(--bg)] text-[var(--text-primary)]">
      {sidebar}
      <div className="flex min-w-0 flex-1 flex-col">
        {topbar}
        <main className="min-w-0 flex-1 space-y-3 p-3 sm:px-5 sm:py-3.5">{children}</main>
      </div>
    </div>
  );
}
