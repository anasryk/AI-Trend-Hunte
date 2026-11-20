import { Info } from "lucide-react";
import type { ReactNode } from "react";

export function LimitationsNotice({ children }: { children?: ReactNode }) {
  return <aside className="notice"><Info size={18} /><div><strong>Read sample activity with care</strong><p>{children ?? "This is a fixed-quota sample selected from early and late submissions, not a representative sample of all arXiv publications. Annual counts describe this sample only; 2026 is incomplete."}</p></div></aside>;
}
