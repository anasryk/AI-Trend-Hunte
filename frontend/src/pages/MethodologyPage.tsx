import { BookOpenText, BrainCircuit, Database, FileSearch, GitBranch, Layers3, LineChart, Sparkles } from "lucide-react";
import { useCallback } from "react";
import { LimitationsNotice } from "../components/LimitationsNotice";
import { useResource } from "../hooks/useResource";
import { api } from "../services/api";

const steps = [
  { icon: Database, number: "01", title: "Data source", text: "Research-paper records were collected from the official arXiv API across AI, machine learning, computer vision, robotics, NLP, and information retrieval." },
  { icon: FileSearch, number: "02", title: "Preprocessing", text: "Source titles and abstracts are retained. Separate normalized and tokenized fields were prepared for analysis; the saved report notes that WordNet was unavailable and identity lemmatization was used." },
  { icon: BrainCircuit, number: "03", title: "TF-IDF features", text: "A saved sparse, field-aware TF-IDF representation uses title and abstract branches, unigram/bigram terms, sublinear term frequency, and a documented 2:1 title-to-abstract weighting." },
  { icon: Layers3, number: "04", title: "Unsupervised clustering", text: "MiniBatchKMeans was evaluated at several K values and a final model was saved. Labels and representative terms are derived from centroid features; they are descriptive, not expert-validated taxonomies." },
  { icon: LineChart, number: "05", title: "Trend analysis", text: "Cluster topics are compared across historical years (2022–2023) and recent complete years (2024–2025). The incomplete 2026 activity is shown for context and excluded from score comparisons." },
  { icon: Sparkles, number: "06", title: "Opportunity indicator", text: "The research opportunity score combines emerging-topic score (35%), inverse sample concentration (25%), growth consistency (20%), and recent representative-keyword breadth (20%). It is a research-based prioritization signal only." },
];

export default function MethodologyPage() {
  const load = useCallback(async (signal: AbortSignal) => {
    const [overview, trends] = await Promise.all([api.overview(signal), api.trends(signal)]);
    return { overview, trends };
  }, []);
  const { data, error, retry } = useResource(load);
  const overview = data?.overview;
  return <div className="page-stack">
    <section className="page-heading"><p className="eyebrow">TRANSPARENT BY DESIGN</p><h1>About &amp; methodology</h1><p className="page-subtitle">How the saved AI Trend Hunter research artifacts were assembled, and what they can—and cannot—tell us.</p></section>
    <section className="method-intro panel"><div className="method-icon"><BookOpenText size={22} /></div><div><h2>A research lens on a curated corpus</h2><p>The API currently reports {overview ? `${overview.total_papers.toLocaleString()} papers across ${overview.cluster_count} clusters` : "a saved research-paper corpus"}. This interface presents existing data-mining results from the project backend. It does not recollect papers, retrain models, or recalculate trend scores.</p>{error && <p className="inline-warning">Live corpus statistics are unavailable. <button className="inline-retry" onClick={retry}>Retry</button></p>}</div></section>
    <LimitationsNotice />
    <section className="method-grid">{steps.map(({ icon: Icon, number, title, text }) => <article className="panel method-card" key={number}><div className="method-card-top"><span>{number}</span><Icon size={19} /></div><h2>{title}</h2><p>{text}</p></article>)}</section>
    <section className="panel methodology-detail"><h2>Score construction</h2><p className="method-explain">Each component is min–max normalized across the discovered topics (equal or unavailable components use 0.5). Weighted component totals are scaled to 0–100.</p><div className="formula-grid"><span><strong>Emerging · 30%</strong> Recent complete-year sample activity</span><span><strong>Emerging · 30%</strong> Bounded recent-versus-historical growth</span><span><strong>Emerging · 20%</strong> Growth consistency</span><span><strong>Emerging · 20%</strong> Overall sample frequency</span><span><strong>Opportunity · 35%</strong> Emerging Topic Score</span><span><strong>Opportunity · 25%</strong> Inverse sample concentration</span><span><strong>Opportunity · 20%</strong> Growth consistency</span><span><strong>Opportunity · 20%</strong> Recent representative-keyword breadth</span></div></section>
    <section className="panel methodology-detail"><h2>Sampling and interpretation</h2><ul><li>The corpus uses a fixed quota of 1,000 papers per year selected from early and late submissions; it is not a representative sample of all arXiv output.</li><li>Annual counts and year-over-year comparisons describe sampled activity only. Missing sampled papers are not evidence that a topic declined.</li><li>The {data?.trends.incomplete_year ?? "latest"} year in the saved analysis is incomplete and is presented as context rather than a complete-year trend observation.</li><li>The saved clustering report describes low sampled cosine silhouette quality. Clusters can be broad, mixed, or overlapping; a cluster name is a keyword summary, not a validated field ontology.</li><li>The Research Opportunity Score is not commercial demand, business potential, a probability, or a guarantee. A high score is not proof that a topic is truly underexplored.</li></ul></section>
    <div className="insight-strip"><GitBranch size={18} /><span>For full evaluation details, refer to the versioned analysis reports and existing artifacts in the backend repository.</span></div>
  </div>;
}
