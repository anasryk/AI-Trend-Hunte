export interface Health {
  status: "ready" | "degraded";
  version: string;
  dataset_ready: boolean;
  paper_count: number | null;
  cluster_count: number | null;
  required_artifacts: Record<string, boolean>;
  warnings: string[];
}

export interface DateRange {
  start: string | null;
  end: string | null;
}

export interface CategoryCount {
  category: string;
  papers: number;
}

export interface TopicSummary {
  cluster_id: number;
  topic_name: string;
  cluster_name: string;
  paper_count: number;
  sample_share_percent: number;
  representative_keywords: string[];
  emerging_topic_score: number;
  research_opportunity_score: number;
}

export interface Overview {
  total_papers: number;
  dataset_date_range: DateRange;
  cluster_count: number;
  topic_count: number;
  yearly_sample_counts: Record<string, number>;
  top_categories: CategoryCount[];
  top_emerging_topic: TopicSummary | null;
  top_research_opportunity: TopicSummary | null;
  limitations: string[];
}

export interface TopicList {
  topics: TopicSummary[];
  total: number;
}

export interface TrendTopic {
  cluster_id: number;
  topic_name: string;
  representative_keywords: string[];
  yearly_paper_counts: Record<string, number>;
  historical_years: number[];
  recent_complete_years: number[];
  historical_paper_count: number;
  recent_paper_count: number;
  incomplete_year_paper_count: number;
  relative_growth_percent: number | null;
  growth_consistency: number;
  emerging_topic_score: number;
}

export interface TrendList {
  topics: TrendTopic[];
  total: number;
  incomplete_year: number | null;
  limitations: string[];
}

export interface Opportunity {
  rank: number;
  cluster_id: number;
  topic_name: string;
  description: string;
  representative_keywords: string[];
  paper_count: number;
  sample_share_percent: number;
  recent_paper_count: number;
  historical_paper_count: number;
  emerging_topic_score: number;
  research_opportunity_score: number;
}

export interface OpportunityList {
  opportunities: Opportunity[];
  total: number;
  interpretation: string;
  limitations: string[];
}

export interface Paper {
  paper_id: string;
  title: string;
  abstract: string;
  published: string;
  publication_year: number | null;
  authors: string[];
  categories: string[];
  paper_url: string | null;
  cluster_id: number;
  cluster_name: string;
  topic_name: string;
}

export interface PaperPage {
  papers: Paper[];
  total: number;
  page: number;
  page_size: number;
  pages: number;
}

export interface Cluster {
  cluster_id: number;
  cluster_name: string;
  topic_name: string;
  paper_count: number;
  sample_share_percent: number;
  representative_keywords: string[];
  emerging_topic_score: number;
  research_opportunity_score: number;
  recent_paper_count: number;
  historical_paper_count: number;
}

export interface ClusterList {
  clusters: Cluster[];
  total_clusters: number;
  total_papers: number;
}

export interface PaperFilters {
  page: number;
  page_size: number;
  search?: string;
  year?: number;
  category?: string;
  cluster_id?: number;
}
