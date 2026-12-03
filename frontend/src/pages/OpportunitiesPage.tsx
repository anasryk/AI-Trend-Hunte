import { useCallback, useMemo, useState } from "react";
import { Search, Sparkles } from "lucide-react";
import { Bar, BarChart, CartesianGrid, Cell, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { EmptyState, ErrorState, LoadingState } from "../components/States";
import { ScoreBar } from "../components/ScoreBar";
import { useResource } from "../hooks/useResource";
import { api } from "../services/api";
import type { OpportunityList } from "../types/api";

const SUCCESS_GREEN = "#059669";

export default function OpportunitiesPage() {
  const load = useCallback((signal: AbortSignal) => api.opportunities(signal), []);
  const { data, error, loading, retry } = useResource<OpportunityList>(load);
  const [minimum, setMinimum] = useState(0);
  const [query, setQuery] = useState("");

  const opportunities = useMemo(
    () =>
      data?.opportunities.filter(
        (item) =>
          item.research_opportunity_score >= minimum &&
          `${item.topic_name} ${item.description} ${item.representative_keywords.join(" ")}`
            .toLowerCase()
            .includes(query.toLowerCase())
      ) ?? [],
    [data, minimum, query]
  );

  const chartData = useMemo(() => {
    if (!data?.opportunities) return [];
    return [...data.opportunities]
      .sort((a, b) => b.research_opportunity_score - a.research_opportunity_score)
      .map((item) => ({
        id: item.cluster_id,
        shortName: `C${item.cluster_id.toString().padStart(2, "0")}`,
        fullName: item.topic_name,
        score: Number(item.research_opportunity_score.toFixed(1)),
        momentum: Number(item.emerging_topic_score.toFixed(1)),
        papers: item.paper_count,
        share: item.sample_share_percent,
      }));
  }, [data]);

  if (loading) return <LoadingState label="Loading research opportunity rankings..." />;
  if (error || !data) return <ErrorState message={error || "Opportunity data is unavailable."} retry={retry} />;

  return (
    <div className="page-stack">
      <section className="page-heading">
        <p className="eyebrow">RESEARCH-DRIVEN PRIORITIZATION</p>
        <h1>Opportunity Finder</h1>
        <p className="page-subtitle">
          Compare research opportunity indicators derived from topic growth consistency and inverse sample concentration.
        </p>
      </section>

      <div className="notice opportunity-notice">
        <Sparkles size={18} />
        <div>
          <strong>Academic Research Gap Indicator (Not a Commercial Forecast)</strong>
          <p>{data.interpretation}</p>
        </div>
      </div>

      {/* Opportunity Landscape Graph */}
      <section className="panel">
        <div className="panel-heading">
          <div>
            <h2>Discovered Opportunity Landscape (Ranked by Research Opportunity Score)</h2>
            <p>High scores indicate consistent expansion with low corpus saturation, highlighting high-impact gaps</p>
          </div>
          <span className="subtle-badge">Academic Index</span>
        </div>
        <div className="chart-wrap" style={{ height: "300px" }}>
          <ResponsiveContainer width="100%" height="100%">
            <BarChart
              data={chartData}
              layout="vertical"
              margin={{ left: 10, right: 24, top: 6, bottom: 6 }}
            >
              <CartesianGrid stroke="rgba(255, 255, 255, 0.08)" horizontal={false} />
              <XAxis
                type="number"
                domain={[0, 100]}
                tickLine={false}
                axisLine={false}
                tick={{ fill: "#94a3b8", fontSize: 11 }}
              />
              <YAxis
                type="category"
                dataKey="shortName"
                tickLine={false}
                axisLine={false}
                width={45}
                tick={{ fill: "#cbd5e1", fontSize: 11, fontWeight: 500 }}
              />
              <Tooltip
                formatter={(val: any, name: any) => [
                  `${val} / 100`,
                  name === "score" ? "Research Opportunity Score" : name,
                ]}
                labelFormatter={(shortName) => {
                  const match = chartData.find((d) => d.shortName === shortName);
                  return match ? `${match.shortName} · ${match.fullName} (${match.papers} papers)` : shortName;
                }}
                cursor={{ fill: "rgba(5, 150, 105, 0.04)" }}
              />
              <Bar dataKey="score" radius={[0, 4, 4, 0]} barSize={15}>
                {chartData.map((entry, index) => (
                  <Cell
                    key={entry.id}
                    fill={index === 0 ? SUCCESS_GREEN : index < 3 ? "#10b981" : "#34d399"}
                  />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
        <p className="chart-footnote">
          Clusters ranked from highest opportunity potential down to saturated or slower-growing topic areas.
        </p>
      </section>

      <section className="panel opportunity-controls">
        <label className="search-field">
          <Search size={18} />
          <input
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            placeholder="Filter opportunities by topic or keyword..."
            aria-label="Filter opportunities by topic or keyword"
          />
        </label>
        <div className="range-field">
          <span>
            Min Score: <strong>{minimum}</strong>
          </span>
          <input
            type="range"
            min="0"
            max="100"
            step="5"
            value={minimum}
            onChange={(event) => setMinimum(Number(event.target.value))}
            className="w-32 accent-blue-600 cursor-pointer"
          />
        </div>
      </section>

      {opportunities.length ? (
        <section className="opportunity-list">
          {opportunities.map((item) => (
            <article className="panel opportunity-card" key={item.cluster_id}>
              <div className="rank-badge">{String(item.rank).padStart(2, "0")}</div>
              <div className="opportunity-main">
                <div className="opportunity-title">
                  <div>
                    <span className="eyebrow">CLUSTER {item.cluster_id.toString().padStart(2, "0")}</span>
                    <h2>{item.topic_name}</h2>
                  </div>
                  <div className="opportunity-score">
                    <strong>{item.research_opportunity_score.toFixed(1)}</strong>
                    <span>Opportunity Score</span>
                  </div>
                </div>
                <p className="opportunity-description">{item.description}</p>
                <div className="keyword-list">
                  {item.representative_keywords.slice(0, 8).map((term) => (
                    <span className="chip" key={term}>
                      {term}
                    </span>
                  ))}
                </div>
                <div className="opportunity-data">
                  <span>
                    <strong>{item.paper_count.toLocaleString()}</strong> papers
                  </span>
                  <span>
                    <strong>{item.sample_share_percent.toFixed(2)}%</strong> of corpus
                  </span>
                  <span>
                    <strong>{item.recent_paper_count.toLocaleString()}</strong> recent preprints
                  </span>
                  <span>
                    <strong>{item.historical_paper_count.toLocaleString()}</strong> historical
                  </span>
                </div>
                <div className="score-grid">
                  <ScoreBar label="Research Opportunity" score={item.research_opportunity_score} tone="green" />
                  <ScoreBar label="Emerging Momentum" score={item.emerging_topic_score} />
                </div>
              </div>
            </article>
          ))}
        </section>
      ) : (
        <EmptyState title="No opportunities match" message="Lower the minimum score threshold or broaden your search." />
      )}

      <div className="insight-strip">
        <Sparkles size={18} />
        <span>
          Opportunity score combines emerging score (35%), inverse concentration (25%), growth consistency (20%), and keyword breadth (20%). It is an analytical signal, not commercial career advice.
        </span>
      </div>
    </div>
  );
}
