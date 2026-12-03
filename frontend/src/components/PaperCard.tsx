import { ArrowUpRight, CalendarDays, Layers3 } from "lucide-react";
import type { Paper } from "../types/api";

export function PaperCard({ paper }: { paper: Paper }) {
  const date = new Date(paper.published);
  return (
    <article className="paper-card">
      <div className="paper-meta">
        <span>
          <CalendarDays size={14} />
          {Number.isNaN(date.valueOf())
            ? "Date unavailable"
            : date.toLocaleDateString(undefined, { year: "numeric", month: "short", day: "numeric" })}
        </span>
        <span>
          <Layers3 size={14} />
          Cluster {paper.cluster_id.toString().padStart(2, "0")} · {paper.cluster_name}
        </span>
        <span className="paper-id">{paper.paper_id}</span>
      </div>
      <h3>{paper.title}</h3>
      <p className="paper-abstract">{paper.abstract}</p>
      <div className="paper-footer">
        <div className="chip-list">
          {paper.categories.map((category) => (
            <span className="chip" key={category}>
              {category}
            </span>
          ))}
        </div>
        {paper.paper_url && (
          <a className="text-link" href={paper.paper_url} target="_blank" rel="noreferrer">
            <span>View on arXiv</span>
            <ArrowUpRight size={14} />
          </a>
        )}
      </div>
      <p className="paper-authors">
        {paper.authors.slice(0, 4).join(", ")}
        {paper.authors.length > 4 ? ` +${paper.authors.length - 4} more` : ""}
      </p>
    </article>
  );
}
