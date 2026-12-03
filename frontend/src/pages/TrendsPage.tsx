import { useCallback, useMemo, useState } from "react";
import { ArrowDownRight, ArrowUpRight, Minus, TrendingUp } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Line,
  LineChart,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { LimitationsNotice } from "../components/LimitationsNotice";
import { EmptyState, ErrorState, LoadingState } from "../components/States";
import { ScoreBar } from "../components/ScoreBar";
import { useResource } from "../hooks/useResource";
import { api } from "../services/api";
import type { TrendList, TrendTopic } from "../types/api";

const PRIMARY_BLUE = "#2563eb";
const SUCCESS_GREEN = "#059669";
const DANGER_ROSE = "#e11d48";

export default function TrendsPage() {
  const load = useCallback((signal: AbortSignal) => api.trends(signal), []);
  const { data, error, loading, retry } = useResource<TrendList>(load);
  const [selected, setSelected] = useState<number | null>(null);

  const active = useMemo(() => {
    if (!data?.topics.length) return undefined;
    return (
      data.topics.find((topic) => topic.cluster_id === selected) ??
      [...data.topics].sort((a, b) => b.emerging_topic_score - a.emerging_topic_score)[0]
    );
  }, [data, selected]);

  if (loading) return <LoadingState label="Loading research trend time-series..." />;
  if (error || !data) return <ErrorState message={error || "Trend data is unavailable."} retry={retry} />;

  const years = [...new Set(data.topics.flatMap((topic) => Object.keys(topic.yearly_paper_counts)))].sort();
  const chartData = years.map((year) => ({
    year,
    papers: active?.yearly_paper_counts[year] ?? 0,
    incomplete: Number(year) === data.incomplete_year,
  }));

  const sorted = [...data.topics].sort((a, b) => b.emerging_topic_score - a.emerging_topic_score);

  const growthComparisonData = [...data.topics]
    .map((topic) => ({
      id: topic.cluster_id,
      name: `C${topic.cluster_id.toString().padStart(2, "0")}`,
      fullName: topic.topic_name,
      growth: Number((topic.relative_growth_percent ?? 0).toFixed(1)),
      recent: topic.recent_paper_count,
    }))
    .sort((a, b) => b.growth - a.growth);

  return (
    <div className="page-stack">
      <section className="page-heading">
        <p className="eyebrow">CHRONOLOGICAL RESEARCH VELOCITY</p>
        <h1>AI Topic Trend Analysis</h1>
        <p className="page-subtitle">
          Evaluate annual research paper volume trajectories across complete calendar years (2022–2025).
        </p>
      </section>

      <LimitationsNotice />

      <section className="panel">
        <div className="panel-heading">
          <div>
            <h2>Selected Topic Publication Trajectory</h2>
            <p>Annual paper counts for the selected AI topic cluster</p>
          </div>
          <select
            className="select"
            style={{ width: "auto", minWidth: "260px" }}
            value={active?.cluster_id ?? ""}
            onChange={(event) => setSelected(Number(event.target.value))}
            aria-label="Select topic"
          >
            {sorted.map((topic) => (
              <option key={topic.cluster_id} value={topic.cluster_id}>
                C{topic.cluster_id.toString().padStart(2, "0")} · {topic.topic_name}
              </option>
            ))}
          </select>
        </div>

        {active ? (
          <>
            <div className="trend-metrics">
              <div>
                <span>Recent Complete Years (2024–2025)</span>
                <strong>{active.recent_paper_count.toLocaleString()}</strong>
              </div>
              <div>
                <span>Historical Baseline (2022–2023)</span>
                <strong>{active.historical_paper_count.toLocaleString()}</strong>
              </div>
              <div>
                <span>Relative Sample-Share Growth</span>
                <strong className={growthTone(active.relative_growth_percent)}>
                  {active.relative_growth_percent == null
                    ? "n/a"
                    : `${active.relative_growth_percent > 0 ? "+" : ""}${active.relative_growth_percent.toFixed(1)}%`}
                </strong>
              </div>
              <div>
                <span>Growth Consistency</span>
                <strong>{(active.growth_consistency * 100).toFixed(0)}%</strong>
              </div>
            </div>

            <div className="chart-wrap chart-large">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={chartData} margin={{ top: 20, right: 18, left: -10, bottom: 4 }}>
                  <CartesianGrid stroke="rgba(255, 255, 255, 0.08)" vertical={false} />
                  <XAxis dataKey="year" tickLine={false} axisLine={false} tick={{ fill: "#94a3b8", fontSize: 12 }} />
                  <YAxis allowDecimals={false} tickLine={false} axisLine={false} tick={{ fill: "#94a3b8", fontSize: 11 }} />
                  <Tooltip
                    formatter={(value) => [`${value} preprints`, "Sample Papers"]}
                    labelFormatter={(label) =>
                      `${label}${Number(label) === data.incomplete_year ? " · incomplete partial year" : ""}`
                    }
                  />
                  <Line
                    type="monotone"
                    dataKey="papers"
                    stroke={PRIMARY_BLUE}
                    strokeWidth={3}
                    dot={{ r: 4, fill: PRIMARY_BLUE, strokeWidth: 2, stroke: "#ffffff" }}
                    activeDot={{ r: 7, fill: "#3b82f6" }}
                  />
                </LineChart>
              </ResponsiveContainer>
            </div>

            <div className="keyword-list mt-3">
              {active.representative_keywords.slice(0, 10).map((term) => (
                <span className="chip" key={term}>
                  {term}
                </span>
              ))}
            </div>

            <p className="chart-footnote">
              The {data.incomplete_year ?? "2026"} observation ({active.incomplete_year_paper_count} papers) is partial through November and excluded from complete-year score comparisons.
            </p>
          </>
        ) : (
          <EmptyState title="No trend topics available" message="The backend returned no saved trend records." />
        )}
      </section>

      {/* Chart 2: Relative Sample-Share Growth Comparison */}
      <section className="panel">
        <div className="panel-heading">
          <div>
            <h2>Comparative Topic Growth (2024–2025 vs 2022–2023)</h2>
            <p>Relative sample-share expansion or contraction across all 12 AI topic clusters</p>
          </div>
          <span className="subtle-badge">Growth Ranking</span>
        </div>
        <div className="chart-wrap chart-medium">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={growthComparisonData} margin={{ left: -10, right: 14, top: 10, bottom: 6 }}>
              <CartesianGrid stroke="rgba(255, 255, 255, 0.08)" vertical={false} />
              <ReferenceLine y={0} stroke="rgba(255, 255, 255, 0.2)" strokeWidth={1} />
              <XAxis dataKey="name" tickLine={false} axisLine={false} tick={{ fill: "#94a3b8", fontSize: 11 }} />
              <YAxis
                unit="%"
                tickLine={false}
                axisLine={false}
                tick={{ fill: "#94a3b8", fontSize: 11 }}
              />
              <Tooltip
                formatter={(val: any) => [`${val > 0 ? "+" : ""}${val}%`, "Relative Growth"]}
                labelFormatter={(name) => {
                  const item = growthComparisonData.find((t) => t.name === name);
                  return item ? `${item.name} · ${item.fullName}` : name;
                }}
                cursor={{ fill: "rgba(37, 99, 235, 0.04)" }}
              />
              <Bar
                dataKey="growth"
                radius={[3, 3, 0, 0]}
                barSize={22}
                onClick={(entry: any) => setSelected(entry.id)}
                cursor="pointer"
              >
                {growthComparisonData.map((entry) => (
                  <Cell
                    key={entry.id}
                    fill={
                      entry.id === active?.cluster_id
                        ? PRIMARY_BLUE
                        : entry.growth >= 0
                        ? SUCCESS_GREEN
                        : DANGER_ROSE
                    }
                  />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
        <p className="chart-footnote">
          Click any bar to load that cluster's longitudinal trajectory above. Blue highlights the currently selected cluster.
        </p>
      </section>

      <section className="panel">
        <div className="panel-heading">
          <div>
            <h2>Emerging Topic Indicators Across Clusters</h2>
            <p>Saved scores and growth measures, ordered by emerging topic score</p>
          </div>
          <TrendingUp className="panel-icon" size={18} />
        </div>
        <div className="trend-list">
          {sorted.map((topic) => (
            <TrendRow
              key={topic.cluster_id}
              topic={topic}
              onSelect={() => setSelected(topic.cluster_id)}
              active={active?.cluster_id === topic.cluster_id}
            />
          ))}
        </div>
      </section>

      <section className="panel formula-panel">
        <h2 style={{ fontSize: "15px", fontWeight: 600, color: "var(--text-title)", marginBottom: "4px" }}>
          How the Emerging Topic Score is Formulated
        </h2>
        <p style={{ fontSize: "12px", color: "var(--text-muted)", marginBottom: "12px" }}>
          Each component is min–max normalized across the discovered clusters; equal or unavailable values normalize to 0.5. The weighted sum is scaled to 0–100.
        </p>
        <div className="formula-grid">
          <span>
            <strong>30%</strong> Recent activity (2024–2025 sample count)
          </span>
          <span>
            <strong>30%</strong> Bounded recent-versus-historical growth
          </span>
          <span>
            <strong>20%</strong> Growth consistency
          </span>
          <span>
            <strong>20%</strong> Overall sample frequency
          </span>
        </div>
      </section>
    </div>
  );
}

function TrendRow({
  topic,
  onSelect,
  active,
}: {
  topic: TrendTopic;
  onSelect: () => void;
  active: boolean;
}) {
  const growth = topic.relative_growth_percent;
  return (
    <button
      className={`trend-row ${active ? "selected" : ""}`}
      onClick={onSelect}
      type="button"
    >
      <span className="trend-cluster">C{topic.cluster_id.toString().padStart(2, "0")}</span>
      <span className="trend-topic">
        <strong>{topic.topic_name}</strong>
        <small>{topic.representative_keywords.slice(0, 4).join(" · ")}</small>
      </span>
      <span className="trend-cell">
        <small>Growth</small>
        <strong className={growthTone(growth)}>
          {growth == null ? "n/a" : `${growth > 0 ? "+" : ""}${growth.toFixed(1)}%`}
          {growth == null ? (
            <Minus size={13} />
          ) : growth > 0 ? (
            <ArrowUpRight size={14} className="inline ml-0.5 text-emerald-600" />
          ) : (
            <ArrowDownRight size={14} className="inline ml-0.5 text-rose-600" />
          )}
        </strong>
      </span>
      <span className="trend-cell">
        <small>Recent Papers</small>
        <strong>{topic.recent_paper_count}</strong>
      </span>
      <span className="trend-score">
        <small>Score</small>
        <strong>{topic.emerging_topic_score.toFixed(1)}</strong>
        <ScoreBar label="Emerging" score={topic.emerging_topic_score} />
      </span>
    </button>
  );
}

function growthTone(value: number | null) {
  return value == null ? "tone-muted" : value > 0 ? "text-emerald-600" : value < 0 ? "text-rose-600" : "tone-muted";
}
