import { Info } from "lucide-react";
import type { ReactNode } from "react";

export function LimitationsNotice({ children }: { children?: ReactNode }) {
  return (
    <aside className="notice">
      <Info size={19} />
      <div>
        <strong>Dual-Corpus Sampling &amp; Analytical Scope Notice</strong>
        <p>
          {children ??
            "The research corpus reflects a fixed quota of 5,000 arXiv AI/ML preprints across 2022–2026 (2026 is partial through November). Job market data represents a verified 60-job pilot snapshot (SkillzDunya domestic + Jobicy worldwide remote) documented under a Forecast-Ready Architecture."}
        </p>
      </div>
    </aside>
  );
}
