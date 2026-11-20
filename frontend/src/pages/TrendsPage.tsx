import { useCallback, useMemo, useState } from "react";
import { ArrowDownRight, ArrowUpRight, Minus, TrendingUp } from "lucide-react";
import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { LimitationsNotice } from "../components/LimitationsNotice";
import { EmptyState, ErrorState, LoadingState } from "../components/States";
import { ScoreBar } from "../components/ScoreBar";
import { useResource } from "../hooks/useResource";
import { api } from "../services/api";
import type { TrendList, TrendTopic } from "../types/api";

export default function TrendsPage() {
  const load = useCallback((signal: AbortSignal) => api.trends(signal), []);
  const { data, error, loading, retry } = useResource<TrendList>(load);
  const [selected, setSelected] = useState<number | null>(null);
  const active = useMemo(() => {
    if (!data?.topics.length) return undefined;
    return data.topics.find((topic) => topic.cluster_id === selected) ?? [...data.topics].sort((a, b) => b.emerging_topic_score - a.emerging_topic_score)[0];
  }, [data, selected]);
  if (loading) return <LoadingState label="Loading saved trend analysis" />;
  if (error || !data) return <ErrorState message={error || "Trend data is unavailable."} retry={retry} />;
  const years = [...new Set(data.topics.flatMap((topic) => Object.keys(topic.yearly_paper_counts)))].sort();
  const chartData = years.map((year) => ({ year, papers: active?.yearly_paper_counts[year] ?? 0, incomplete: Number(year) === data.incomplete_year }));
  const sorted = [...data.topics].sort((a, b) => b.emerging_topic_score - a.emerging_topic_score);

  return <div className="page-stack">
    <section className="page-heading"><p className="eyebrow">TEMPORAL SIGNALS</p><h1>Trend analysis</h1><p className="page-subtitle">Explore how cluster-derived topics appear across complete years in the collected sample.</p></section>
    <LimitationsNotice />
    <section className="panel"><div className="panel-heading"><div><h2>Topic activity</h2><p>Annual paper counts for one selected topic in the sample</p></div><select className="topic-select" value={active?.cluster_id ?? ""} onChange={(event) => setSelected(Number(event.target.value))} aria-label="Select topic">{sorted.map((topic) => <option key={topic.cluster_id} value={topic.cluster_id}>C{topic.cluster_id} · {topic.topic_name}</option>)}</select></div>
      {active ? <><div className="trend-metrics"><div><span>Recent complete years</span><strong>{active.recent_paper_count.toLocaleString()}</strong></div><div><span>Historical baseline</span><strong>{active.historical_paper_count.toLocaleString()}</strong></div><div><span>Relative sample-share growth</span><strong className={growthTone(active.relative_growth_percent)}>{active.relative_growth_percent == null ? "n/a" : `${active.relative_growth_percent > 0 ? "+" : ""}${active.relative_growth_percent.toFixed(1)}%`}</strong></div><div><span>Growth consistency</span><strong>{(active.growth_consistency * 100).toFixed(0)}%</strong></div></div><div className="chart-wrap chart-large"><ResponsiveContainer width="100%" height="100%"><LineChart data={chartData} margin={{ top: 20, right: 18, left: 0, bottom: 4 }}><CartesianGrid stroke="#edf1f6" vertical={false} /><XAxis dataKey="year" tickLine={false} axisLine={false} tick={{ fill: "#64748b", fontSize: 12 }} /><YAxis allowDecimals={false} tickLine={false} axisLine={false} tick={{ fill: "#8290a4", fontSize: 11 }} /><Tooltip formatter={(value) => [value, "Sample papers"]} labelFormatter={(label) => `${label}${Number(label) === data.incomplete_year ? " · incomplete year" : ""}`} /><Line type="monotone" dataKey="papers" stroke="#3978e8" strokeWidth={3} dot={{ r: 4, fill: "#3978e8", strokeWidth: 2, stroke: "#fff" }} activeDot={{ r: 6 }} /></LineChart></ResponsiveContainer></div><div className="keyword-list">{active.representative_keywords.slice(0, 10).map((term) => <span className="chip" key={term}>{term}</span>)}</div><p className="chart-footnote">The {data.incomplete_year ?? "latest"} sample count ({active.incomplete_year_paper_count}) is shown for context and excluded from complete-year score comparisons.</p></> : <EmptyState title="No trend topics available" message="The backend returned no saved trend records." />}
    </section>
    <section className="panel"><div className="panel-heading"><div><h2>Emerging topic indicators</h2><p>Saved scores and growth measures, ordered by emerging score</p></div><TrendingUp className="muted-icon" size={18} /></div><div className="trend-list">{sorted.map((topic) => <TrendRow key={topic.cluster_id} topic={topic} onSelect={() => setSelected(topic.cluster_id)} active={active?.cluster_id === topic.cluster_id} />)}</div></section>
    <section className="panel formula-panel"><h2>How the Emerging Topic Score is built</h2><p>Each component is min–max normalized across the discovered topics; equal or unavailable values normalize to 0.5. The weighted sum is scaled to 0–100.</p><div className="formula-grid"><span><strong>30%</strong> Recent activity (2024–2025 sample count)</span><span><strong>30%</strong> Bounded recent-versus-historical growth</span><span><strong>20%</strong> Growth consistency</span><span><strong>20%</strong> Overall sample frequency</span></div><p className="chart-footnote">Growth uses topic share within each sampled year and is clipped after a log-ratio calculation. It is not a measure of total arXiv publication growth.</p></section>
  </div>;
}

function TrendRow({ topic, onSelect, active }: { topic: TrendTopic; onSelect: () => void; active: boolean }) {
  const growth = topic.relative_growth_percent;
  return <button className={`trend-row ${active ? "selected" : ""}`} onClick={onSelect}><span className="trend-cluster">C{topic.cluster_id}</span><span className="trend-topic"><strong>{topic.topic_name}</strong><small>{topic.representative_keywords.slice(0, 4).join(" · ")}</small></span><span className="trend-cell"><small>Growth</small><strong className={growthTone(growth)}>{growth == null ? "n/a" : `${growth > 0 ? "+" : ""}${growth.toFixed(1)}%`}{growth == null ? <Minus size={13} /> : growth > 0 ? <ArrowUpRight size={14} /> : <ArrowDownRight size={14} />}</strong></span><span className="trend-cell"><small>Recent papers</small><strong>{topic.recent_paper_count}</strong></span><span className="trend-score"><small>Score</small><strong>{topic.emerging_topic_score.toFixed(1)}</strong><ScoreBar label="Emerging" score={topic.emerging_topic_score} /></span></button>;
}

function growthTone(value: number | null) {
  return value == null ? "tone-muted" : value > 0 ? "tone-positive" : value < 0 ? "tone-negative" : "tone-muted";
}
