import { useCallback } from "react";
import { ArrowRight, BookOpen, CalendarRange, FileText, Layers3, Search, Sparkles, TrendingUp } from "lucide-react";
import { Link } from "react-router-dom";
import { Bar, BarChart, CartesianGrid, Cell, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { LimitationsNotice } from "../components/LimitationsNotice";
import { MetricCard } from "../components/MetricCard";
import { PaperCard } from "../components/PaperCard";
import { EmptyState, ErrorState, LoadingState } from "../components/States";
import { useResource } from "../hooks/useResource";
import { api } from "../services/api";
import type { CategoryCount, Overview, PaperPage } from "../types/api";

const chartBlue = "#3978e8";

export default function DashboardPage() {
  const load = useCallback(async (signal: AbortSignal) => {
    const [overview, papers] = await Promise.all([
      api.overview(signal), api.papers({ page: 1, page_size: 4 }, signal),
    ]);
    return { overview, papers };
  }, []);
  const { data, error, loading, retry } = useResource<{ overview: Overview; papers: PaperPage }>(load);
  if (loading) return <LoadingState label="Loading the research overview" />;
  if (error || !data) return <ErrorState message={error || "Overview data is unavailable."} retry={retry} />;

  const { overview, papers } = data;
  const categoryData = overview.top_categories.slice(0, 8);
  const latestYear = Math.max(...Object.keys(overview.yearly_sample_counts).map(Number));
  const dateRange = `${overview.dataset_date_range.start ?? "—"} — ${overview.dataset_date_range.end ?? "—"}`;

  return <div className="page-stack">
    <section className="page-heading heading-row"><div><p className="eyebrow">RESEARCH INTELLIGENCE</p><h1>Research overview</h1><p className="page-subtitle">A grounded view of topics, activity, and papers across the collected arXiv sample.</p></div><Link className="button button-primary" to="/explorer"><Search size={15} />Explore papers</Link></section>
    <section className="metrics-grid">
      <MetricCard label="Research papers" value={overview.total_papers.toLocaleString()} note="Unique records in the dataset" icon={FileText} />
      <MetricCard label="Discovered clusters" value={overview.cluster_count.toString()} note="Saved MiniBatchKMeans assignments" icon={Layers3} tone="violet" />
      <MetricCard label="Highest emerging score" value={overview.top_emerging_topic?.emerging_topic_score.toFixed(1) ?? "—"} note={overview.top_emerging_topic?.topic_name ?? "No topic available"} icon={TrendingUp} tone="green" />
      <MetricCard label="Research opportunity leader" value={overview.top_research_opportunity?.research_opportunity_score.toFixed(1) ?? "—"} note={overview.top_research_opportunity?.topic_name ?? "No topic available"} icon={Sparkles} tone="amber" />
    </section>
    <LimitationsNotice />
    <section className="dashboard-grid">
      <article className="panel chart-panel"><div className="panel-heading"><div><h2>Research categories</h2><p>Paper-category assignments in the collected sample</p></div><span className="subtle-badge">Top categories</span></div><div className="chart-wrap chart-medium"><ResponsiveContainer width="100%" height="100%"><BarChart data={categoryData} layout="vertical" margin={{ left: 10, right: 24, top: 5, bottom: 5 }}><CartesianGrid stroke="#eef1f5" horizontal={false} /><XAxis type="number" tickLine={false} axisLine={false} tick={{ fill: "#8290a4", fontSize: 11 }} /><YAxis type="category" dataKey="category" width={58} tickLine={false} axisLine={false} tick={{ fill: "#536278", fontSize: 12 }} /><Tooltip formatter={(value) => [Number(value).toLocaleString(), "Assignments"]} cursor={{ fill: "#f5f8fc" }} /><Bar dataKey="papers" radius={[0, 5, 5, 0]} barSize={16}>{categoryData.map((item: CategoryCount, index: number) => <Cell key={item.category} fill={index === 0 ? chartBlue : "#8ab0f5"} />)}</Bar></BarChart></ResponsiveContainer></div><p className="chart-footnote">Categories are multi-label; one paper may belong to more than one category.</p></article>
      <article className="panel"><div className="panel-heading"><div><h2>Sample by publication year</h2><p>Collected records, not total arXiv output</p></div><CalendarRange size={18} className="muted-icon" /></div><div className="year-list">{Object.entries(overview.yearly_sample_counts).sort(([a], [b]) => Number(a) - Number(b)).map(([year, count]) => <div className="year-row" key={year}><span>{year}{Number(year) === latestYear && <em className="incomplete-label">incomplete</em>}</span><div className="year-track"><i style={{ width: `${Math.min(100, (count / Math.max(...Object.values(overview.yearly_sample_counts))) * 100)}%` }} /></div><strong>{count.toLocaleString()}</strong></div>)}</div><div className="date-range"><span>Dataset date range</span><strong>{dateRange}</strong></div></article>
    </section>
    <section className="panel"><div className="panel-heading"><div><h2>Recent research papers</h2><p>Records returned by the research API</p></div><Link className="text-link" to="/explorer">View all papers <ArrowRight size={15} /></Link></div>{papers.papers.length ? <div className="paper-list compact">{papers.papers.map((paper) => <PaperCard key={paper.paper_id} paper={paper} />)}</div> : <EmptyState title="No papers available" message="The API did not return paper records." />}</section>
    <div className="insight-strip"><BookOpen size={18} /><span>Topic labels are derived from saved cluster terms. Growth and opportunity indicators are descriptive research signals, not forecasts.</span><Link to="/methodology">Methodology <ArrowRight size={14} /></Link></div>
  </div>;
}
