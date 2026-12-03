"""Source adapters for approved job-market providers."""

from .jobicy import JobicyAdapter, classify_jobicy_eligibility
from .skillzdunya import SkillzDunyaAdapter

__all__ = [
    "JobicyAdapter",
    "SkillzDunyaAdapter",
    "classify_jobicy_eligibility",
]
