import { useCallback } from "react";
import {
  ArrowRight,
  BookOpen,
  Briefcase,
  Compass,
  FileText,
  Layers3,
  Search,
  TrendingUp,
} from "lucide-react";
import { Link } from "react-router-dom";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { LimitationsNotice } from "../components/LimitationsNotice";
import { MetricCard } from "../components/MetricCard";
import { PaperCard } from "../components/PaperCard";
import { EmptyState, ErrorState, LoadingState } from "../components/States";
import { useResource } from "../hooks/useResource";
import { api } from "../services/api";
import type { Overview, PaperPage, TopicList } from "../types/api";
import type { MarketSkillsReport } from "../types/career";

const PRIMARY_BLUE = "#2563eb";
const ACCENT_CYAN = "#0ea5e9";
const SUCCESS_GREEN = "#059669";

export default function DashboardPage() {
  const load = useCallback(async (signal: AbortSignal) => {
    const [overview, papers, topics, market] = await Promise.all([
      api.overview(signal),
      api.papers({ page: 1, page_size: 4 }, signal),
      api.topics(signal).catch(() => null),
      api.careerSkills(signal).catch(() => null),
    ]);
    return { overview, papers, topics, market };
  }, []);

  const { data, error, loading, retry } = useResource<{
    overview: Overview;
    papers: PaperPage;
    topics: TopicList | null;
    market: MarketSkillsReport | null;
  }>(load);

  if (loading) return <LoadingState label="Loading comprehensive platform intelligence..." />;
  if (error || !data) return <ErrorState message={error || "Overview data is unavailable."} retry={retry} />;

  const { overview, papers, topics, market } = data;

  // 1. Category Chart Data
  const categoryData = overview.top_categories.slice(0, 8);

  // 2. Publication Velocity Time-Series Data
  const yearlyData = Object.entries(overview.yearly_sample_counts)
    .sort(([a], [b]) => Number(a) - Number(b))
    .map(([year, count]) => ({
      year,
      papers: count,
      isPartial: year === "2026",
    }));

  // 3. Cluster Size & Emerging Score Data
  const clusterData = (topics?.topics ?? []).slice(0, 8).map((t) => ({
    name: `C${t.cluster_id.toString().padStart(2, "0")}`,
    fullName: t.topic_name,
    papers: t.paper_count,
    emergingScore: t.emerging_topic_score,
  }));

  // 4. Pakistan vs International Remote Job Demand Comparison
  const skillComparisonData = (market?.top_skills ?? []).slice(0, 6).map((s) => ({
    skill: s.skill,
    local: s.pakistan_count ?? 0,
    remote: s.remote_count ?? 0,
    total: s.count,
  }));

  const dateRange = `${overview.dataset_date_range.start ?? "2022-01-01"} — ${overview.dataset_date_range.end ?? "2026-11-12"}`;

  return (
    <div className="page-stack">
      {/* Hero Header */}
      <section className="page-heading heading-row">
        <div>
          <p className="eyebrow">DUAL-CORPUS PLATFORM INTELLIGENCE</p>
          <h1>Platform Intelligence Dashboard</h1>
          <p className="page-subtitle">
            Synthesizing 5,000 arXiv AI/ML research publications (2022–2026) with real Pakistan local and international remote tech job vacancies.
          </p>
        </div>
        <div className="flex gap-3 items-center flex-wrap">
          <Link className="button button-primary" to="/career">
            <Compass size={16} />
            <span>Open Career Advisor</span>
          </Link>
          <Link className="button button-secondary" to="/explorer">
            <Search size={15} />
            <span>Search 5,000 Papers</span>
          </Link>
        </div>
      </section>

      {/* 4 Primary KPI Cards */}
      <section className="metrics-grid">
        <MetricCard
          label="Academic Research Papers"
          value={overview.total_papers.toLocaleString()}
          note="Harvested from arXiv cs.AI/CV/LG/CL/RO"
          icon={FileText}
          tone="blue"
        />
        <MetricCard
          label="Unsupervised Clusters"
          value={overview.cluster_count.toString()}
          note="12 K-Means topic clusters (k=12)"
          icon={Layers3}
          tone="violet"
        />
        <MetricCard
          label="Real Job Vacancies"
          value={market ? market.total_vacancies.toString() : "60"}
          note="SkillzDunya (40 PK) + Jobicy (20 Remote)"
          icon={Briefcase}
          tone="green"
        />
        <MetricCard
          label="Top Emerging Topic Score"
          value={overview.top_emerging_topic?.emerging_topic_score.toFixed(1) ?? "—"}
          note={overview.top_emerging_topic?.topic_name ?? "Cluster leader"}
          icon={TrendingUp}
          tone="amber"
        />
      </section>

      <LimitationsNotice />

      {/* Graph Row 1: Publication Velocity + Category Distribution */}
      <section className="dashboard-grid">
        {/* Graph 1: Yearly Publication Velocity Area Chart */}
        <article className="panel">
          <div className="panel-heading">
            <div>
              <h2>Yearly Publication Volume Velocity</h2>
              <p>Temporal distribution across complete calendar years (2022–2025) and partial 2026</p>
            </div>
            <span className="subtle-badge">Annual Velocity</span>
          </div>
          <div className="chart-wrap chart-medium">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={yearlyData} margin={{ left: -10, right: 16, top: 10, bottom: 0 }}>
                <defs>
                  <linearGradient id="velocityGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor={PRIMARY_BLUE} stopOpacity={0.25} />
                    <stop offset="95%" stopColor={PRIMARY_BLUE} stopOpacity={0.0} />
                  </linearGradient>
                </defs>
                <CartesianGrid stroke="rgba(255, 255, 255, 0.08)" vertical={false} />
                <XAxis dataKey="year" tickLine={false} axisLine={false} tick={{ fill: "#94a3b8", fontSize: 11 }} />
                <YAxis tickLine={false} axisLine={false} tick={{ fill: "#94a3b8", fontSize: 11 }} />
                <Tooltip
                  formatter={(value: any, _: any, item: any) => [
                    `${Number(value).toLocaleString()} preprints`,
                    item.payload.isPartial ? "Sample Papers (Partial Year)" : "Sample Papers (Complete Year)",
                  ]}
                />
                <Area
                  type="monotone"
                  dataKey="papers"
                  stroke={PRIMARY_BLUE}
                  strokeWidth={2.5}
                  fillOpacity={1}
                  fill="url(#velocityGrad)"
                  dot={{ r: 4, fill: PRIMARY_BLUE, strokeWidth: 2, stroke: "#ffffff" }}
                  activeDot={{ r: 6 }}
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
          <div className="date-range">
            <span>Corpus Date Range</span>
            <strong>{dateRange}</strong>
          </div>
        </article>

        {/* Graph 2: Category Breakdown */}
        <article className="panel">
          <div className="panel-heading">
            <div>
              <h2>Top Research Categories</h2>
              <p>Preprint counts across primary computer science disciplines</p>
            </div>
            <span className="subtle-badge">arXiv Domains</span>
          </div>
          <div className="chart-wrap chart-medium">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={categoryData} layout="vertical" margin={{ left: 10, right: 20, top: 5, bottom: 5 }}>
                <CartesianGrid stroke="rgba(255, 255, 255, 0.08)" horizontal={false} />
                <XAxis type="number" tickLine={false} axisLine={false} tick={{ fill: "#94a3b8", fontSize: 11 }} />
                <YAxis
                  type="category"
                  dataKey="category"
                  width={58}
                  tickLine={false}
                  axisLine={false}
                  tick={{ fill: "#cbd5e1", fontSize: 12, fontWeight: 500 }}
                />
                <Tooltip formatter={(value) => [Number(value).toLocaleString(), "Paper Assignments"]} />
                <Bar dataKey="papers" radius={[0, 4, 4, 0]} barSize={16}>
                  {categoryData.map((item, index) => (
                    <Cell key={item.category} fill={index === 0 ? PRIMARY_BLUE : "#93c5fd"} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
          <p className="chart-footnote">Multi-label classification; papers can belong to multiple categories.</p>
        </article>
      </section>

      {/* Graph Row 2: Cluster Distribution + Job Market Pakistan vs Remote */}
      <section className="dashboard-grid">
        {/* Graph 3: Cluster Size & Emerging Score */}
        <article className="panel">
          <div className="panel-heading">
            <div>
              <h2>Discovered AI Topic Cluster Volumes</h2>
              <p>Paper concentration across the 12 unsupervised K-Means clusters</p>
            </div>
            <span className="subtle-badge">k = 12 Clusters</span>
          </div>
          <div className="chart-wrap chart-medium">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={clusterData} margin={{ left: -10, right: 16, top: 10, bottom: 0 }}>
                <CartesianGrid stroke="rgba(255, 255, 255, 0.08)" vertical={false} />
                <XAxis dataKey="name" tickLine={false} axisLine={false} tick={{ fill: "#94a3b8", fontSize: 11 }} />
                <YAxis tickLine={false} axisLine={false} tick={{ fill: "#94a3b8", fontSize: 11 }} />
                <Tooltip
                  formatter={(value: any, _: any, item: any) => [
                    `${value} papers`,
                    item.payload.fullName,
                  ]}
                />
                <Bar dataKey="papers" fill={ACCENT_CYAN} radius={[4, 4, 0, 0]} barSize={24} />
              </BarChart>
            </ResponsiveContainer>
          </div>
          <p className="chart-footnote">Hover over clusters to view representative topic labels derived from centroids.</p>
        </article>

        {/* Graph 4: Pakistan Local vs International Remote Demand */}
        <article className="panel">
          <div className="panel-heading">
            <div>
              <h2>Job Market Demand: Pakistan vs Remote</h2>
              <p>Top demanded skills compared across local domestic and worldwide remote postings</p>
            </div>
            <span className="subtle-badge">SkillzDunya vs Jobicy</span>
          </div>
          <div className="chart-wrap chart-medium">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={skillComparisonData} margin={{ left: -10, right: 16, top: 10, bottom: 0 }}>
                <CartesianGrid stroke="rgba(255, 255, 255, 0.08)" vertical={false} />
                <XAxis dataKey="skill" tickLine={false} axisLine={false} tick={{ fill: "#94a3b8", fontSize: 11 }} />
                <YAxis tickLine={false} axisLine={false} tick={{ fill: "#94a3b8", fontSize: 11 }} />
                <Tooltip />
                <Legend iconType="circle" wrapperStyle={{ fontSize: "11px", paddingTop: "8px" }} />
                <Bar name="Pakistan Domestic" dataKey="local" fill={SUCCESS_GREEN} radius={[3, 3, 0, 0]} barSize={14} />
                <Bar name="International Remote" dataKey="remote" fill={PRIMARY_BLUE} radius={[3, 3, 0, 0]} barSize={14} />
              </BarChart>
            </ResponsiveContainer>
          </div>
          <p className="chart-footnote">Extracted via NLP taxonomy from 60 real job postings in the verified pilot dataset.</p>
        </article>
      </section>

      {/* Recent Research Preprints Feed */}
      <section className="panel">
        <div className="panel-heading">
          <div>
            <h2>Recent Research Preprints from the Corpus</h2>
            <p>Direct preprints categorized into discovered thematic clusters</p>
          </div>
          <Link className="text-link" to="/explorer">
            View all 5,000 papers in Explorer <ArrowRight size={15} />
          </Link>
        </div>
        {papers.papers.length ? (
          <div className="paper-list compact">
            {papers.papers.map((paper) => (
              <PaperCard key={paper.paper_id} paper={paper} />
            ))}
          </div>
        ) : (
          <EmptyState title="No papers available" message="The research API did not return paper records." />
        )}
      </section>

      {/* Insight Strip */}
      <div className="insight-strip">
        <BookOpen size={18} />
        <span>
          Dual-corpus architecture bridges academic literature velocity with employment market demand.
        </span>
        <Link to="/career">
          Launch Career Intelligence Advisor <ArrowRight size={14} />
        </Link>
      </div>
    </div>
  );
}
