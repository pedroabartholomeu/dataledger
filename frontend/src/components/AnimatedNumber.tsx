import { useEffect, useRef, useState } from "react";

interface AnimatedNumberProps {
  value: number;
  durationMs?: number;
  format?: (val: number) => string;
  className?: string;
}

const DEFAULT_FORMAT = (val: number) => String(Math.round(val));

export function AnimatedNumber({
  value,
  durationMs = 360,
  format = DEFAULT_FORMAT,
  className,
}: AnimatedNumberProps) {
  const [display, setDisplay] = useState<number>(value);
  const currentRef = useRef<number>(value);

  useEffect(() => {
    const startValue = currentRef.current;
    if (startValue === value) {
      setDisplay(value);
      return;
    }

    const reducedMotion =
      typeof window !== "undefined" &&
      window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;

    if (reducedMotion || typeof requestAnimationFrame !== "function") {
      currentRef.current = value;
      setDisplay(value);
      return;
    }

    const startTime = performance.now();
    let rafId = 0;

    const tick = (now: number) => {
      const elapsed = now - startTime;
      const progress = Math.min(1, elapsed / durationMs);
      const eased = 1 - Math.pow(1 - progress, 3);
      const next = startValue + (value - startValue) * eased;
      currentRef.current = next;
      setDisplay(next);
      if (progress < 1) {
        rafId = requestAnimationFrame(tick);
      } else {
        currentRef.current = value;
        setDisplay(value);
      }
    };

    rafId = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(rafId);
  }, [value, durationMs]);

  return <span className={className}>{format(display)}</span>;
}
