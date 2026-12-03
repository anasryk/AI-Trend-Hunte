"""Career intelligence business logic service."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from api.schemas.career import (
    AssociationRulesResponseSchema,
    ExtractionResponseSchema,
    JobMatchingResponseSchema,
    MarketSkillsResponseSchema,
    PredictiveResponseSchema,
    ProfileRequest,
    JobMatchRequest,
    RecommendationResponseSchema,
)
from src.job_market import (
    analyze_job_market,
    extract_skills_from_text,
    generate_career_recommendations,
    generate_predictive_intelligence,
    load_jobs_from_csv,
    match_user_to_jobs,
    mine_skill_associations,
)

LOGGER = logging.getLogger("ai_trend_hunter.api.services.career")

_CACHED_JOBS: list[dict[str, Any]] | None = None
_CACHED_MTIME: float = 0.0


def _get_jobs(backend_root: Path) -> list[dict[str, Any]]:
    global _CACHED_JOBS, _CACHED_MTIME
    csv_path = backend_root / "data" / "processed" / "jobs" / "jobs.csv"
    if not csv_path.exists():
        LOGGER.warning("jobs.csv not found at %s", csv_path)
        return []

    mtime = csv_path.stat().st_mtime
    if _CACHED_JOBS is None or mtime != _CACHED_MTIME:
        LOGGER.info("Loading canonical jobs from %s (mtime: %s)", csv_path, mtime)
        _CACHED_JOBS = load_jobs_from_csv(csv_path)
        _CACHED_MTIME = mtime

    return _CACHED_JOBS


class CareerService:
    @staticmethod
    def get_market_skills(backend_root: Path) -> MarketSkillsResponseSchema:
        jobs = _get_jobs(backend_root)
        report = analyze_job_market(jobs)
        return MarketSkillsResponseSchema(**report.to_dict())

    @staticmethod
    def get_association_rules(
        backend_root: Path,
        min_support: float = 0.02,
        min_confidence: float = 0.15,
        min_lift: float = 1.0,
    ) -> AssociationRulesResponseSchema:
        jobs = _get_jobs(backend_root)
        baskets = [r.get("skills") or [] for r in jobs]
        res = mine_skill_associations(
            baskets,
            min_support=min_support,
            min_confidence=min_confidence,
            min_lift=min_lift,
        )
        return AssociationRulesResponseSchema(**res.to_dict())

    @staticmethod
    def recommend(
        backend_root: Path, request: ProfileRequest
    ) -> RecommendationResponseSchema:
        jobs = _get_jobs(backend_root)
        res = generate_career_recommendations(
            jobs,
            current_skills=request.current_skills,
            experience_level=request.experience_level,
            target_role=request.target_role,
            preferred_market=request.preferred_market,
            career_goal=request.career_goal,
            top_k=request.top_k,
        )
        return RecommendationResponseSchema(**res.to_dict())

    @staticmethod
    def match_jobs(
        backend_root: Path, request: JobMatchRequest
    ) -> JobMatchingResponseSchema:
        jobs = _get_jobs(backend_root)
        res = match_user_to_jobs(
            jobs,
            user_skills=request.user_skills,
            target_role=request.target_role,
            preferred_market=request.preferred_market,
            min_match_score=request.min_match_score,
            top_k=request.top_k,
        )
        return JobMatchingResponseSchema(**res.to_dict())

    @staticmethod
    def get_predictive_report(backend_root: Path) -> PredictiveResponseSchema:
        jobs = _get_jobs(backend_root)
        report = generate_predictive_intelligence(backend_root, jobs)
        return PredictiveResponseSchema(**report.to_dict())

    @staticmethod
    def extract_skills_from_text(text: str, source_field: str = "text") -> ExtractionResponseSchema:
        res = extract_skills_from_text(text, source_field=source_field)
        return ExtractionResponseSchema(**res.to_dict())
