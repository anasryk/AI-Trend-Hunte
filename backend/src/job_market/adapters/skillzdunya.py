"""Adapter for SkillzDunya public jobs API (Pakistan local market)."""

from __future__ import annotations

import logging
import re
from typing import Any, Callable, Iterable, Mapping

import certifi
import requests

LOGGER = logging.getLogger("ai_trend_hunter.job_market.adapters.skillzdunya")

DEFAULT_API_URL = "https://skillzdunya.com/api/v1/jobs"
USER_AGENT = "AITrendHunter/1.0 (+https://github.com/AI-Trend-Hunter)"


def _parse_salary_range(salary_str: Any) -> tuple[float | None, float | None, str | None]:
    """Parse salary range string like 'PKR 50,000 - 80,000' or return (None, None, None)."""
    if not salary_str or not isinstance(salary_str, str):
        return None, None, None
    text = salary_str.strip()
    # Check if text is non-numeric descriptive text
    if any(
        phrase in text.lower()
        for phrase in ("policy", "negotiable", "market", "attractive", "confidential", "advertisement")
    ):
        return None, None, None

    cleaned = text.replace(",", "")
    numbers = re.findall(r"\d+(?:\.\d+)?", cleaned)
    if not numbers:
        return None, None, None

    currency = "PKR"
    try:
        if len(numbers) >= 2:
            s_min = float(numbers[0])
            s_max = float(numbers[1])
            if s_min > s_max:
                s_min, s_max = s_max, s_min
            return s_min, s_max, currency
        elif len(numbers) == 1:
            val = float(numbers[0])
            return val, val, currency
    except (ValueError, TypeError):
        return None, None, None
    return None, None, None


class SkillzDunyaAdapter:
    """Collects Pakistan-local job vacancies from SkillzDunya public API."""

    source_name: str = "SkillzDunya"

    def __init__(
        self,
        base_url: str = DEFAULT_API_URL,
        *,
        max_pages: int = 2,
        status: str = "open",
        timeout: float = 15.0,
        requester: Callable[..., Any] | None = None,
    ) -> None:
        self.base_url = base_url
        self.max_pages = max(1, max_pages)
        self.status = status
        self.timeout = timeout
        self.requester = requester or requests.get

    def fetch_jobs(self) -> Iterable[Mapping[str, Any]]:
        for page in range(1, self.max_pages + 1):
            url = f"{self.base_url}?page={page}&status={self.status}"
            LOGGER.info("Fetching SkillzDunya page %d from %s", page, url)
            headers = {"User-Agent": USER_AGENT, "Accept": "application/json"}
            try:
                response = self.requester(
                    url,
                    headers=headers,
                    timeout=self.timeout,
                    verify=certifi.where(),
                )
                if response.status_code != 200:
                    LOGGER.warning(
                        "SkillzDunya page %d returned HTTP %s: %s",
                        page,
                        response.status_code,
                        response.text[:200],
                    )
                    break
                payload = response.json()
            except Exception as exc:
                LOGGER.error("Failed to fetch SkillzDunya page %d: %s", page, exc)
                break

            items = payload.get("data", [])
            if not items:
                LOGGER.info("No more items from SkillzDunya at page %d", page)
                break

            for item in items:
                record = self._transform_item(item)
                if record:
                    yield record

    def _transform_item(self, item: dict[str, Any]) -> dict[str, Any] | None:
        raw_id = item.get("id")
        if raw_id is None:
            return None

        job_id = f"skillzdunya-{raw_id}"
        source_job_id = str(raw_id)
        title = (item.get("title") or "Untitled Position").strip()[:1000]

        # Company / Organization
        org = item.get("organization")
        company: str | None = None
        if isinstance(org, dict):
            company = org.get("title") or org.get("name")
        elif org:
            company = str(org).strip()

        # Location: extract from 'cities' list or fallback to Pakistan
        cities_raw = item.get("cities") or []
        city_names: list[str] = []
        if isinstance(cities_raw, list):
            for c in cities_raw:
                if isinstance(c, dict):
                    name = c.get("title") or c.get("name")
                    if name:
                        city_names.append(str(name).strip())
                elif c:
                    city_names.append(str(c).strip())
        elif isinstance(cities_raw, str) and cities_raw.strip():
            city_names.append(cities_raw.strip())

        if city_names:
            location = f"{', '.join(city_names)}, Pakistan"
        else:
            location = "Pakistan"

        # URLs
        slug = item.get("slug")
        fallback_url = (
            f"https://skillzdunya.com/job/{slug}"
            if slug
            else f"https://skillzdunya.com/job/{raw_id}"
        )
        canonical_url = item.get("url") or fallback_url
        if not str(canonical_url).startswith("http"):
            canonical_url = fallback_url

        apply_url = item.get("apply_url")
        source_url = item.get("source_url")

        original_url = apply_url if (apply_url and str(apply_url).startswith("http")) else None
        if not original_url:
            original_url = source_url if (source_url and str(source_url).startswith("http")) else None
        if not original_url:
            original_url = canonical_url

        # Expiration & Dates
        is_expired = bool(item.get("is_expired", False))
        published_at = item.get("published_at") or item.get("created_at")
        deadline = item.get("deadline")
        closed_at = (deadline or published_at) if is_expired else None

        # Salary parsing
        s_min, s_max, s_curr = _parse_salary_range(item.get("salary_range"))
        if s_min is None and item.get("salary_min") is not None:
            try:
                s_min = float(item["salary_min"])
                s_curr = "PKR"
            except (ValueError, TypeError):
                pass
        if s_max is None and item.get("salary_max") is not None:
            try:
                s_max = float(item["salary_max"])
                s_curr = "PKR"
            except (ValueError, TypeError):
                pass

        # Build informative description from available metadata
        desc_parts: list[str] = []
        if item.get("description"):
            desc_parts.append(str(item["description"]).strip())
        if item.get("education_required"):
            desc_parts.append(f"Education: {item['education_required']}")
        if item.get("experience_required"):
            desc_parts.append(f"Experience: {item['experience_required']}")
        if item.get("salary_range"):
            desc_parts.append(f"Salary: {item['salary_range']}")
        if item.get("age_limit"):
            desc_parts.append(f"Age Limit: {item['age_limit']}")
        description = "\n".join(desc_parts)

        # Work mode: check title and description
        text_for_mode = f"{title} {description}".lower()
        work_mode = "remote" if "remote" in text_for_mode else "onsite"

        return {
            "job_id": job_id,
            "source_job_id": source_job_id,
            "source": self.source_name,
            "target_market": "pakistan_local",
            "applicant_eligibility": "pk_eligible",
            "title": title,
            "description": description,
            "company": company,
            "location": location,
            "work_mode": work_mode,
            "salary_min": s_min,
            "salary_max": s_max,
            "salary_currency": s_curr,
            "published_at": published_at,
            "deadline": deadline,
            "closed_at": closed_at,
            "is_active": not is_expired,
            "canonical_url": canonical_url,
            "original_url": original_url,
            "skills": [],
            "required_skills": [],
            "preferred_skills": [],
            "experience_level": item.get("experience_required"),
            "employment_type": item.get("organization_type") or "full-time",
        }
