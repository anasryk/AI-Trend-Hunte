"""Career profile and personalized recommendation engine."""

from __future__ import annotations

import logging
from dataclasses import asdict, dataclass
from typing import Any, Sequence

from .analytics import classify_role
from .association_mining import mine_skill_associations
from .skill_extraction import SKILL_TAXONOMY

LOGGER = logging.getLogger("ai_trend_hunter.job_market.recommendation")


@dataclass(frozen=True)
class RecommendedSkill:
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

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class RecommendationResponse:
    profile: dict[str, Any]
    total_evaluated_vacancies: int
    current_skills: list[str]
    identified_gaps: list[str]
    recommendations: list[dict[str, Any]]
    scoring_formula: str
    limitations: list[str]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def generate_career_recommendations(
    records: Sequence[dict[str, Any]],
    *,
    current_skills: list[str],
    experience_level: str = "Mid-Level",
    target_role: str = "All",
    preferred_market: str = "both",
    career_goal: str = "Improve employability",
    top_k: int = 10,
) -> RecommendationResponse:
    """Generate evidence-backed, transparently scored technology skill recommendations."""
    normalized_user_skills: dict[str, str] = {}
    for s in current_skills:
        raw = s.strip()
        if not raw:
            continue
        normalized_user_skills[raw.casefold()] = raw
        for canonical, info in SKILL_TAXONOMY.items():
            c_fold = canonical.casefold()
            aliases = [
                a.replace(r"\b", "").replace(r"\.?", ".").replace("\\", "").strip().casefold()
                for a in info.get("aliases", [])
            ]
            if raw.casefold() == c_fold or raw.casefold() in aliases:
                normalized_user_skills[c_fold] = canonical
                for alias in aliases:
                    normalized_user_skills[alias] = canonical

    # 1. Filter relevant vacancies by market first
    market_pool = [
        r for r in records
        if preferred_market == "both" or r.get("target_market") == preferred_market
    ]
    if not market_pool:
        market_pool = list(records)

    # Next, filter by role within that market
    role_pool = [
        r for r in market_pool
        if target_role == "All" or classify_role(r.get("title", "")) == target_role
    ]
    pool = role_pool if len(role_pool) >= 2 else market_pool

    total_pool = len(pool)
    baskets = [r.get("skills") or [] for r in pool]

    # 2. Mine associations within pool
    association_res = mine_skill_associations(baskets, min_support=0.02, min_confidence=0.15, min_lift=1.0)
    rules = association_res.rules

    # Build lookup for affinity: user_skill -> candidate_skill -> (lift, confidence)
    affinity_map: dict[str, tuple[float, float]] = {}
    for rule in rules:
        ant = rule["antecedent"]
        con = rule["consequent"]
        if ant.casefold() in normalized_user_skills:
            lift = rule["lift"]
            conf = rule["confidence"]
            if con not in affinity_map or lift > affinity_map[con][0]:
                affinity_map[con] = (lift, conf)

    # 3. Count frequencies in pool and target role
    skill_counts: dict[str, int] = {}
    role_skill_counts: dict[str, int] = {}

    for r in pool:
        role = classify_role(r.get("title", ""))
        skills = r.get("skills") or []
        for s in skills:
            skill_counts[s] = skill_counts.get(s, 0) + 1
            if target_role == "All" or role == target_role:
                role_skill_counts[s] = role_skill_counts.get(s, 0) + 1

    # 4. Identify skill gaps (candidate skills not possessed by user)
    candidate_skills = [
        s for s in skill_counts.keys()
        if s.casefold() not in normalized_user_skills
    ]
    if len(candidate_skills) < top_k:
        for tech in SKILL_TAXONOMY.keys():
            if tech.casefold() not in normalized_user_skills and tech not in candidate_skills:
                candidate_skills.append(tech)

    scored_list: list[RecommendedSkill] = []
    max_demand_cnt = max(skill_counts.values()) if skill_counts else 1
    max_role_cnt = max(role_skill_counts.values()) if role_skill_counts else 1

    for s in candidate_skills:
        cnt = skill_counts.get(s, 0)
        role_cnt = role_skill_counts.get(s, 0)

        # Component 1: Market Demand (0 to 100)
        demand_score = (cnt / max_demand_cnt) * 100.0

        # Component 2: Role Fit (0 to 100)
        role_score = (role_cnt / max_role_cnt) * 100.0 if role_cnt > 0 else demand_score * 0.7

        # Component 3: Synergy / Affinity with user's existing skills (0 to 100)
        if s in affinity_map:
            lift, conf = affinity_map[s]
            affinity_score = min(100.0, ((lift - 1.0) * 25.0) + (conf * 50.0))
        elif not normalized_user_skills:
            affinity_score = 50.0  # Neutral baseline for fresh starters
        else:
            affinity_score = 25.0  # Standalone skill

        # Weighted final score (0 to 100)
        final_score = round(
            (0.40 * demand_score) + (0.35 * role_score) + (0.25 * affinity_score),
            1,
        )

        # Related skills from association mining
        related = [
            rule["consequent"] for rule in rules
            if rule["antecedent"] == s and rule["consequent"] != s
        ][:3]

        # Determine priority tier
        if final_score >= 65.0:
            priority = "High Priority"
        elif final_score >= 45.0:
            priority = "Medium Priority"
        else:
            priority = "Growth / Exploration"

        # Evidence narrative
        pct_pool = round((cnt / max(1, total_pool)) * 100, 1)
        why_parts = [f"Present in {cnt} vacancies ({pct_pool}% of analyzed roles)."]
        if s in affinity_map:
            lft = affinity_map[s][0]
            why_parts.append(f"Strong co-occurrence synergy with your current skill stack ({lft:.1f}x higher affinity).")
        if target_role != "All" and role_cnt > 0:
            why_parts.append(f"Direct requirement in target '{target_role}' positions.")
        why_text = " ".join(why_parts)

        category = SKILL_TAXONOMY.get(s, {}).get("category", "General Technology")

        scored_list.append(
            RecommendedSkill(
                skill=s,
                category=category,
                score=final_score,
                learning_priority=priority,
                why_recommended=why_text,
                supporting_job_count=cnt,
                market_prevalence_pct=pct_pool,
                related_skills=related,
                demand_component=round(demand_score, 1),
                role_component=round(role_score, 1),
                affinity_component=round(affinity_score, 1),
            )
        )

    # Sort descending by score
    scored_list.sort(key=lambda x: x.score, reverse=True)
    top_recommendations = scored_list[:top_k]

    formula_desc = (
        "Final Score = 0.40 * MarketDemand + 0.35 * TargetRoleFit + 0.25 * SkillSynergyAffinity. "
        "No arbitrary salary guarantees or guaranteed outcomes are computed."
    )

    limitations = [
        f"Evaluated across {total_pool} active job postings matching your market and role preferences.",
        "Recommendations suggest optimal complementary learning paths based on employer demand patterns.",
        "Learning priority reflects market prevalence and synergy, not difficulty of acquisition.",
    ]

    return RecommendationResponse(
        profile={
            "experience_level": experience_level,
            "target_role": target_role,
            "preferred_market": preferred_market,
            "career_goal": career_goal,
        },
        total_evaluated_vacancies=total_pool,
        current_skills=list(dict.fromkeys(s.strip() for s in current_skills if s.strip())),
        identified_gaps=[r.skill for r in scored_list],
        recommendations=[r.to_dict() for r in top_recommendations],
        scoring_formula=formula_desc,
        limitations=limitations,
    )
