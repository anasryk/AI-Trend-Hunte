"""Provider-neutral job-market ingestion and career intelligence boundaries."""

from .adapters import JobicyAdapter, SkillzDunyaAdapter
from .analytics import analyze_job_market, classify_role, load_jobs_from_csv
from .association_mining import mine_skill_associations
from .ingestion import IngestionPaths, IngestionSummary, JobSourceAdapter, ingest_jobs
from .job_matching import match_user_to_jobs
from .predictive import generate_predictive_intelligence
from .recommendation import generate_career_recommendations
from .schema import JobRecord, normalize_job_record
from .skill_extraction import (
    SKILL_TAXONOMY,
    extract_skills_from_job,
    extract_skills_from_text,
)

__all__ = [
    "IngestionPaths",
    "IngestionSummary",
    "JobRecord",
    "JobSourceAdapter",
    "JobicyAdapter",
    "SKILL_TAXONOMY",
    "SkillzDunyaAdapter",
    "analyze_job_market",
    "classify_role",
    "extract_skills_from_job",
    "extract_skills_from_text",
    "generate_career_recommendations",
    "generate_predictive_intelligence",
    "ingest_jobs",
    "load_jobs_from_csv",
    "match_user_to_jobs",
    "mine_skill_associations",
    "normalize_job_record",
]
