export interface ProfileRequest {
  current_skills: string[];
  experience_level: string;
  target_role: string;
  preferred_market: "pakistan_local" | "international_remote" | "both";
  career_goal: string;
  top_k?: number;
}

export interface JobMatchRequest {
  user_skills: string[];
  target_role?: string;
  preferred_market?: "pakistan_local" | "international_remote" | "both" | string;
  min_match_score?: number;
  top_k?: number;
}

export interface RecommendedSkill {
  skill: string;
  category: string;
  score: number;
  learning_priority: "High Priority" | "Medium Priority" | "Growth / Exploration";
  why_recommended: string;
  supporting_job_count: number;
  market_prevalence_pct: number;
  related_skills: string[];
  demand_component: number;
  role_component: number;
  affinity_component: number;
}

export interface RecommendationResponse {
  profile: {
    experience_level: string;
    target_role: string;
    preferred_market: string;
    career_goal: string;
  };
  total_evaluated_vacancies: number;
  current_skills: string[];
  identified_gaps: string[];
  recommendations: RecommendedSkill[];
  scoring_formula: string;
  limitations: string[];
}

export interface JobMatch {
  job_id: string;
  source_job_id: string;
  source: string;
  title: string;
  company: string | null;
  location: string | null;
  target_market: "pakistan_local" | "international_remote" | "unknown";
  applicant_eligibility: "pk_eligible" | "worldwide" | "restricted_geo" | "unknown";
  work_mode: string;
  match_score: number;
  required_skills: string[];
  matching_skills: string[];
  missing_skills: string[];
  score_calculation: string;
  canonical_url: string | null;
  original_url: string;
}

export interface JobMatchingResponse {
  total_evaluated: number;
  total_matches_found: number;
  matches: JobMatch[];
  filters_applied: {
    user_skills: string[];
    target_role: string;
    preferred_market: string;
    min_match_score: number;
  };
  scoring_methodology: string;
}

export interface AssociationRule {
  antecedent: string;
  consequent: string;
  support: number;
  confidence: number;
  lift: number;
  pair_count: number;
  antecedent_count: number;
  consequent_count: number;
  total_baskets: number;
  explanation: string;
}

export interface AssociationRulesResponse {
  total_baskets: number;
  total_rules: number;
  rules: AssociationRule[];
  definitions: {
    support: string;
    confidence: string;
    lift: string;
  };
  limitations: string[];
}

export interface MarketSkill {
  skill: string;
  count: number;
  percentage: number;
  category: string;
  pakistan_count?: number;
  remote_count?: number;
}

export interface MarketSkillsReport {
  total_vacancies: number;
  vacancies_with_skills: number;
  skills_extracted_total: number;
  unique_skills_count: number;
  top_skills: MarketSkill[];
  skills_by_market: {
    pakistan_local: MarketSkill[];
    international_remote: MarketSkill[];
  };
  skills_by_role: Record<string, { skill: string; count: number; category: string }[]>;
  skills_by_experience: Record<string, { skill: string; count: number; category: string }[]>;
  salary_by_skill: {
    skill: string;
    sample_count: number;
    min_salary: number | null;
    max_salary: number | null;
    avg_salary: number | null;
    currency: string | null;
  }[];
  limitations: string[];
}

export interface CrossDomainMomentum {
  research_topic: string;
  academic_growth_rate: number;
  aligned_industry_skills: string[];
  market_prevalence_pct: number;
  momentum_category: string;
}

export interface PredictiveReport {
  forecast_status: string;
  job_market_time_series_status: {
    dataset_name: string;
    total_records: number;
    collection_timestamps: string;
    distinct_collection_dates: number;
    time_series_readiness: string;
    minimum_snapshots_required_for_ml: number;
    recommended_polling_schedule: string;
    reasoning: string;
  };
  research_trend_evaluation: {
    model_name: string;
    train_years: number[];
    test_year: number;
    evaluated_topics_count: number;
    baseline_mae: number;
    trend_mae: number;
    percentage_improvement: number;
    evaluation_notes: string;
  };
  cross_domain_momentum: CrossDomainMomentum[];
  limitations: string[];
}

export interface SkillEvidence {
  skill: string;
  matched_alias: string;
  source_field: string;
  start: number;
  end: number;
  confidence: number;
}

export interface ExtractionResponse {
  skills: string[];
  evidence: SkillEvidence[];
  categories: Record<string, string[]>;
}
