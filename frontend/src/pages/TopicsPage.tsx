import { useCallback } from "react";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { Layers3 } from "lucide-react";
import { EmptyState, ErrorState, LoadingState } from "../components/States";
import { ScoreBar } from "../components/ScoreBar";
import { useResource } from "../hooks/useResource";
import { api } from "../services/api";
import type { ClusterList, TopicList } from "../types/api";

export default function TopicsPage() {
  const load = useCallback(async (signal: AbortSignal) => {
    const [clusters, topics] = await Promise.all([api.clusters(signal), api.topics(signal)]);
    return { clusters, topics };
  }, []);
  const { data, error, loading, retry } = useResource<{ clusters: ClusterList; topics: TopicList }>(load);
  if (loading) return <LoadingState label="Loading saved topic clusters" />;
  if (error || !data) return <ErrorState message={error || "Cluster data is unavailable."} retry={retry} />;
  const clusters = data.clusters.clusters.map((cluster) => ({
    ...cluster,
    representative_keywords: data.topics.topics.find((topic) => topic.cluster_id === cluster.cluster_id)?.representative_keywords ?? cluster.representative_keywords,
  }));
  return <div className="page-stack">
    <section className="page-heading"><p className="eyebrow">UNSUPERVISED GROUPS</p><h1>AI topics &amp; clusters</h1><p className="page-subtitle">{data.topics.total} saved MiniBatchKMeans clusters, described by their observed representative terms.</p></section>
    <div className="insight-strip"><Layers3 size={18} /><span>Names are concise descriptors derived from cluster terms—not editorial topic claims. Clustering quality is exploratory; groups may be broad or overlapping.</span></div>
    <section className="panel chart-panel"><div className="panel-heading"><div><h2>Cluster distribution</h2><p>{data.clusters.total_papers.toLocaleString()} papers assigned across {data.clusters.total_clusters} clusters</p></div></div><div className="chart-wrap chart-distribution"><ResponsiveContainer width="100%" height="100%"><BarChart data={clusters} margin={{ left: 0, right: 12, top: 8, bottom: 8 }}><CartesianGrid stroke="#eef1f5" vertical={false} /><XAxis dataKey="cluster_id" tickFormatter={(value) => `C${value}`} tickLine={false} axisLine={false} tick={{ fill: "#64748b", fontSize: 11 }} /><YAxis tickLine={false} axisLine={false} tick={{ fill: "#8290a4", fontSize: 11 }} /><Tooltip formatter={(value) => [Number(value).toLocaleString(), "Papers"]} labelFormatter={(value) => `Cluster ${value}`} /><Bar dataKey="paper_count" fill="#3978e8" radius={[5, 5, 0, 0]} barSize={30} /></BarChart></ResponsiveContainer></div></section>
    <section className="cluster-grid">{clusters.map((cluster) => <article className="panel cluster-card" key={cluster.cluster_id}><div className="cluster-heading"><span className="cluster-number">C{cluster.cluster_id.toString().padStart(2, "0")}</span><span className="cluster-count">{cluster.paper_count.toLocaleString()} papers</span></div><h2>{cluster.cluster_name}</h2><p className="topic-name">{cluster.topic_name}</p><div className="keyword-list">{cluster.representative_keywords.map((keyword) => <span className="chip" key={keyword}>{keyword}</span>)}</div><div className="cluster-stats"><span>{cluster.sample_share_percent.toFixed(2)}% of sample</span><span>{cluster.recent_paper_count.toLocaleString()} recent · {cluster.historical_paper_count.toLocaleString()} historical</span></div><ScoreBar label="Emerging topic" score={cluster.emerging_topic_score} /><ScoreBar label="Research opportunity" score={cluster.research_opportunity_score} tone="green" /></article>)}</section>
    {!clusters.length && <EmptyState title="No clusters available" message="The API returned no saved cluster summaries." />}
  </div>;
}
