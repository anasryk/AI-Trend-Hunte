import { useEffect, useMemo, useState } from "react";
import {
  Award,
  BarChart3,
  Briefcase,
  Building2,
  CheckCircle2,
  Database,
  ExternalLink,
  Globe2,
  HelpCircle,
  Layers,
  MapPin,
  Plus,
  RefreshCw,
  Sparkles,
  Target,
  TrendingUp,
  X,
} from "lucide-react";
import {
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
import { api, errorMessage } from "../services/api";
import type {
  AssociationRulesResponse,
  JobMatch,
  MarketSkillsReport,
  PredictiveReport,
  ProfileRequest,
  RecommendationResponse,
} from "../types/career";
import { EmptyState, ErrorState, LoadingState } from "../components/States";
import { MetricCard } from "../components/MetricCard";
import { ScoreBar } from "../components/ScoreBar";

const POPULAR_SKILLS = [
  "Python",
  "JavaScript",
  "TypeScript",
  "React",
  "Node.js",
  "SQL",
  "AWS",
  "Docker",
  "Kubernetes",
  "PostgreSQL",
  "Linux",
  "Go",
  "Git",
  "Machine Learning",
  "PyTorch",
];

const ROLES = [
  "All",
  "Software Engineer / Developer",
  "Data & AI / ML Specialist",
  "DevOps & Infrastructure",
  "Support & Operations",
];

const PRIMARY_BLUE = "#2563eb";
const ORANGE_ACCENT = "#ea580c";
const SUCCESS_GREEN = "#059669";

export default function CareerPage() {
  const [activeTab, setActiveTab] = useState<
    "recommend" | "market" | "rules" | "jobs" | "predictive"
  >("recommend");

  // Profile Form State
  const [currentSkills, setCurrentSkills] = useState<string[]>(["Python", "SQL"]);
  const [skillInput, setSkillInput] = useState("");
  const [experienceLevel, setExperienceLevel] = useState("Mid-Level");
  const [targetRole, setTargetRole] = useState("Software Engineer / Developer");
  const [preferredMarket, setPreferredMarket] = useState<
    "both" | "pakistan_local" | "international_remote"
  >("both");
  const [careerGoal, setCareerGoal] = useState("Improve employability");

  // Data States
  const [recsLoading, setRecsLoading] = useState(false);
  const [recsError, setRecsError] = useState<string | null>(null);
  const [recsData, setRecsData] = useState<RecommendationResponse | null>(null);

  const [marketLoading, setMarketLoading] = useState(false);
  const [marketError, setMarketError] = useState<string | null>(null);
  const [marketData, setMarketData] = useState<MarketSkillsReport | null>(null);

  const [rulesLoading, setRulesLoading] = useState(false);
  const [rulesError, setRulesError] = useState<string | null>(null);
  const [rulesData, setRulesData] = useState<AssociationRulesResponse | null>(null);
  const [minLift, setMinLift] = useState(1.0);

  const [jobsLoading, setJobsLoading] = useState(false);
  const [jobsError, setJobsError] = useState<string | null>(null);
  const [jobsList, setJobsList] = useState<JobMatch[]>([]);

  const [predLoading, setPredLoading] = useState(false);
  const [predError, setPredError] = useState<string | null>(null);
  const [predData, setPredData] = useState<PredictiveReport | null>(null);

  // Fetch recommendations with active profile
  const fetchRecommendations = async (
    skillsToUse = currentSkills,
    roleToUse = targetRole,
    marketToUse = preferredMarket,
    expToUse = experienceLevel,
    goalToUse = careerGoal
  ) => {
    setRecsLoading(true);
    setRecsError(null);
    try {
      const payload: ProfileRequest = {
        current_skills: skillsToUse,
        experience_level: expToUse,
        target_role: roleToUse,
        preferred_market: marketToUse,
        career_goal: goalToUse,
        top_k: 10,
      };
      const res = await api.careerRecommend(payload);
      setRecsData(res);
    } catch (err) {
      setRecsError(errorMessage(err));
    } finally {
      setRecsLoading(false);
    }
  };

  // Fetch matching real vacancies
  const fetchJobs = async (
    skillsToUse = currentSkills,
    roleToUse = targetRole,
    marketToUse = preferredMarket
  ) => {
    setJobsLoading(true);
    setJobsError(null);
    try {
      const res = await api.careerMatchJobs({
        user_skills: skillsToUse,
        target_role: roleToUse,
        preferred_market: marketToUse,
        min_match_score: 0,
        top_k: 25,
      });
      setJobsList(res.matches);
    } catch (err) {
      setJobsError(errorMessage(err));
    } finally {
      setJobsLoading(false);
    }
  };

  const fetchMarket = async () => {
    if (marketData) return;
    setMarketLoading(true);
    setMarketError(null);
    try {
      const res = await api.careerSkills();
      setMarketData(res);
    } catch (err) {
      setMarketError(errorMessage(err));
    } finally {
      setMarketLoading(false);
    }
  };

  const fetchRules = async () => {
    setRulesLoading(true);
    setRulesError(null);
    try {
      const res = await api.careerRules({ min_lift: minLift });
      setRulesData(res);
    } catch (err) {
      setRulesError(errorMessage(err));
    } finally {
      setRulesLoading(false);
    }
  };

  const fetchPredictive = async () => {
    if (predData) return;
    setPredLoading(true);
    setPredError(null);
    try {
      const res = await api.careerTrends();
      setPredData(res);
    } catch (err) {
      setPredError(errorMessage(err));
    } finally {
      setPredLoading(false);
    }
  };

  // DYNAMIC RE-CALCULATION: Automatically update recommendations & jobs whenever role or market changes!
  useEffect(() => {
    fetchRecommendations(currentSkills, targetRole, preferredMarket, experienceLevel, careerGoal);
    fetchJobs(currentSkills, targetRole, preferredMarket);
  }, [targetRole, preferredMarket, experienceLevel, careerGoal]);

  const handleAddSkill = (skillToAdd: string) => {
    const trimmed = skillToAdd.trim();
    if (!trimmed) return;
    if (!currentSkills.some((s) => s.toLowerCase() === trimmed.toLowerCase())) {
      const updated = [...currentSkills, trimmed];
      setCurrentSkills(updated);
      fetchRecommendations(updated, targetRole, preferredMarket, experienceLevel, careerGoal);
      fetchJobs(updated, targetRole, preferredMarket);
    }
    setSkillInput("");
  };

  const handleRemoveSkill = (skillToRemove: string) => {
    const updated = currentSkills.filter((s) => s.toLowerCase() !== skillToRemove.toLowerCase());
    setCurrentSkills(updated);
    fetchRecommendations(updated, targetRole, preferredMarket, experienceLevel, careerGoal);
    fetchJobs(updated, targetRole, preferredMarket);
  };

  const handleProfileSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (skillInput.trim()) {
      handleAddSkill(skillInput);
    } else {
      fetchRecommendations(currentSkills, targetRole, preferredMarket, experienceLevel, careerGoal);
      fetchJobs(currentSkills, targetRole, preferredMarket);
    }
  };

  // Dynamically compute quick add suggestions based on recommendations, popular skills, and market demand
  const quickSuggestions = useMemo(() => {
    const pool = [
      ...(recsData?.recommendations.map((r) => r.skill) ?? []),
      ...POPULAR_SKILLS,
      ...(marketData?.top_skills.map((s) => s.skill) ?? []),
    ];
    const seen = new Set<string>();
    const filtered: string[] = [];
    for (const skill of pool) {
      const lower = skill.toLowerCase();
      if (!seen.has(lower) && !currentSkills.some((c) => c.toLowerCase() === lower)) {
        seen.add(lower);
        filtered.push(skill);
      }
    }
    return filtered.slice(0, 8);
  }, [currentSkills, recsData, marketData]);

  // Prepare recommendation ranking chart data
  const recsChartData = (recsData?.recommendations ?? []).slice(0, 7).map((r) => ({
    name: r.skill,
    score: r.score,
    demand: r.demand_component,
    roleFit: r.role_component,
    priority: r.learning_priority,
  }));

  // Prepare market comparison chart data
  const marketChartData = (marketData?.top_skills ?? []).slice(0, 8).map((s) => ({
    skill: s.skill,
    domestic: s.pakistan_count ?? 0,
    remote: s.remote_count ?? 0,
  }));

  // Prepare association rules chart data
  const rulesChartData = (rulesData?.rules ?? []).slice(0, 6).map((r) => ({
    pair: `${r.antecedent} → ${r.consequent}`,
    lift: r.lift,
    confidence: Math.round(r.confidence * 100),
  }));

  return (
    <div className="page-stack">
      {/* Hero Header */}
      <section className="page-heading heading-row">
        <div>
          <p className="eyebrow">CAREER INTELLIGENCE ENGINE</p>
          <h1>Personalized Tech Career Advisor</h1>
          <p className="page-subtitle">
            Evidence-backed skill recommendations, cross-market demand comparisons, and verified vacancy matching
            connecting academic AI velocity with Pakistan domestic and international remote jobs.
          </p>
        </div>
        <div className="flex gap-3 items-center">
          <button
            className="button button-primary"
            onClick={() => fetchRecommendations()}
            disabled={recsLoading}
          >
            <RefreshCw size={15} className={recsLoading ? "spin" : ""} />
            <span>Recalculate Advisor</span>
          </button>
        </div>
      </section>

      {/* Navigation Tabs */}
      <div className="tab-bar">
        <button
          className={`tab-item ${activeTab === "recommend" ? "active" : ""}`}
          onClick={() => setActiveTab("recommend")}
        >
          <Sparkles size={16} />
          <span>Skill Recommendations</span>
        </button>
        <button
          className={`tab-item ${activeTab === "market" ? "active" : ""}`}
          onClick={() => {
            setActiveTab("market");
            fetchMarket();
          }}
        >
          <Globe2 size={16} />
          <span>Market Comparison</span>
        </button>
        <button
          className={`tab-item ${activeTab === "rules" ? "active" : ""}`}
          onClick={() => {
            setActiveTab("rules");
            fetchRules();
          }}
        >
          <Layers size={16} />
          <span>Skill Association Mining</span>
        </button>
        <button
          className={`tab-item ${activeTab === "jobs" ? "active" : ""}`}
          onClick={() => {
            setActiveTab("jobs");
            if (jobsList.length === 0) fetchJobs();
          }}
        >
          <Briefcase size={16} />
          <span>Real Job Matches ({jobsList.length})</span>
        </button>
        <button
          className={`tab-item ${activeTab === "predictive" ? "active" : ""}`}
          onClick={() => {
            setActiveTab("predictive");
            fetchPredictive();
          }}
        >
          <TrendingUp size={16} />
          <span>Predictive Momentum</span>
        </button>
      </div>

      {/* TAB 1: RECOMMENDATIONS */}
      {activeTab === "recommend" && (
        <div className="career-grid">
          {/* Left Column: Profile Form */}
          <div className="panel">
            <div className="panel-heading">
              <div className="panel-title-wrap">
                <Target size={18} className="panel-icon" />
                <h2>Your Career Profile</h2>
              </div>
              <span className="subtle-badge">Live Filter</span>
            </div>

            <form onSubmit={handleProfileSubmit} className="form-stack">
              <div className="form-group">
                <label className="form-label">
                  <span>Current Skills Inventory</span>
                  <span className="form-hint">({currentSkills.length} selected)</span>
                </label>
                <div className="tag-input-box">
                  <div className="tag-chips-wrap">
                    {currentSkills.map((skill) => (
                      <span key={skill} className="skill-chip">
                        {skill}
                        <button
                          type="button"
                          onClick={() => handleRemoveSkill(skill)}
                          className="chip-remove"
                          aria-label={`Remove ${skill}`}
                        >
                          <X size={13} />
                        </button>
                      </span>
                    ))}
                  </div>
                  <div className="tag-input-row">
                    <input
                      type="text"
                      className="input"
                      placeholder="Add tech skill (e.g. Docker, React, AWS)..."
                      value={skillInput}
                      onChange={(e) => setSkillInput(e.target.value)}
                      onKeyDown={(e) => {
                        if (e.key === "Enter") {
                          e.preventDefault();
                          handleAddSkill(skillInput);
                        }
                      }}
                    />
                    <button
                      type="button"
                      className="button button-secondary sm"
                      onClick={() => handleAddSkill(skillInput)}
                    >
                      Add
                    </button>
                  </div>
                </div>

                <div className="quick-skills-box">
                  <span className="quick-skills-label">Quick add suggestions:</span>
                  <div className="quick-skills-chips">
                    {quickSuggestions.map((ps) => (
                      <button
                        key={ps}
                        type="button"
                        className="quick-chip"
                        onClick={() => handleAddSkill(ps)}
                      >
                        + {ps}
                      </button>
                    ))}
                  </div>
                </div>
              </div>

              <div className="form-row">
                <div className="form-group">
                  <label className="form-label">Experience Level</label>
                  <select
                    className="select"
                    value={experienceLevel}
                    onChange={(e) => setExperienceLevel(e.target.value)}
                  >
                    <option value="Entry / Junior">Entry / Junior (0-2 yrs)</option>
                    <option value="Mid-Level">Mid-Level (2-5 yrs)</option>
                    <option value="Senior / Lead">Senior / Lead (5+ yrs)</option>
                  </select>
                </div>

                <div className="form-group">
                  <label className="form-label">Target Role</label>
                  <select
                    className="select"
                    value={targetRole}
                    onChange={(e) => setTargetRole(e.target.value)}
                  >
                    {ROLES.map((r) => (
                      <option key={r} value={r}>
                        {r}
                      </option>
                    ))}
                  </select>
                </div>
              </div>

              <div className="form-row">
                <div className="form-group">
                  <label className="form-label">Preferred Market</label>
                  <select
                    className="select"
                    value={preferredMarket}
                    onChange={(e) =>
                      setPreferredMarket(
                        e.target.value as "both" | "pakistan_local" | "international_remote"
                      )
                    }
                  >
                    <option value="both">Both Markets (All Vacancies)</option>
                    <option value="international_remote">International Remote (Worldwide)</option>
                    <option value="pakistan_local">Pakistan Domestic Market</option>
                  </select>
                </div>

                <div className="form-group">
                  <label className="form-label">Primary Career Goal</label>
                  <select
                    className="select"
                    value={careerGoal}
                    onChange={(e) => setCareerGoal(e.target.value)}
                  >
                    <option value="Improve employability">Maximize Employability</option>
                    <option value="Transition to remote">Transition to Remote</option>
                    <option value="Specialize in AI">Specialize in AI / ML</option>
                    <option value="Promotion to Senior">Advance to Senior Role</option>
                  </select>
                </div>
              </div>

              <button type="submit" className="button button-primary block" disabled={recsLoading}>
                <Sparkles size={16} />
                <span>Update Skill Recommendations</span>
              </button>
            </form>

            {recsData && (
              <div className="scoring-formula-box">
                <div className="formula-header">
                  <HelpCircle size={14} />
                  <span>Transparent Multi-Factor Scoring Formula</span>
                </div>
                <p className="formula-text">{recsData.scoring_formula}</p>
              </div>
            )}
          </div>

          {/* Right Column: Recommendations Results & Chart */}
          <div className="panel">
            <div className="panel-heading">
              <div className="panel-title-wrap">
                <Award size={18} className="panel-icon" />
                <h2>Personalized Skill Recommendations</h2>
              </div>
              {recsData && (
                <span className="badge highlight">
                  {recsData.recommendations.length} Recommended Skills
                </span>
              )}
            </div>

            {/* Recommendation Score Ranking Chart */}
            {recsChartData.length > 0 && !recsLoading && (
              <div className="panel" style={{ marginBottom: "18px", padding: "16px 18px" }}>
                <div className="panel-heading" style={{ marginBottom: "10px" }}>
                  <div className="panel-title-wrap">
                    <BarChart3 size={15} className="panel-icon" />
                    <div>
                      <h4 style={{ fontSize: "13px", fontWeight: 650, color: "var(--text-title)", margin: 0 }}>
                        Top Skill Recommendation Scores
                      </h4>
                      <p style={{ fontSize: "11px", color: "var(--text-muted)", margin: "2px 0 0" }}>
                        Composite priority ranking (0–100) based on market demand, role fit, and affinity
                      </p>
                    </div>
                  </div>
                  <span className="subtle-badge">Score Breakdown</span>
                </div>
                <div className="chart-wrap" style={{ height: "140px" }}>
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={recsChartData} margin={{ left: -15, right: 10, top: 4, bottom: 0 }}>
                      <CartesianGrid stroke="rgba(255, 255, 255, 0.08)" vertical={false} />
                      <XAxis dataKey="name" tickLine={false} axisLine={false} tick={{ fill: "#cbd5e1", fontSize: 11, fontWeight: 500 }} />
                      <YAxis domain={[0, 100]} tickLine={false} axisLine={false} tick={{ fill: "#94a3b8", fontSize: 10 }} />
                      <Tooltip formatter={(val) => [`${val} / 100`, "Recommendation Score"]} />
                      <Bar dataKey="score" radius={[4, 4, 0, 0]} barSize={22}>
                        {recsChartData.map((entry, index) => (
                          <Cell
                            key={entry.name}
                            fill={
                              entry.priority === "High Priority"
                                ? ORANGE_ACCENT
                                : index === 0
                                ? PRIMARY_BLUE
                                : "#60a5fa"
                            }
                          />
                        ))}
                      </Bar>
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>
            )}

            {recsLoading ? (
              <LoadingState label="Computing skill gap and market affinity scores..." />
            ) : recsError ? (
              <ErrorState message={recsError} retry={() => fetchRecommendations()} />
            ) : !recsData || recsData.recommendations.length === 0 ? (
              <EmptyState
                title="No recommendations found"
                message="Try adjusting your target role or market preference to broaden the recommendation scope."
              />
            ) : (
              <div className="recs-list">
                {recsData.recommendations.map((rec, idx) => (
                  <article key={rec.skill} className="rec-card">
                    <div className="rec-card-top">
                      <div className="rec-rank">#{idx + 1}</div>
                      <div className="rec-meta">
                        <div className="rec-title-row">
                          <h3 className="rec-skill-name">{rec.skill}</h3>
                          <span className="badge category-badge">{rec.category}</span>
                          <span
                            className={`priority-pill ${
                              rec.learning_priority === "High Priority"
                                ? "high"
                                : rec.learning_priority === "Medium Priority"
                                ? "medium"
                                : "growth"
                            }`}
                          >
                            {rec.learning_priority}
                          </span>
                          <button
                            type="button"
                            className="button button-quiet sm"
                            style={{ padding: "3px 9px", fontSize: "11px", gap: "4px", marginLeft: "auto" }}
                            onClick={() => handleAddSkill(rec.skill)}
                            title={`Add ${rec.skill} to your skills`}
                          >
                            <Plus size={12} />
                            <span>Add to Skills</span>
                          </button>
                        </div>
                        <p className="rec-evidence">{rec.why_recommended}</p>
                      </div>
                      <div className="rec-score-badge">
                        <span className="score-num">{rec.score}</span>
                        <span className="score-lbl">Score</span>
                      </div>
                    </div>

                    <div className="rec-breakdown-row">
                      <div className="breakdown-metric">
                        <ScoreBar label="Market Demand" score={rec.demand_component} />
                      </div>
                      <div className="breakdown-metric">
                        <ScoreBar label="Target Role Fit" score={rec.role_component} />
                      </div>
                      <div className="breakdown-metric">
                        <ScoreBar label="Skill Synergy" score={rec.affinity_component} />
                      </div>
                    </div>

                    {rec.related_skills.length > 0 && (
                      <div className="rec-related-row">
                        <span className="related-label">Commonly paired with:</span>
                        <div className="related-chips">
                          {rec.related_skills.map((rs) => (
                            <button
                              key={rs}
                              type="button"
                              className="chip sm"
                              style={{ cursor: "pointer" }}
                              onClick={() => handleAddSkill(rs)}
                              title={`Click to add ${rs} to your skills`}
                            >
                              + {rs}
                            </button>
                          ))}
                        </div>
                      </div>
                    )}
                  </article>
                ))}
              </div>
            )}
          </div>
        </div>
      )}

      {/* TAB 2: MARKET COMPARISON */}
      {activeTab === "market" && (
        <div className="panel">
          <div className="panel-heading">
            <div>
              <h2>Pakistan Local vs. International Remote Skill Demand</h2>
              <p>
                Comparative analysis of demanded technology skills across domestic Pakistan postings and
                international remote vacancies.
              </p>
            </div>
            {marketData && (
              <span className="badge info">{marketData.total_vacancies} Vacancies Analyzed</span>
            )}
          </div>

          {marketLoading ? (
            <LoadingState label="Loading market intelligence and skill distributions..." />
          ) : marketError ? (
            <ErrorState message={marketError} retry={fetchMarket} />
          ) : !marketData ? (
            <EmptyState title="No market data available" message="Market dataset not loaded." />
          ) : (
            <div>
              <div className="metrics-grid mb-5">
                <MetricCard
                  label="Total Collected Vacancies"
                  value={marketData.total_vacancies.toString()}
                  note="SkillzDunya (40) + Jobicy (20)"
                  icon={Briefcase}
                  tone="blue"
                />
                <MetricCard
                  label="Vacancies with Tech Skills"
                  value={marketData.vacancies_with_skills.toString()}
                  note="Extracted via NLP taxonomy"
                  icon={Database}
                  tone="green"
                />
                <MetricCard
                  label="Unique Skills Observed"
                  value={marketData.unique_skills_count.toString()}
                  note="Across both target markets"
                  icon={Sparkles}
                  tone="violet"
                />
                <MetricCard
                  label="Total Skill Mentions"
                  value={marketData.skills_extracted_total.toString()}
                  note="Across job descriptions"
                  icon={Award}
                  tone="amber"
                />
              </div>

              {/* Market Comparison Bar Chart */}
              {marketChartData.length > 0 && (
                <div className="panel" style={{ marginBottom: "20px" }}>
                  <div className="panel-heading" style={{ marginBottom: "12px" }}>
                    <div>
                      <h3 style={{ fontSize: "14px", fontWeight: 650, color: "var(--text-title)", margin: 0 }}>
                        Top Skill Demand: Domestic Pakistan vs Worldwide Remote
                      </h3>
                      <p style={{ fontSize: "11px", color: "var(--text-muted)", margin: "3px 0 0" }}>
                        Skill frequency count in analyzed job vacancy postings
                      </p>
                    </div>
                    <span className="subtle-badge">Demand Comparison</span>
                  </div>
                  <div className="chart-wrap" style={{ height: "230px" }}>
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart data={marketChartData} margin={{ left: -10, right: 16, top: 10, bottom: 0 }}>
                        <CartesianGrid stroke="rgba(255, 255, 255, 0.08)" vertical={false} />
                        <XAxis dataKey="skill" tickLine={false} axisLine={false} tick={{ fill: "#cbd5e1", fontSize: 11, fontWeight: 500 }} />
                        <YAxis tickLine={false} axisLine={false} tick={{ fill: "#94a3b8", fontSize: 11 }} />
                        <Tooltip />
                        <Legend iconType="circle" wrapperStyle={{ fontSize: "11px", paddingTop: "8px" }} />
                        <Bar name="Pakistan Domestic" dataKey="domestic" fill={SUCCESS_GREEN} radius={[3, 3, 0, 0]} barSize={16} />
                        <Bar name="International Remote" dataKey="remote" fill={PRIMARY_BLUE} radius={[3, 3, 0, 0]} barSize={16} />
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                </div>
              )}

              <div className="table-wrapper">
                <table className="table">
                  <thead>
                    <tr>
                      <th>Technology Skill</th>
                      <th>Category</th>
                      <th>Total Demand</th>
                      <th>Pakistan Local</th>
                      <th>International Remote</th>
                      <th>Market Focus</th>
                    </tr>
                  </thead>
                  <tbody>
                    {marketData.top_skills.map((s) => (
                      <tr key={s.skill}>
                        <td className="bold">{s.skill}</td>
                        <td>
                          <span className="badge category-badge">{s.category}</span>
                        </td>
                        <td>
                          <div>
                            <span className="font-mono font-medium text-slate-900">{s.count} jobs</span>
                            <span className="text-slate-500 text-xs ml-1.5">({s.percentage}%)</span>
                          </div>
                        </td>
                        <td>
                          <span className="market-count-badge pk">
                            {s.pakistan_count ?? 0} jobs
                          </span>
                        </td>
                        <td>
                          <span className="market-count-badge remote">
                            {s.remote_count ?? 0} jobs
                          </span>
                        </td>
                        <td>
                          {(s.remote_count ?? 0) > (s.pakistan_count ?? 0) ? (
                            <span className="tag-remote">Remote Dominant</span>
                          ) : (s.pakistan_count ?? 0) > (s.remote_count ?? 0) ? (
                            <span className="tag-local">Pakistan Domestic</span>
                          ) : (
                            <span className="tag-balanced">Equal Distribution</span>
                          )}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              {marketData.salary_by_skill.length > 0 && (
                <div className="salary-insights-card mt-6">
                  <h4>Disclosed Salary Insights by Skill (Disclosing Employers)</h4>
                  <p className="panel-sub">
                    Calculated only where valid numeric compensation was published. Missing values remain excluded to preserve integrity.
                  </p>
                  <div className="salary-pills-row">
                    {marketData.salary_by_skill.map((sal) => (
                      <div key={sal.skill} className="salary-pill-card">
                        <strong>{sal.skill}</strong>
                        <span>
                          {sal.currency} {sal.avg_salary?.toLocaleString()}
                        </span>
                        <small>{sal.sample_count} postings disclosing salary</small>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          )}
        </div>
      )}

      {/* TAB 3: ASSOCIATION MINING */}
      {activeTab === "rules" && (
        <div className="panel">
          <div className="panel-heading">
            <div>
              <h2>Skill Relationship Mining (Association Rules)</h2>
              <p>
                Discovering technology pairs that naturally co-occur in job descriptions using Market Basket
                Analysis.
              </p>
            </div>
            <div className="flex gap-2 items-center">
              <label className="text-xs text-slate-500 font-medium">Min Lift:</label>
              <select
                className="select"
                style={{ width: "auto", padding: "6px 10px", fontSize: "12px" }}
                value={minLift}
                onChange={(e) => {
                  setMinLift(parseFloat(e.target.value));
                }}
              >
                <option value="1.0">Lift &ge; 1.0 (Any Synergy)</option>
                <option value="1.2">Lift &ge; 1.2 (Moderate Synergy)</option>
                <option value="1.5">Lift &ge; 1.5 (Strong Synergy)</option>
              </select>
            </div>
          </div>

          {rulesLoading ? (
            <LoadingState label="Mining technology association rules..." />
          ) : rulesError ? (
            <ErrorState message={rulesError} retry={fetchRules} />
          ) : !rulesData || rulesData.rules.length === 0 ? (
            <EmptyState
              title="No association rules match the threshold"
              message="Try lowering the minimum lift threshold."
            />
          ) : (
            <div>
              <div className="mining-definitions-bar">
                <div className="def-col">
                  <strong>Support</strong>
                  <span>{rulesData.definitions.support}</span>
                </div>
                <div className="def-col">
                  <strong>Confidence</strong>
                  <span>{rulesData.definitions.confidence}</span>
                </div>
                <div className="def-col">
                  <strong>Lift</strong>
                  <span>{rulesData.definitions.lift}</span>
                </div>
              </div>

              {/* Top Mined Association Rules Lift Ranking Chart */}
              {rulesChartData.length > 0 && (
                <div className="panel" style={{ marginBottom: "20px" }}>
                  <div className="panel-heading" style={{ marginBottom: "14px" }}>
                    <div>
                      <h3 style={{ fontSize: "14px", fontWeight: 650, color: "var(--text-title)", margin: 0 }}>
                        Strongest Technology Co-occurrence Synergies
                      </h3>
                      <p style={{ fontSize: "11px", color: "var(--text-muted)", margin: "3px 0 0" }}>
                        Top mined affinity multipliers (Lift) from analyzed vacancy transactions
                      </p>
                    </div>
                    <span className="subtle-badge">Lift Multiplier</span>
                  </div>
                  <div className="chart-wrap" style={{ height: "270px" }}>
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart data={rulesChartData} layout="vertical" margin={{ left: 10, right: 28, top: 6, bottom: 6 }}>
                        <CartesianGrid stroke="rgba(255, 255, 255, 0.08)" horizontal={false} />
                        <XAxis type="number" tickLine={false} axisLine={false} tick={{ fill: "#94a3b8", fontSize: 11 }} />
                        <YAxis
                          type="category"
                          dataKey="pair"
                          width={190}
                          tickLine={false}
                          axisLine={false}
                          tick={{ fill: "#cbd5e1", fontSize: 10, fontWeight: 500 }}
                        />
                        <Tooltip formatter={(val) => [`${val}x Lift`, "Affinity Multiplier"]} />
                        <Bar dataKey="lift" fill={PRIMARY_BLUE} radius={[0, 4, 4, 0]} barSize={18}>
                          {rulesChartData.map((entry, index) => (
                            <Cell key={entry.pair} fill={index === 0 ? ORANGE_ACCENT : PRIMARY_BLUE} />
                          ))}
                        </Bar>
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                </div>
              )}

              <div className="table-wrapper">
                <table className="table">
                  <thead>
                    <tr>
                      <th>If you know...</th>
                      <th>...Then Learn</th>
                      <th>Support</th>
                      <th>Confidence</th>
                      <th>Lift Synergy</th>
                      <th>Practical Explanation</th>
                    </tr>
                  </thead>
                  <tbody>
                    {rulesData.rules.map((r, i) => (
                      <tr key={i}>
                        <td className="bold text-blue-600">{r.antecedent}</td>
                        <td className="bold text-orange-600">{r.consequent}</td>
                        <td className="font-mono">{(r.support * 100).toFixed(1)}%</td>
                        <td>
                          <div className="confidence-cell">
                            <span className="font-mono text-slate-900">{(r.confidence * 100).toFixed(0)}%</span>
                            <div className="mini-bar-bg">
                              <div
                                className="mini-bar-fill"
                                style={{ width: `${r.confidence * 100}%` }}
                              />
                            </div>
                          </div>
                        </td>
                        <td>
                          <span
                            className={`lift-pill ${
                              r.lift >= 2.0 ? "high" : r.lift >= 1.4 ? "med" : "norm"
                            }`}
                          >
                            {r.lift.toFixed(2)}x
                          </span>
                        </td>
                        <td className="text-slate-600 text-xs">{r.explanation}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </div>
      )}

      {/* TAB 4: REAL JOB MATCHES */}
      {activeTab === "jobs" && (
        <div className="panel">
          <div className="panel-heading">
            <div>
              <h2>Real Vacancy Matching ({jobsList.length} Opportunities)</h2>
              <p>
                Evaluated against your active skills inventory ({currentSkills.join(", ")}). Direct links
                to employer application pages.
              </p>
            </div>
            <button className="button button-secondary sm" onClick={() => fetchJobs()} disabled={jobsLoading}>
              <RefreshCw size={14} className={jobsLoading ? "spin" : ""} />
              <span>Refresh Matches</span>
            </button>
          </div>

          {jobsLoading ? (
            <LoadingState label="Matching your profile against collected vacancies..." />
          ) : jobsError ? (
            <ErrorState message={jobsError} retry={() => fetchJobs()} />
          ) : jobsList.length === 0 ? (
            <EmptyState
              title="No vacancies match your criteria"
              message="Try broadening your skill inventory or market preference."
            />
          ) : (
            <div className="job-matches-grid">
              {jobsList.map((job) => (
                <article key={job.job_id} className="job-card">
                  <div className="job-card-header">
                    <div>
                      <div className="job-market-tags">
                        <span
                          className={`badge ${
                            job.target_market === "international_remote"
                              ? "tag-remote"
                              : "tag-local"
                          }`}
                        >
                          {job.target_market === "international_remote"
                            ? "Worldwide Remote"
                            : "Pakistan Domestic"}
                        </span>
                        <span className="badge muted">{job.work_mode}</span>
                        <span className="badge muted">
                          Eligibility: {job.applicant_eligibility.replace("_", " ")}
                        </span>
                      </div>
                      <h3 className="job-title">{job.title}</h3>
                      <div className="job-company-row">
                        {job.company && (
                          <span className="job-company">
                            <Building2 size={14} /> {job.company}
                          </span>
                        )}
                        {job.location && (
                          <span className="job-location">
                            <MapPin size={14} /> {job.location}
                          </span>
                        )}
                      </div>
                    </div>

                    <div className="match-score-circle">
                      <span className="ms-number">{job.match_score}%</span>
                      <span className="ms-label">Match</span>
                    </div>
                  </div>

                  <div className="job-skills-section">
                    {job.matching_skills.length > 0 && (
                      <div className="skill-match-group">
                        <span className="sm-label text-success">Matching Skills:</span>
                        <div className="skill-pills-row">
                          {job.matching_skills.map((s) => (
                            <span key={s} className="pill-matching">
                              <CheckCircle2 size={12} /> {s}
                            </span>
                          ))}
                        </div>
                      </div>
                    )}

                    {job.missing_skills.length > 0 && (
                      <div className="skill-match-group">
                        <span className="sm-label text-warning">Skills to Learn:</span>
                        <div className="skill-pills-row">
                          {job.missing_skills.map((s) => (
                            <span key={s} className="pill-missing">
                              + {s}
                            </span>
                          ))}
                        </div>
                      </div>
                    )}
                  </div>

                  <div className="job-card-footer">
                    <span className="calc-note">{job.score_calculation}</span>
                    <a
                      href={job.original_url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="button button-primary sm"
                    >
                      <span>Apply on Source</span>
                      <ExternalLink size={14} />
                    </a>
                  </div>
                </article>
              ))}
            </div>
          )}
        </div>
      )}

      {/* TAB 5: PREDICTIVE MOMENTUM */}
      {activeTab === "predictive" && (
        <div className="panel">
          <div className="panel-heading">
            <div>
              <h2>Predictive Intelligence & Academic Momentum</h2>
              <p>
                Cross-domain mapping bridging 5,000 arXiv research papers with market skill demand,
                along with baseline chronological forecasting evaluations.
              </p>
            </div>
          </div>

          {predLoading ? (
            <LoadingState label="Computing academic momentum and time-series evaluations..." />
          ) : predError ? (
            <ErrorState message={predError} retry={fetchPredictive} />
          ) : !predData ? (
            <EmptyState title="Predictive data not loaded" message="Predictive intelligence report unavailable." />
          ) : (
            <div className="space-y-6">
              {/* Forecast Evaluation Card */}
              <div className="forecast-eval-card">
                <div className="fec-top">
                  <div>
                    <h4>{predData.research_trend_evaluation.model_name}</h4>
                    <p className="text-xs text-slate-500 mt-1">
                      {predData.research_trend_evaluation.evaluation_notes}
                    </p>
                  </div>
                  <span className="badge info">
                    Baseline Superior (MAE: {predData.research_trend_evaluation.baseline_mae} vs {predData.research_trend_evaluation.trend_mae})
                  </span>
                </div>
                <div className="fec-metrics-grid">
                  <div className="fec-metric">
                    <span className="fec-label">Naive Baseline MAE</span>
                    <strong>{predData.research_trend_evaluation.baseline_mae} papers</strong>
                  </div>
                  <div className="fec-metric">
                    <span className="fec-label">Linear Extrapolation MAE</span>
                    <strong>{predData.research_trend_evaluation.trend_mae} papers</strong>
                  </div>
                  <div className="fec-metric">
                    <span className="fec-label">Evaluated Research Clusters</span>
                    <strong>{predData.research_trend_evaluation.evaluated_topics_count}</strong>
                  </div>
                  <div className="fec-metric">
                    <span className="fec-label">Out-of-Sample Test Year</span>
                    <strong>{predData.research_trend_evaluation.test_year}</strong>
                  </div>
                </div>
              </div>

              {/* Cross Domain Momentum Table */}
              <div className="mt-6">
                <h3 className="text-slate-900 text-sm font-semibold mb-1">Research-to-Industry Momentum Index</h3>
                <p className="panel-sub mb-3">
                  How rapidly frontier academic research fields are translating into employer hiring
                  demands.
                </p>
                <div className="table-wrapper">
                  <table className="table">
                    <thead>
                      <tr>
                        <th>arXiv Research Topic</th>
                        <th>Academic Growth Rate</th>
                        <th>Aligned Technology Skills</th>
                        <th>Job Market Prevalence</th>
                        <th>Momentum Status</th>
                      </tr>
                    </thead>
                    <tbody>
                      {predData.cross_domain_momentum.map((m) => (
                        <tr key={m.research_topic}>
                          <td className="bold">{m.research_topic}</td>
                          <td>
                            <span className="text-blue-600 font-mono font-medium">+{m.academic_growth_rate}% / year</span>
                          </td>
                          <td>
                            <div className="flex flex-wrap gap-1.5">
                              {m.aligned_industry_skills.map((s) => (
                                <span key={s} className="chip sm">
                                  {s}
                                </span>
                              ))}
                            </div>
                          </td>
                          <td className="font-mono">{m.market_prevalence_pct}% of tech vacancies</td>
                          <td>
                            <span
                              className={`status-pill ${
                                m.momentum_category.includes("Surging")
                                  ? "surging"
                                  : m.momentum_category.includes("Foundation")
                                  ? "core"
                                  : "emerging"
                              }`}
                            >
                              {m.momentum_category}
                            </span>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>

              {/* Time Series Forecast Readiness Disclosure */}
              <div className="readiness-card mt-6">
                <div className="rc-header">
                  <HelpCircle size={18} className="text-orange-600" />
                  <h4>Job Market Time-Series Readiness Disclosure</h4>
                </div>
                <div className="rc-content">
                  <p>
                    <strong className="text-slate-900">Status: </strong>
                    <span className="badge warning ml-1.5">
                      {predData.job_market_time_series_status.time_series_readiness}
                    </span>
                  </p>
                  <p className="mt-2 text-slate-600">
                    {predData.job_market_time_series_status.reasoning}
                  </p>
                  <ul className="mt-3 text-slate-500 text-xs list-disc pl-5 space-y-1">
                    <li>
                      <strong className="text-slate-700">Current Snapshot Date: </strong>
                      {predData.job_market_time_series_status.collection_timestamps}
                    </li>
                    <li>
                      <strong className="text-slate-700">Recommended Longitudinal Schedule: </strong>
                      {predData.job_market_time_series_status.recommended_polling_schedule}
                    </li>
                    <li>
                      <strong className="text-slate-700">Snapshots Required for Autoregressive ML: </strong>
                      {predData.job_market_time_series_status.minimum_snapshots_required_for_ml}
                    </li>
                  </ul>
                </div>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
