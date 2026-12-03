"""Real job matching engine: evaluates user profile against canonical vacancies."""

from __future__ import annotations

import logging
from dataclasses import asdict, dataclass
from typing import Any, Sequence

from .analytics import classify_role

LOGGER = logging.getLogger("ai_trend_hunter.job_market.job_matching")


@dataclass(frozen=True)
class JobMatch:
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

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class JobMatchingResponse:
    total_evaluated: int
    total_matches_found: int
    matches: list[dict[str, Any]]
    filters_applied: dict[str, Any]
    scoring_methodology: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def match_user_to_jobs(
    records: Sequence[dict[str, Any]],
    *,
    user_skills: list[str],
    target_role: str = "All",
    preferred_market: str = "both",
    min_match_score: float = 0.0,
    top_k: int = 20,
) -> JobMatchingResponse:
    """Score and rank real vacancies against user skill profile and preferences."""
    user_skill_set = {s.strip().casefold() for s in user_skills if s.strip()}
    matches_list: list[JobMatch] = []

    for r in records:
        market = r.get("target_market", "unknown")
        role = classify_role(r.get("title", ""))

        # Market filter
        if preferred_market != "both" and market != preferred_market:
            continue

        # Role filter (soft or hard: if specific role selected, check title compatibility)
        role_matches = (target_role == "All" or role == target_role)

        job_skills = r.get("skills") or []
        job_skill_map = {s.casefold(): s for s in job_skills}

        matching = [orig for low, orig in job_skill_map.items() if low in user_skill_set]
        missing = [orig for low, orig in job_skill_map.items() if low not in user_skill_set]

        # Calculate score (0 to 100)
        if job_skills:
            overlap_ratio = len(matching) / len(job_skills)
            base_score = overlap_ratio * 80.0
            role_bonus = 20.0 if role_matches else 0.0
            final_score = round(min(100.0, base_score + role_bonus), 1)
            calc_text = (
                f"{len(matching)}/{len(job_skills)} skills matched ({round(overlap_ratio * 80, 1)} pts) "
                f"+ role alignment ({role_bonus} pts)."
            )
        else:
            # For vacancies where skills are not explicit, score based on title/role alignment
            final_score = 40.0 if role_matches else 15.0
            calc_text = f"Role alignment score ({final_score} pts; vacancy contains no explicit tech skills)."

        if final_score >= min_match_score:
            orig_url = str(r.get("original_url") or r.get("canonical_url") or "https://skillzdunya.com")
            canon_url = str(r.get("canonical_url")) if r.get("canonical_url") else None

            match = JobMatch(
                job_id=str(r.get("job_id", "")),
                source_job_id=str(r.get("source_job_id", "")),
                source=str(r.get("source", "Unknown")),
                title=str(r.get("title", "Untitled Position")),
                company=r.get("company"),
                location=r.get("location"),
                target_market=market,
                applicant_eligibility=str(r.get("applicant_eligibility", "unknown")),
                work_mode=str(r.get("work_mode", "unknown")),
                match_score=final_score,
                required_skills=job_skills,
                matching_skills=matching,
                missing_skills=missing,
                score_calculation=calc_text,
                canonical_url=canon_url,
                original_url=orig_url,
            )
            matches_list.append(match)

    # Sort descending by match score, then by number of matching skills
    matches_list.sort(key=lambda m: (m.match_score, len(m.matching_skills)), reverse=True)
    selected_matches = matches_list[:top_k]

    methodology = (
        "Match Score = (Matched Skills / Total Job Skills) * 80 + (Target Role Bonus * 20). "
        "Vacancies with 0 explicit skills receive a baseline role alignment score."
    )

    return JobMatchingResponse(
        total_evaluated=len(records),
        total_matches_found=len(matches_list),
        matches=[m.to_dict() for m in selected_matches],
        filters_applied={
            "user_skills": list(user_skills),
            "target_role": target_role,
            "preferred_market": preferred_market,
            "min_match_score": min_match_score,
        },
        scoring_methodology=methodology,
    )
