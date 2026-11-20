"""Validated API response models for research data."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, HttpUrl


class APIModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class HealthResponse(APIModel):
    status: Literal["ready", "degraded"]
    version: str
    dataset_ready: bool
    paper_count: int | None = None
    cluster_count: int | None = None
    required_artifacts: dict[str, bool]
    warnings: list[str] = Field(default_factory=list)


class DateRange(APIModel):
    start: str | None
    end: str | None


class CategoryCount(APIModel):
    category: str
    papers: int = Field(ge=0)


class TopicSummary(APIModel):
    cluster_id: int = Field(ge=0)
    topic_name: str
    cluster_name: str
    paper_count: int = Field(ge=0)
    sample_share_percent: float = Field(ge=0, le=100)
    representative_keywords: list[str] = Field(default_factory=list)
    emerging_topic_score: float = Field(ge=0, le=100)
    research_opportunity_score: float = Field(ge=0, le=100)


class OverviewResponse(APIModel):
    total_papers: int = Field(ge=0)
    dataset_date_range: DateRange
    cluster_count: int = Field(ge=0)
    topic_count: int = Field(ge=0)
    yearly_sample_counts: dict[str, int]
    top_categories: list[CategoryCount]
    top_emerging_topic: TopicSummary | None
    top_research_opportunity: TopicSummary | None
    limitations: list[str]


class TopicListResponse(APIModel):
    topics: list[TopicSummary]
    total: int = Field(ge=0)


class TrendTopic(APIModel):
    cluster_id: int = Field(ge=0)
    topic_name: str
    representative_keywords: list[str] = Field(default_factory=list)
    yearly_paper_counts: dict[str, int]
    historical_years: list[int]
    recent_complete_years: list[int]
    historical_paper_count: int = Field(ge=0)
    recent_paper_count: int = Field(ge=0)
    incomplete_year_paper_count: int = Field(ge=0)
    relative_growth_percent: float | None = None
    growth_consistency: float = Field(ge=0, le=1)
    emerging_topic_score: float = Field(ge=0, le=100)


class TrendListResponse(APIModel):
    topics: list[TrendTopic]
    total: int = Field(ge=0)
    incomplete_year: int | None
    limitations: list[str]


class OpportunityTopic(APIModel):
    rank: int = Field(ge=1)
    cluster_id: int = Field(ge=0)
    topic_name: str
    description: str
    representative_keywords: list[str] = Field(default_factory=list)
    paper_count: int = Field(ge=0)
    sample_share_percent: float = Field(ge=0, le=100)
    recent_paper_count: int = Field(ge=0)
    historical_paper_count: int = Field(ge=0)
    emerging_topic_score: float = Field(ge=0, le=100)
    research_opportunity_score: float = Field(ge=0, le=100)


class OpportunityListResponse(APIModel):
    opportunities: list[OpportunityTopic]
    total: int = Field(ge=0)
    interpretation: str
    limitations: list[str]


class Paper(APIModel):
    paper_id: str
    title: str
    abstract: str
    published: str
    publication_year: int | None
    authors: list[str]
    categories: list[str]
    paper_url: HttpUrl | None
    cluster_id: int = Field(ge=0)
    cluster_name: str
    topic_name: str


class PaperPage(APIModel):
    papers: list[Paper]
    total: int = Field(ge=0)
    page: int = Field(ge=1)
    page_size: int = Field(ge=1)
    pages: int = Field(ge=0)


class ClusterSummary(APIModel):
    cluster_id: int = Field(ge=0)
    cluster_name: str
    topic_name: str
    paper_count: int = Field(ge=0)
    sample_share_percent: float = Field(ge=0, le=100)
    representative_keywords: list[str] = Field(default_factory=list)
    emerging_topic_score: float = Field(ge=0, le=100)
    research_opportunity_score: float = Field(ge=0, le=100)
    recent_paper_count: int = Field(ge=0)
    historical_paper_count: int = Field(ge=0)


class ClusterListResponse(APIModel):
    clusters: list[ClusterSummary]
    total_clusters: int = Field(ge=0)
    total_papers: int = Field(ge=0)
