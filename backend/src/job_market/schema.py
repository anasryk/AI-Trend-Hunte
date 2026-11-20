"""Canonical job-posting contract and source-field normalization."""

from __future__ import annotations

import math
import re
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, field_validator, model_validator


class JobRecord(BaseModel):
    """Validated, source-attributed representation of a job posting."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    job_id: str = Field(min_length=1, max_length=256)
    title: str = Field(min_length=1, max_length=1000)
    description: str = ""
    company: str | None = None
    required_skills: list[str] = Field(default_factory=list)
    preferred_skills: list[str] = Field(default_factory=list)
    experience_level: str | None = None
    employment_type: str | None = None
    location: str | None = None
    work_mode: Literal["remote", "hybrid", "onsite", "unknown"] = "unknown"
    salary_min: float | None = Field(default=None, ge=0)
    salary_max: float | None = Field(default=None, ge=0)
    salary_currency: str | None = Field(default=None, min_length=3, max_length=3)
    published_at: datetime | None = None
    source: str = Field(min_length=1, max_length=256)
    original_url: HttpUrl

    @field_validator("required_skills", "preferred_skills")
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
    def validate_salary_range(self) -> JobRecord:
        if (
            self.salary_min is not None
            and self.salary_max is not None
            and self.salary_min > self.salary_max
        ):
            raise ValueError("salary_min cannot exceed salary_max.")
        return self


_ALIASES: dict[str, tuple[str, ...]] = {
    "job_id": ("job_id", "id", "jobId", "requisition_id", "posting_id"),
    "title": ("title", "job_title", "jobTitle", "position"),
    "description": ("description", "job_description", "jobDescription", "details"),
    "company": ("company", "company_name", "employer"),
    "required_skills": ("required_skills", "skills_required", "skills", "requirements"),
    "preferred_skills": ("preferred_skills", "skills_preferred", "nice_to_have"),
    "experience_level": ("experience_level", "seniority", "level"),
    "employment_type": ("employment_type", "job_type", "type"),
    "location": ("location", "job_location", "locations"),
    "work_mode": ("work_mode", "remote_status", "workplace_type", "remote"),
    "salary_min": ("salary_min", "min_salary", "salary_from"),
    "salary_max": ("salary_max", "max_salary", "salary_to"),
    "salary_currency": ("salary_currency", "currency"),
    "published_at": ("published_at", "publication_date", "date_posted", "posted_at"),
    "original_url": ("original_url", "job_url", "url", "apply_url"),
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


def normalize_job_record(
    record: dict[str, Any], *, source: str
) -> JobRecord:
    """Map common source field variants to the validated canonical schema."""
    data: dict[str, Any] = {}
    for field in ("job_id", "title", "description", "company", "experience_level",
                  "employment_type", "location", "salary_currency", "published_at",
                  "original_url"):
        value = _first_value(record, _ALIASES[field])
        if field == "published_at" and value is None:
            continue
        data[field] = _as_text(value) if field not in {"published_at"} else value

    data["required_skills"] = _as_skills(
        _first_value(record, _ALIASES["required_skills"])
    )
    data["preferred_skills"] = _as_skills(
        _first_value(record, _ALIASES["preferred_skills"])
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
    return JobRecord.model_validate(data)
