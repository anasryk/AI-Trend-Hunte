import { useCallback, useMemo, useState } from "react";
import { Search, Sparkles } from "lucide-react";
import { EmptyState, ErrorState, LoadingState } from "../components/States";
import { ScoreBar } from "../components/ScoreBar";
import { useResource } from "../hooks/useResource";
import { api } from "../services/api";
import type { OpportunityList } from "../types/api";

export default function OpportunitiesPage() {
  const load = useCallback((signal: AbortSignal) => api.opportunities(signal), []);
  const { data, error, loading, retry } = useResource<OpportunityList>(load);
  const [minimum, setMinimum] = useState(0);
  const [query, setQuery] = useState("");
  const opportunities = useMemo(() => data?.opportunities.filter((item) =>
    item.research_opportunity_score >= minimum &&
    `${item.topic_name} ${item.description} ${item.representative_keywords.join(" ")}`.toLowerCase().includes(query.toLowerCase()),
  ) ?? [], [data, minimum, query]);
  if (loading) return <LoadingState label="Loading saved opportunity rankings" />;
  if (error || !data) return <ErrorState message={error || "Opportunity data is unavailable."} retry={retry} />;

  return <div className="page-stack">
    <section className="page-heading"><p className="eyebrow">RESEARCH-BASED PRIORITIZATION</p><h1>Opportunity finder</h1><p className="page-subtitle">Compare existing research-opportunity indicators derived from topic activity and concentration.</p></section>
    <div className="notice opportunity-notice"><Sparkles size={18} /><div><strong>Not a commercial market forecast</strong><p>{data.interpretation}</p></div></div>
    <section className="panel explorer-controls opportunity-controls"><label className="search-field"><Search size={18} /><input value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Filter by topic or keyword…" aria-label="Filter opportunities by topic or keyword" /></label><label className="range-field"><span>Minimum score <strong>{minimum}</strong></span><input type="range" min="0" max="100" step="5" value={minimum} onChange={(event) => setMinimum(Number(event.target.value))} /></label></section>
    {opportunities.length ? <section className="opportunity-list">{opportunities.map((item) => <article className="panel opportunity-card" key={item.cluster_id}><div className="rank-badge">{String(item.rank).padStart(2, "0")}</div><div className="opportunity-main"><div className="opportunity-title"><div><span className="eyebrow">CLUSTER {item.cluster_id}</span><h2>{item.topic_name}</h2></div><div className="opportunity-score"><strong>{item.research_opportunity_score.toFixed(1)}</strong><span>Opportunity score</span></div></div><p className="opportunity-description">{item.description}</p><div className="keyword-list">{item.representative_keywords.slice(0, 8).map((term) => <span className="chip" key={term}>{term}</span>)}</div><div className="opportunity-data"><span><strong>{item.paper_count.toLocaleString()}</strong> papers</span><span><strong>{item.sample_share_percent.toFixed(2)}%</strong> of sample</span><span><strong>{item.recent_paper_count.toLocaleString()}</strong> recent sample papers</span><span><strong>{item.historical_paper_count.toLocaleString()}</strong> historical</span></div><div className="score-grid"><ScoreBar label="Research opportunity" score={item.research_opportunity_score} tone="green" /><ScoreBar label="Emerging topic" score={item.emerging_topic_score} /></div></div></article>)}</section> : <EmptyState title="No opportunities match" message="Lower the minimum score or broaden your search." />}
    <div className="insight-strip"><Sparkles size={18} /><span>Opportunity score combines emerging score, inverse sample concentration, growth consistency, and recent keyword breadth. It is a relative indicator, not proof that a field is underexplored.</span></div>
  </div>;
}
