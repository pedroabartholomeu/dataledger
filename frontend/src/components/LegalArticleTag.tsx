import { lookupLegalArticle } from "../data/legalArticles";
import { Tooltip } from "./Tooltip";

interface LegalArticleTagProps {
  label: string;
  reference?: string;
  framework?: string;
  className?: string;
}

export function LegalArticleTag({
  label,
  reference,
  framework,
  className = "rounded border border-[var(--border)] bg-[var(--bg)] px-1.5 py-0.5 text-[10px] text-[var(--text-secondary)]",
}: LegalArticleTagProps) {
  const explanation = lookupLegalArticle(reference ?? label, framework);

  const tag = (
    <span
      tabIndex={explanation ? 0 : undefined}
      className={`inline-flex items-center whitespace-nowrap ${
        explanation ? "cursor-help underline decoration-dotted decoration-[var(--text-secondary)]/50 underline-offset-2" : ""
      } ${className}`}
    >
      {label}
    </span>
  );

  if (!explanation) return tag;

  return <Tooltip label={explanation}>{tag}</Tooltip>;
}
