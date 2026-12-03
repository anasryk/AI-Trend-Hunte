import axios from "axios";
import type {
  ClusterList,
  Health,
  OpportunityList,
  Overview,
  PaperFilters,
  PaperPage,
  TopicList,
  TrendList,
} from "../types/api";
import type {
  AssociationRulesResponse,
  ExtractionResponse,
  JobMatchRequest,
  JobMatchingResponse,
  MarketSkillsReport,
  PredictiveReport,
  ProfileRequest,
  RecommendationResponse,
} from "../types/career";

const baseURL = (import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000").replace(/\/+$/, "");

export const http = axios.create({
  baseURL,
  timeout: 15_000,
  headers: { Accept: "application/json" },
});

export const api = {
  health: async (signal?: AbortSignal) =>
    (await http.get<Health>("/api/health", { signal })).data,
  overview: async (signal?: AbortSignal) =>
    (await http.get<Overview>("/api/research/overview", { signal })).data,
  topics: async (signal?: AbortSignal) =>
    (await http.get<TopicList>("/api/research/topics", { signal })).data,
  trends: async (signal?: AbortSignal) =>
    (await http.get<TrendList>("/api/research/trends", { signal })).data,
  opportunities: async (signal?: AbortSignal) =>
    (await http.get<OpportunityList>("/api/research/opportunities", { signal })).data,
  clusters: async (signal?: AbortSignal) =>
    (await http.get<ClusterList>("/api/research/clusters", { signal })).data,
  papers: async (filters: PaperFilters, signal?: AbortSignal) =>
    (await http.get<PaperPage>("/api/research/papers", { params: filters, signal })).data,

  // Career Intelligence Endpoints
  careerSkills: async (signal?: AbortSignal) =>
    (await http.get<MarketSkillsReport>("/api/career/skills", { signal })).data,
  careerRules: async (params?: { min_support?: number; min_confidence?: number; min_lift?: number }, signal?: AbortSignal) =>
    (await http.get<AssociationRulesResponse>("/api/career/rules", { params, signal })).data,
  careerRecommend: async (profile: ProfileRequest, signal?: AbortSignal) =>
    (await http.post<RecommendationResponse>("/api/career/recommend", profile, { signal })).data,
  careerMatchJobs: async (req: JobMatchRequest, signal?: AbortSignal) =>
    (await http.post<JobMatchingResponse>("/api/career/match-jobs", req, { signal })).data,
  careerTrends: async (signal?: AbortSignal) =>
    (await http.get<PredictiveReport>("/api/career/trends", { signal })).data,
  careerExtractSkills: async (req: { text: string; source_field?: string }, signal?: AbortSignal) =>
    (await http.post<ExtractionResponse>("/api/career/extract-skills", req, { signal })).data,
};

export function errorMessage(error: unknown): string {
  if (axios.isAxiosError<{ detail?: string }>(error)) {
    if (error.response?.data?.detail) return error.response.data.detail;
    if (error.code === "ERR_NETWORK") return `Cannot reach the API at ${baseURL}.`;
    if (error.code === "ECONNABORTED") return "The API request took too long. Please try again.";
  }
  return error instanceof Error ? error.message : "Something went wrong while communicating with the API.";
}
