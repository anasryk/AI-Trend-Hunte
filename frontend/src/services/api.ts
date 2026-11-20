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
};

export function errorMessage(error: unknown): string {
  if (axios.isAxiosError<{ detail?: string }>(error)) {
    if (error.response?.data?.detail) return error.response.data.detail;
    if (error.code === "ERR_NETWORK") return `Cannot reach the research API at ${baseURL}.`;
    if (error.code === "ECONNABORTED") return "The API request took too long. Please try again.";
  }
  return error instanceof Error ? error.message : "Something went wrong while loading research data.";
}
