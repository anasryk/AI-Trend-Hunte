"""Job market analytics: skill demand, market breakdown, role/experience distributions."""

from __future__ import annotations

import csv
import json
import logging
from collections import Counter
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Mapping

LOGGER = logging.getLogger("ai_trend_hunter.job_market.analytics")


@dataclass(frozen=True)
class SkillFrequency:
    skill: str
    count: int
    percentage: float
    category: str
    pakistan_count: int
    remote_count: int


@dataclass(frozen=True)
class SalaryBySkill:
    skill: str
    sample_count: int
    min_salary: float | None
    max_salary: float | None
    avg_salary: float | None
    currency: str | None


@dataclass(frozen=True)
class MarketAnalyticsReport:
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

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


ROLE_PATTERNS = {
    "Software Engineer / Developer": [
        "software engineer", "developer", "full-stack", "frontend", "backend",
        "web developer", "programmer", "systems testing"
    ],
    "Data & AI / ML Specialist": [
        "data", "machine learning", "ai", "scientist", "deep learning", "nlp"
    ],
    "DevOps & Infrastructure": [
        "devops", "cloud", "infrastructure", "systems", "linux", "site reliability", "sre"
    ],
    "Support & Operations": [
        "support", "customer success", "operations", "specialist", "administrator"
    ],
    "General / Administrative": [
        "mali", "sweeper", "officer", "assistant", "clerk", "patwari", "attendant"
    ],
}


def classify_role(title: str) -> str:
    """Classify job title into functional career track."""
    t_lower = (title or "").lower()
    for role, patterns in ROLE_PATTERNS.items():
        if any(p in t_lower for p in patterns):
            return role
    return "Other Professional"


def classify_experience_bracket(level_str: str | None) -> str:
    """Normalize experience level into broad brackets."""
    if not level_str:
        return "Not Specified"
    s = str(level_str).lower()
    if any(k in s for k in ("senior", "lead", "principal", "architect", "5+", "5 to", "10")):
        return "Senior / Lead"
    if any(k in s for k in ("mid", "intermediate", "2-3", "3-5", "2 to 4")):
        return "Mid-Level"
    if any(k in s for k in ("junior", "entry", "fresh", "intern", "associate", "graduate", "0-1")):
        return "Entry / Junior"
    return "Mid-Level"


def load_jobs_from_csv(csv_path: Path) -> list[dict[str, Any]]:
    """Load canonical jobs from CSV, parsing JSON fields."""
    if not csv_path.exists():
        return []
    records: list[dict[str, Any]] = []
    with csv_path.open("r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for row in reader:
            parsed = dict(row)
            try:
                parsed["skills"] = json.loads(row.get("skills") or "[]")
            except Exception:
                parsed["skills"] = []
            try:
                parsed["salary_min"] = float(row["salary_min"]) if row.get("salary_min") else None
            except Exception:
                parsed["salary_min"] = None
            try:
                parsed["salary_max"] = float(row["salary_max"]) if row.get("salary_max") else None
            except Exception:
                parsed["salary_max"] = None
            records.append(parsed)
    return records


def analyze_job_market(records: list[dict[str, Any]]) -> MarketAnalyticsReport:
    """Compute market intelligence across collected job records."""
    from .skill_extraction import SKILL_TAXONOMY

    total_vacancies = len(records)
    vacancies_with_skills = sum(1 for r in records if r.get("skills"))

    skill_counts: Counter[str] = Counter()
    pk_skill_counts: Counter[str] = Counter()
    remote_skill_counts: Counter[str] = Counter()
    role_skill_counts: dict[str, Counter[str]] = {}
    exp_skill_counts: dict[str, Counter[str]] = {}
    salary_data_by_skill: dict[str, list[tuple[float, str]]] = {}

    for r in records:
        skills = r.get("skills") or []
        market = r.get("target_market", "unknown")
        role = classify_role(r.get("title", ""))
        exp = classify_experience_bracket(r.get("experience_level"))

        if role not in role_skill_counts:
            role_skill_counts[role] = Counter()
        if exp not in exp_skill_counts:
            exp_skill_counts[exp] = Counter()

        for s in skills:
            skill_counts[s] += 1
            if market == "pakistan_local":
                pk_skill_counts[s] += 1
            elif market == "international_remote":
                remote_skill_counts[s] += 1

            role_skill_counts[role][s] += 1
            exp_skill_counts[exp][s] += 1

            s_min = r.get("salary_min")
            s_max = r.get("salary_max")
            curr = r.get("salary_currency")
            if (s_min is not None or s_max is not None) and curr:
                val = s_min if s_min is not None else s_max
                if s_min is not None and s_max is not None:
                    val = (s_min + s_max) / 2.0
                if val:
                    salary_data_by_skill.setdefault(s, []).append((val, curr))

    # Top skills list
    top_skills: list[dict[str, Any]] = []
    for skill, count in skill_counts.most_common():
        pct = round((count / max(1, total_vacancies)) * 100, 1)
        cat = SKILL_TAXONOMY.get(skill, {}).get("category", "Other")
        top_skills.append({
            "skill": skill,
            "count": count,
            "percentage": pct,
            "category": cat,
            "pakistan_count": pk_skill_counts[skill],
            "remote_count": remote_skill_counts[skill],
        })

    # Breakdown by market
    skills_by_market = {
        "pakistan_local": [
            {
                "skill": s,
                "count": c,
                "percentage": round((c / max(1, sum(1 for r in records if r.get("target_market") == "pakistan_local"))) * 100, 1),
                "category": SKILL_TAXONOMY.get(s, {}).get("category", "Other"),
            }
            for s, c in pk_skill_counts.most_common()
        ],
        "international_remote": [
            {
                "skill": s,
                "count": c,
                "percentage": round((c / max(1, sum(1 for r in records if r.get("target_market") == "international_remote"))) * 100, 1),
                "category": SKILL_TAXONOMY.get(s, {}).get("category", "Other"),
            }
            for s, c in remote_skill_counts.most_common()
        ],
    }

    # Breakdown by role
    skills_by_role = {
        role: [
            {"skill": s, "count": c, "category": SKILL_TAXONOMY.get(s, {}).get("category", "Other")}
            for s, c in counter.most_common(10)
        ]
        for role, counter in role_skill_counts.items()
        if counter
    }

    # Breakdown by experience
    skills_by_exp = {
        exp: [
            {"skill": s, "count": c, "category": SKILL_TAXONOMY.get(s, {}).get("category", "Other")}
            for s, c in counter.most_common(10)
        ]
        for exp, counter in exp_skill_counts.items()
        if counter
    }

    # Salary by skill where valid data exists
    salary_by_skill_list: list[dict[str, Any]] = []
    for skill, vals in salary_data_by_skill.items():
        if len(vals) >= 1:
            currencies = {v[1] for v in vals}
            primary_curr = next(iter(currencies)) if len(currencies) == 1 else "MIXED"
            nums = [v[0] for v in vals if v[1] == primary_curr]
            if nums:
                salary_by_skill_list.append({
                    "skill": skill,
                    "sample_count": len(nums),
                    "min_salary": min(nums),
                    "max_salary": max(nums),
                    "avg_salary": round(sum(nums) / len(nums), 1),
                    "currency": primary_curr,
                })

    salary_by_skill_list.sort(key=lambda x: -x["sample_count"])

    limitations = [
        f"Metrics reflect a pilot sample of {total_vacancies} vacancies collected from SkillzDunya and Jobicy.",
        "Skills were extracted strictly from job titles and descriptions via NLP pattern matching; no unobserved skills were fabricated.",
        "Raw vacancy percentages represent prevalence within the collected sample and must not be treated as absolute macroeconomic totals.",
        "Salary statistics are calculated only where explicitly reported numeric compensation was disclosed by employers.",
    ]

    return MarketAnalyticsReport(
        total_vacancies=total_vacancies,
        vacancies_with_skills=vacancies_with_skills,
        skills_extracted_total=sum(skill_counts.values()),
        unique_skills_count=len(skill_counts),
        top_skills=top_skills,
        skills_by_market=skills_by_market,
        skills_by_role=skills_by_role,
        skills_by_experience=skills_by_exp,
        salary_by_skill=salary_by_skill_list,
        limitations=limitations,
    )
