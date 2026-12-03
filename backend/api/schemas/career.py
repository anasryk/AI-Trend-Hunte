"""Pydantic schemas for Career Intelligence endpoints."""

from __future__ import annotations

from typing import Any, Literal
from pydantic import BaseModel, Field


class ProfileRequest(BaseModel):
    current_skills: list[str] = Field(default_factory=list, description="Skills already acquired by the user.")
    experience_level: str = Field(default="Mid-Level", description="Current experience level (Entry, Mid, Senior, Lead).")
    target_role: str = Field(default="All", description="Target job title or functional career track.")
    preferred_market: Literal["pakistan_local", "international_remote", "both"] = Field(
        default="both", description="Target labour market."
    )
    career_goal: str = Field(default="Improve employability", description="Primary career objective.")
    top_k: int = Field(default=10, ge=1, le=50, description="Maximum recommendations to return.")


class ExtractSkillsRequest(BaseModel):
    text: str = Field(min_length=1, description="Raw text (e.g. resume, job description, syllabus) to extract skills from.")
    source_field: str = Field(default="text", description="Name of the source field for attribution.")


class JobMatchRequest(BaseModel):
    user_skills: list[str] = Field(default_factory=list, description="User's known skill inventory.")
    target_role: str = Field(default="All", description="Target role filter.")
    preferred_market: Literal["pakistan_local", "international_remote", "both"] = Field(
        default="both", description="Market filter."
    )
    min_match_score: float = Field(default=0.0, ge=0.0, le=100.0, description="Minimum match percentage.")
    top_k: int = Field(default=20, ge=1, le=100, description="Maximum jobs to return.")


class SkillEvidenceSchema(BaseModel):
    skill: str
    matched_alias: str
    source_field: str
    start: int
    end: int
    confidence: float


class ExtractionResponseSchema(BaseModel):
    skills: list[str]
    evidence: list[SkillEvidenceSchema]
    categories: dict[str, list[str]]


class RecommendedSkillSchema(BaseModel):
    skill: str
    category: str
    score: float
    learning_priority: str
    why_recommended: str
    supporting_job_count: int
    market_prevalence_pct: float
    related_skills: list[str]
    demand_component: float
    role_component: float
    affinity_component: float


class RecommendationResponseSchema(BaseModel):
    profile: dict[str, Any]
    total_evaluated_vacancies: int
    current_skills: list[str]
    identified_gaps: list[str]
    recommendations: list[RecommendedSkillSchema]
    scoring_formula: str
    limitations: list[str]


class JobMatchSchema(BaseModel):
    job_id: str
    source_job_id: str
    source: str
    title: str
    company: str | None
    location: str | None
    target_market: str
    applicant_eligibility: str
    work_mode: str
    match_score: float
    required_skills: list[str]
    matching_skills: list[str]
    missing_skills: list[str]
    score_calculation: str
    canonical_url: str | None
    original_url: str


class JobMatchingResponseSchema(BaseModel):
    total_evaluated: int
    total_matches_found: int
    matches: list[JobMatchSchema]
    filters_applied: dict[str, Any]
    scoring_methodology: str


class AssociationRuleSchema(BaseModel):
    antecedent: str
    consequent: str
    support: float
    confidence: float
    lift: float
    pair_count: int
    antecedent_count: int
    consequent_count: int
    total_baskets: int
    explanation: str


class AssociationRulesResponseSchema(BaseModel):
    total_baskets: int
    total_rules: int
    rules: list[AssociationRuleSchema]
    definitions: dict[str, str]
    limitations: list[str]


class MarketSkillsResponseSchema(BaseModel):
    total_vacancies: int
    vacancies_with_skills: int
    skills_extracted_total: int
    unique_skills_count: int
    top_skills: list[dict[str, Any]]
    skills_by_market: dict[str, list[dict[str, Any]]]
    skills_by_role: dict[str, list[dict[str, Any]]]
    skills_by_experience: dict[str, list[dict[str, Any]]]
    salary_by_skill: list[dict[str, Any]]
    limitations: list[str]


class PredictiveResponseSchema(BaseModel):
    forecast_status: str
    job_market_time_series_status: dict[str, Any]
    research_trend_evaluation: dict[str, Any]
    cross_domain_momentum: list[dict[str, Any]]
    limitations: list[str]
