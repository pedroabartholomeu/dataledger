export function KpiSkeletonGrid({ count = 4 }: { count?: number }) {
  return (
    <div
      aria-busy="true"
      aria-label="Cargando indicadores"
      className={`grid grid-cols-1 gap-3 sm:grid-cols-2 ${
        count === 5 ? "lg:grid-cols-5" : "lg:grid-cols-4"
      }`}
    >
      {Array.from({ length: count }).map((_, idx) => (
        <div
          key={idx}
          className="rounded border border-[var(--border)] bg-[var(--surface)] p-3.5"
        >
          <div className="h-3 w-24 animate-pulse rounded bg-[var(--border)]" />
          <div className="mt-2.5 h-7 w-16 animate-pulse rounded bg-[var(--border)]" />
          <div className="mt-2 h-3 w-32 animate-pulse rounded bg-[var(--border)]/70" />
        </div>
      ))}
    </div>
  );
}

export function TableSkeleton({ rows = 5, cols = 6 }: { rows?: number; cols?: number }) {
  return (
    <div
      aria-busy="true"
      aria-label="Cargando tabla"
      className="overflow-hidden rounded border border-[var(--border)] bg-[var(--surface)]"
    >
      <div className="flex gap-4 border-b border-[var(--border)] bg-[var(--bg)] px-4 py-2.5">
        {Array.from({ length: cols }).map((_, idx) => (
          <div key={idx} className="h-3 flex-1 animate-pulse rounded bg-[var(--border)]" />
        ))}
      </div>
      <div className="divide-y divide-[var(--border)]">
        {Array.from({ length: rows }).map((_, r) => (
          <div key={r} className="flex gap-4 px-4 py-3">
            {Array.from({ length: cols }).map((__, c) => (
              <div
                key={c}
                className="h-3.5 flex-1 animate-pulse rounded bg-[var(--border)]/70"
              />
            ))}
          </div>
        ))}
      </div>
    </div>
  );
}

export function ViewSkeleton() {
  return (
    <div className="space-y-4">
      <div className="space-y-1.5">
        <div className="h-5 w-56 animate-pulse rounded bg-[var(--border)]" />
        <div className="h-3 w-80 animate-pulse rounded bg-[var(--border)]/70" />
      </div>
      <KpiSkeletonGrid count={4} />
      <TableSkeleton rows={5} cols={6} />
    </div>
  );
}
