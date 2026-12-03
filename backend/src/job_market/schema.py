"""Canonical job-posting contract and source-field normalization."""

from __future__ import annotations

import math
import re
from datetime import datetime, timezone
from typing import Any, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    HttpUrl,
    field_validator,
    model_validator,
)


class JobRecord(BaseModel):
    """Validated, source-attributed representation of a job posting."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    job_id: str = Field(min_length=1, max_length=256)
    source_job_id: str = Field(default="", max_length=256)
    source: str = Field(min_length=1, max_length=256)
    target_market: Literal["pakistan_local", "international_remote", "unknown"] = "unknown"
    applicant_eligibility: Literal["pk_eligible", "worldwide", "restricted_geo", "unknown"] = "unknown"
    title: str = Field(min_length=1, max_length=1000)
    description: str = ""
    company: str | None = None
    required_skills: list[str] = Field(default_factory=list)
    preferred_skills: list[str] = Field(default_factory=list)
    skills: list[str] = Field(default_factory=list)
    experience_level: str | None = None
    employment_type: str | None = None
    location: str | None = None
    work_mode: Literal["remote", "hybrid", "onsite", "unknown"] = "unknown"
    salary_min: float | None = Field(default=None, ge=0)
    salary_max: float | None = Field(default=None, ge=0)
    salary_currency: str | None = Field(default=None, min_length=3, max_length=3)
    published_at: datetime | None = None
    first_seen_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    last_seen_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    closed_at: datetime | None = None
    deadline: datetime | None = None
    is_active: bool = True
    canonical_url: HttpUrl | None = None
    original_url: HttpUrl

    @field_validator("required_skills", "preferred_skills", "skills")
    @classmethod
    def clean_skills(cls, values: list[str]) -> list[str]:
        seen: set[str] = set()
        cleaned: list[str] = []
        for value in values:
            skill = value.strip()
            normalized = skill.casefold()
            if skill and normalized not in seen:
                cleaned.append(skill)
                seen.add(normalized)
        return cleaned

    @field_validator("salary_currency")
    @classmethod
    def normalize_currency(cls, value: str | None) -> str | None:
        return value.upper() if value else None

    @field_validator("salary_min", "salary_max")
    @classmethod
    def require_finite_salary(cls, value: float | None) -> float | None:
        if value is not None and not math.isfinite(value):
            raise ValueError("Salary values must be finite.")
        return value

    @model_validator(mode="after")
    def validate_record_consistency(self) -> JobRecord:
        if (
            self.salary_min is not None
            and self.salary_max is not None
            and self.salary_min > self.salary_max
        ):
            raise ValueError("salary_min cannot exceed salary_max.")

        # Ensure source_job_id is populated from job_id if omitted
        if not self.source_job_id:
            object.__setattr__(self, "source_job_id", self.job_id)

        # Consolidate all skills into the combined skills list
        all_skills = list(self.skills)
        for s in self.required_skills + self.preferred_skills:
            if s.casefold() not in {x.casefold() for x in all_skills}:
                all_skills.append(s)
        object.__setattr__(self, "skills", all_skills)

        return self


_ALIASES: dict[str, tuple[str, ...]] = {
    "job_id": ("job_id", "id", "jobId", "requisition_id", "posting_id"),
    "source_job_id": ("source_job_id", "id", "job_id", "jobId"),
    "source": ("source", "source_name", "platform"),
    "target_market": ("target_market", "market"),
    "applicant_eligibility": ("applicant_eligibility", "eligibility"),
    "title": ("title", "job_title", "jobTitle", "position"),
    "description": ("description", "job_description", "jobDescription", "details"),
    "company": ("company", "company_name", "employer"),
    "required_skills": ("required_skills", "skills_required", "skills", "requirements"),
    "preferred_skills": ("preferred_skills", "skills_preferred", "nice_to_have"),
    "skills": ("skills", "tags", "technologies"),
    "experience_level": ("experience_level", "seniority", "level"),
    "employment_type": ("employment_type", "job_type", "type"),
    "location": ("location", "job_location", "locations", "city"),
    "work_mode": ("work_mode", "remote_status", "workplace_type", "remote"),
    "salary_min": ("salary_min", "min_salary", "salary_from"),
    "salary_max": ("salary_max", "max_salary", "salary_to"),
    "salary_currency": ("salary_currency", "currency"),
    "published_at": ("published_at", "publication_date", "date_posted", "posted_at", "pubDate"),
    "first_seen_at": ("first_seen_at",),
    "last_seen_at": ("last_seen_at",),
    "closed_at": ("closed_at",),
    "deadline": ("deadline", "application_deadline", "closing_date", "expiry_date"),
    "is_active": ("is_active", "active"),
    "canonical_url": ("canonical_url", "url", "job_url"),
    "original_url": ("original_url", "job_url", "url", "apply_url", "source_url"),
}


def _first_value(record: dict[str, Any], names: tuple[str, ...]) -> Any:
    for name in names:
        value = record.get(name)
        if value is not None and value != "":
            return value
    return None


def _as_text(value: Any) -> str | None:
    if value is None:
        return None
    if isinstance(value, (list, tuple, set)):
        text = ", ".join(str(item).strip() for item in value if str(item).strip())
    else:
        text = str(value).strip()
    return text or None


def _as_skills(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, str):
        return [item.strip() for item in re.split(r"[,;\n]", value) if item.strip()]
    if isinstance(value, (list, tuple, set)):
        return [str(item).strip() for item in value if str(item).strip()]
    raise ValueError("Skill fields must be a string or a list of strings.")


def _as_salary(value: Any) -> float | None:
    if value is None or value == "":
        return None
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        value = value.replace(",", "").strip()
    try:
        return float(value)
    except (TypeError, ValueError) as error:
        raise ValueError(f"Invalid salary value: {value!r}.") from error


def _normalize_work_mode(value: Any) -> str:
    if isinstance(value, bool):
        return "remote" if value else "onsite"
    normalized = str(value or "").strip().casefold().replace("-", "").replace("_", "")
    if normalized in {"remote", "fullyremote", "workfromhome", "true"}:
        return "remote"
    if normalized in {"hybrid", "flexible", "mixed"}:
        return "hybrid"
    if normalized in {"onsite", "inperson", "office", "false"}:
        return "onsite"
    return "unknown"


def _as_bool(value: Any, default: bool = True) -> bool:
    if value is None:
        return default
    if isinstance(value, bool):
        return value
    val = str(value).strip().casefold()
    if val in {"true", "1", "yes", "active"}:
        return True
    if val in {"false", "0", "no", "inactive", "expired"}:
        return False
    return default


def normalize_job_record(
    record: dict[str, Any], *, source: str
) -> JobRecord:
    """Map common source field variants to the validated canonical schema."""
    data: dict[str, Any] = {}
    for field in (
        "job_id",
        "source_job_id",
        "title",
        "description",
        "company",
        "experience_level",
        "employment_type",
        "location",
        "salary_currency",
        "published_at",
        "first_seen_at",
        "last_seen_at",
        "closed_at",
        "deadline",
        "canonical_url",
        "original_url",
    ):
        value = _first_value(record, _ALIASES[field])
        if field in {"published_at", "first_seen_at", "last_seen_at", "closed_at", "deadline"}:
            if value is not None and value != "":
                data[field] = value
        elif field in {"canonical_url", "original_url"}:
            if value is not None and value != "":
                data[field] = _as_text(value)
        else:
            data[field] = _as_text(value)

    # Required job_id and source_job_id resolution
    if not data.get("job_id"):
        raw_id = _as_text(_first_value(record, _ALIASES["source_job_id"]))
        if raw_id:
            data["job_id"] = raw_id
            data["source_job_id"] = raw_id

    data["required_skills"] = _as_skills(
        _first_value(record, _ALIASES["required_skills"])
    )
    data["preferred_skills"] = _as_skills(
        _first_value(record, _ALIASES["preferred_skills"])
    )
    data["skills"] = _as_skills(
        _first_value(record, _ALIASES["skills"])
    )
    data["work_mode"] = _normalize_work_mode(
        _first_value(record, _ALIASES["work_mode"])
    )
    data["salary_min"] = _as_salary(
        _first_value(record, _ALIASES["salary_min"])
    )
    data["salary_max"] = _as_salary(
        _first_value(record, _ALIASES["salary_max"])
    )
    data["source"] = source.strip()

    # Target market and eligibility
    target_market = _first_value(record, _ALIASES["target_market"])
    if target_market in {"pakistan_local", "international_remote"}:
        data["target_market"] = target_market
    else:
        data["target_market"] = "unknown"

    eligibility = _first_value(record, _ALIASES["applicant_eligibility"])
    if eligibility in {"pk_eligible", "worldwide", "restricted_geo", "unknown"}:
        data["applicant_eligibility"] = eligibility
    else:
        data["applicant_eligibility"] = "unknown"

    # Status
    active_val = _first_value(record, _ALIASES["is_active"])
    data["is_active"] = _as_bool(active_val, default=True)

    return JobRecord.model_validate(data)
