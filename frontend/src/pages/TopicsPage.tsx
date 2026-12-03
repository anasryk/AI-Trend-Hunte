import { useCallback } from "react";
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { Layers3 } from "lucide-react";
import { EmptyState, ErrorState, LoadingState } from "../components/States";
import { ScoreBar } from "../components/ScoreBar";
import { useResource } from "../hooks/useResource";
import { api } from "../services/api";
import type { ClusterList, TopicList } from "../types/api";

const PRIMARY_BLUE = "#2563eb";
const SUCCESS_GREEN = "#059669";

export default function TopicsPage() {
  const load = useCallback(async (signal: AbortSignal) => {
    const [clusters, topics] = await Promise.all([api.clusters(signal), api.topics(signal)]);
    return { clusters, topics };
  }, []);

  const { data, error, loading, retry } = useResource<{ clusters: ClusterList; topics: TopicList }>(load);

  if (loading) return <LoadingState label="Loading discovered topic clusters..." />;
  if (error || !data) return <ErrorState message={error || "Cluster data is unavailable."} retry={retry} />;

  const clusters = data.clusters.clusters.map((cluster) => ({
    ...cluster,
    representative_keywords:
      data.topics.topics.find((topic) => topic.cluster_id === cluster.cluster_id)
        ?.representative_keywords ?? cluster.representative_keywords,
  }));

  const comparisonData = clusters.map((c) => ({
    name: `C${c.cluster_id.toString().padStart(2, "0")}`,
    fullName: c.cluster_name,
    emerging: Number(c.emerging_topic_score.toFixed(1)),
    opportunity: Number(c.research_opportunity_score.toFixed(1)),
    papers: c.paper_count,
  }));

  return (
    <div className="page-stack">
      <section className="page-heading">
        <p className="eyebrow">UNSUPERVISED TOPIC CLUSTERING</p>
        <h1>AI Research Topics &amp; Clusters</h1>
        <p className="page-subtitle">
          {data.topics.total} MiniBatchKMeans clusters (k = 12) discovered from 5,000 arXiv AI/ML preprints, summarized by centroid terms.
        </p>
      </section>

      <div className="insight-strip">
        <Layers3 size={18} />
        <span>
          Cluster designations are algorithmic descriptors derived from TF-IDF centroid keywords rather than manual editorial categories.
        </span>
      </div>

      <div className="dashboard-grid">
        {/* Chart 1: Cluster Volume Distribution */}
        <section className="panel">
          <div className="panel-heading">
            <div>
              <h2>Cluster Corpus Distribution</h2>
              <p>
                {data.clusters.total_papers.toLocaleString()} papers partitioned across {data.clusters.total_clusters} semantic clusters
              </p>
            </div>
            <span className="subtle-badge">k = 12 Clusters</span>
          </div>
          <div className="chart-wrap chart-medium">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={clusters} margin={{ left: -10, right: 12, top: 8, bottom: 8 }}>
                <CartesianGrid stroke="rgba(255, 255, 255, 0.08)" vertical={false} />
                <XAxis
                  dataKey="cluster_id"
                  tickFormatter={(value) => `C${value}`}
                  tickLine={false}
                  axisLine={false}
                  tick={{ fill: "#94a3b8", fontSize: 11 }}
                />
                <YAxis tickLine={false} axisLine={false} tick={{ fill: "#94a3b8", fontSize: 11 }} />
                <Tooltip
                  formatter={(value) => [Number(value).toLocaleString(), "Papers"]}
                  labelFormatter={(value) => {
                    const c = clusters.find((item) => item.cluster_id === value);
                    return c ? `Cluster ${value} · ${c.cluster_name}` : `Cluster ${value}`;
                  }}
                  cursor={{ fill: "rgba(37, 99, 235, 0.04)" }}
                />
                <Bar dataKey="paper_count" fill={PRIMARY_BLUE} radius={[4, 4, 0, 0]} barSize={22} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </section>

        {/* Chart 2: Emerging Momentum vs Opportunity Score */}
        <section className="panel">
          <div className="panel-heading">
            <div>
              <h2>Momentum vs. Opportunity Score</h2>
              <p>Emerging research trajectory (0–100) vs. academic gap potential (0–100)</p>
            </div>
            <span className="subtle-badge">Dual-Metric Evaluation</span>
          </div>
          <div className="chart-wrap chart-medium">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={comparisonData} margin={{ left: -10, right: 12, top: 8, bottom: 8 }}>
                <CartesianGrid stroke="rgba(255, 255, 255, 0.08)" vertical={false} />
                <XAxis
                  dataKey="name"
                  tickLine={false}
                  axisLine={false}
                  tick={{ fill: "#94a3b8", fontSize: 11 }}
                />
                <YAxis domain={[0, 100]} tickLine={false} axisLine={false} tick={{ fill: "#94a3b8", fontSize: 11 }} />
                <Tooltip
                  formatter={(value, name) => [
                    `${value} / 100`,
                    name === "emerging" ? "Emerging Momentum" : "Opportunity Score",
                  ]}
                  labelFormatter={(name) => {
                    const c = comparisonData.find((item) => item.name === name);
                    return c ? `${c.name} · ${c.fullName}` : name;
                  }}
                  cursor={{ fill: "rgba(37, 99, 235, 0.04)" }}
                />
                <Legend
                  formatter={(value) => (value === "emerging" ? "Emerging Momentum" : "Opportunity Score")}
                  iconType="circle"
                  wrapperStyle={{ fontSize: "11px", paddingTop: "4px" }}
                />
                <Bar name="emerging" dataKey="emerging" fill={PRIMARY_BLUE} radius={[3, 3, 0, 0]} barSize={12} />
                <Bar name="opportunity" dataKey="opportunity" fill={SUCCESS_GREEN} radius={[3, 3, 0, 0]} barSize={12} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </section>
      </div>

      <section className="cluster-grid">
        {clusters.map((cluster) => (
          <article className="panel cluster-card" key={cluster.cluster_id}>
            <div>
              <div className="cluster-heading">
                <span className="cluster-number">C{cluster.cluster_id.toString().padStart(2, "0")}</span>
                <span className="cluster-count">{cluster.paper_count.toLocaleString()} papers</span>
              </div>
              <h2>{cluster.cluster_name}</h2>
              <p className="topic-name">{cluster.topic_name}</p>
              <div className="keyword-list">
                {cluster.representative_keywords.map((keyword) => (
                  <span className="chip" key={keyword}>
                    {keyword}
                  </span>
                ))}
              </div>
            </div>
            <div>
              <div className="cluster-stats">
                <span>{cluster.sample_share_percent.toFixed(2)}% of sample</span>
                <span>
                  {cluster.recent_paper_count.toLocaleString()} recent · {cluster.historical_paper_count.toLocaleString()} historical
                </span>
              </div>
              <ScoreBar label="Emerging Topic Momentum" score={cluster.emerging_topic_score} />
              <ScoreBar label="Research Opportunity Score" score={cluster.research_opportunity_score} tone="green" />
            </div>
          </article>
        ))}
      </section>

      {!clusters.length && (
        <EmptyState title="No clusters available" message="The API returned no saved cluster summaries." />
      )}
    </div>
  );
}
