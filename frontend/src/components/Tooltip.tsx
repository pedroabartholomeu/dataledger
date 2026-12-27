import type { ReactNode } from "react";

interface TooltipProps {
  label: string;
  children: ReactNode;
  align?: "center" | "right" | "left";
  placement?: "top" | "bottom";
}

export function Tooltip({
  label,
  children,
  align = "center",
  placement = "top",
}: TooltipProps) {
  const alignClass =
    align === "right"
      ? "right-0"
      : align === "left"
        ? "left-0"
        : "left-1/2 -translate-x-1/2";

  const placementClass =
    placement === "bottom" ? "top-[calc(100%+6px)]" : "bottom-full mb-1.5";

  return (
    <span className="group/tip relative inline-flex">
      {children}
      <span
        role="tooltip"
        className={`pointer-events-none absolute z-[9999] w-max max-w-[260px] rounded border border-black/15 bg-[#141517] px-2 py-1 text-[11px] font-medium leading-snug text-[#F7F6F2] opacity-0 shadow-md transition-opacity duration-100 group-hover/tip:opacity-100 group-focus-within/tip:opacity-100 dark:border-white/25 dark:bg-[#F3F4F6] dark:text-[#121316] ${placementClass} ${alignClass}`}
      >
        {label}
      </span>
    </span>
  );
}
