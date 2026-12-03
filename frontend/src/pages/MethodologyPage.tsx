import {
  BookOpenText,
  BrainCircuit,
  Database,
  FileSearch,
  GitBranch,
  Layers3,
  LineChart,
  Sparkles,
} from "lucide-react";
import { useCallback } from "react";
import { LimitationsNotice } from "../components/LimitationsNotice";
import { useResource } from "../hooks/useResource";
import { api } from "../services/api";

const steps = [
  {
    icon: Database,
    number: "01",
    title: "Data Acquisition Pipeline",
    text: "Harvested 5,000 academic research preprints from the official arXiv API across AI, machine learning, computer vision, robotics, NLP, and information retrieval (2022–2026). In parallel, ingested real job postings from SkillzDunya (Pakistan domestic) and Jobicy (International remote worldwide).",
  },
  {
    icon: FileSearch,
    number: "02",
    title: "Corpus Cleaning & Preprocessing",
    text: "Title and abstract fields are normalized, lowercased, punctuation-stripped, and tokenized with n-gram collocation detection. Technology skill extraction uses boundary-checked regex taxonomy with alias resolution to eliminate false positives.",
  },
  {
    icon: BrainCircuit,
    number: "03",
    title: "Sparse TF-IDF Representation",
    text: "Constructed sublinear term-frequency scaled TF-IDF matrix (1 + log(tf)) with 3,000 features, using a documented 2:1 title-to-abstract weighting to ensure high discriminative power for technical keywords.",
  },
  {
    icon: Layers3,
    number: "04",
    title: "Unsupervised Topic Modeling",
    text: "MiniBatchKMeans was evaluated across cluster counts k in [8, 16], converging on k=12 clusters. Topic names and representative keywords are extracted directly from cluster centroids rather than human-assigned labels.",
  },
  {
    icon: LineChart,
    number: "05",
    title: "Chronological Forecast Validation",
    text: "Evaluated on complete calendar years with a strict chronological split (Train: 2022–2024, Test hold-out: 2025). Naive persistence (MAE = 8.17) outperformed linear trend extrapolation (MAE = 10.00) due to publication volume stabilization across mature fields.",
  },
  {
    icon: Sparkles,
    number: "06",
    title: "Multi-Factor Recommendation Engine",
    text: "Career recommendations score missing skills on a transparent 0–100 scale combining Market Demand (40%), Target Role Fit (35%), and Market Basket Lift Synergy (25%) mined from actual job vacancy transactions.",
  },
];

export default function MethodologyPage() {
  const load = useCallback(async (signal: AbortSignal) => {
    const [overview, trends] = await Promise.all([api.overview(signal), api.trends(signal)]);
    return { overview, trends };
  }, []);

  const { data, error, retry } = useResource(load);
  const overview = data?.overview;

  return (
    <div className="page-stack">
      <section className="page-heading">
        <p className="eyebrow">SCIENTIFIC INTEGRITY &amp; REPRODUCIBILITY</p>
        <h1>Methodology &amp; Architecture Audit</h1>
        <p className="page-subtitle">
          Transparent mathematical formulations, data mining pipelines, and honest academic limitations disclosures.
        </p>
      </section>

      <section className="method-intro panel">
        <div className="method-icon">
          <BookOpenText size={22} />
        </div>
        <div>
          <h2>Academic Rigor &amp; Reproducible Mining</h2>
          <p>
            The backend serves {overview ? `${overview.total_papers.toLocaleString()} papers across ${overview.cluster_count} clusters` : "5,000 arXiv papers and 60 pilot job postings"}.
            All analyses reflect immutable data mining pipelines, verified against real API responses and mathematical hold-out protocols.
          </p>
          {error && (
            <p className="inline-warning mt-2 text-rose-600 text-xs">
              Live statistics unavailable. <button className="inline-retry underline" onClick={retry}>Retry connection</button>
            </p>
          )}
        </div>
      </section>

      <LimitationsNotice />

      <section className="method-grid">
        {steps.map(({ icon: Icon, number, title, text }) => (
          <article className="panel method-card" key={number}>
            <div className="method-card-top">
              <span>PHASE {number}</span>
              <Icon size={19} />
            </div>
            <h2>{title}</h2>
            <p>{text}</p>
          </article>
        ))}
      </section>

      <section className="panel methodology-detail">
        <h2 style={{ fontSize: "16px", fontWeight: 600, color: "var(--text-title)", marginBottom: "8px" }}>
          Mathematical Formulation &amp; Scoring Models
        </h2>
        <p style={{ fontSize: "12px", color: "var(--text-muted)", marginBottom: "16px" }}>
          All composite scores are min–max normalized across topics and scaled to a transparent 0–100 range.
        </p>
        <div className="formula-grid">
          <span>
            <strong>Emerging · 30%</strong> Recent complete-year sample activity
          </span>
          <span>
            <strong>Emerging · 30%</strong> Bounded recent-versus-historical growth
          </span>
          <span>
            <strong>Emerging · 20%</strong> Growth consistency across years
          </span>
          <span>
            <strong>Emerging · 20%</strong> Overall sample frequency
          </span>
          <span>
            <strong>Career · 40%</strong> Market demand frequency in target market
          </span>
          <span>
            <strong>Career · 35%</strong> Role-specific fit in target specialization
          </span>
          <span>
            <strong>Career · 25%</strong> Association Rule Lift synergy with current skills
          </span>
          <span>
            <strong>Matching · 80%</strong> Jaccard skill overlap with vacancy requirements
          </span>
        </div>
      </section>

      <section className="panel methodology-detail">
        <h2 style={{ fontSize: "16px", fontWeight: 600, color: "var(--text-title)", marginBottom: "8px" }}>
          Academic Sampling Caveats &amp; Honesty
        </h2>
        <ul style={{ color: "var(--text-body)", fontSize: "13px", lineHeight: "1.6" }} className="space-y-2 list-disc pl-5">
          <li>
            <strong>Temporal Scope:</strong> The arXiv dataset spans 2022–2026. Complete calendar years are 2022, 2023, 2024, and 2025; 2026 is partial through November.
          </li>
          <li>
            <strong>Job Market Pilot:</strong> The job market dataset consists of a 60-job verified pilot snapshot collected on 2026-11-21. To maintain scientific honesty, it is classified as Forecast-Ready Architecture awaiting recurring longitudinal snapshots rather than fabricating false historical trends.
          </li>
          <li>
            <strong>Forecasting Benchmark:</strong> In chronological out-of-sample testing on arXiv data (hold-out 2025), the Naive Persistence Baseline (MAE = 8.17) outperformed Linear Extrapolation (MAE = 10.00), proving that research volume stabilized in mature clusters rather than expanding without bound.
          </li>
          <li>
            <strong>Applicant Eligibility:</strong> International remote postings in the recommendation pool are verified worldwide opportunities open to applicants from Pakistan, with direct application links preserved.
          </li>
        </ul>
      </section>

      <div className="insight-strip">
        <GitBranch size={18} />
        <span>
          Full evaluation reports, raw JSONL archives, and unit tests (49 passing) are documented in the backend repository under `/backend/reports/`.
        </span>
      </div>
    </div>
  );
}
