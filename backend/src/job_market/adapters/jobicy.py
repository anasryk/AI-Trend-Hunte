"""Adapter for Jobicy public remote jobs API (International Remote market)."""

from __future__ import annotations

import logging
import re
from typing import Any, Callable, Iterable, Mapping

import certifi
import requests

LOGGER = logging.getLogger("ai_trend_hunter.job_market.adapters.jobicy")

DEFAULT_API_URL = "https://jobicy.com/api/v2/remote-jobs"
USER_AGENT = "AITrendHunter/1.0 (+https://github.com/AI-Trend-Hunter)"

WORLDWIDE_KEYWORDS = (
    "anywhere",
    "worldwide",
    "global",
    "all regions",
    "everywhere",
    "work from anywhere",
)

RESTRICTED_KEYWORDS = (
    "usa",
    "united states",
    "uk",
    "united kingdom",
    "canada",
    "europe",
    "germany",
    "france",
    "netherlands",
    "spain",
    "latam",
    "latin america",
    "emea",
    "apac",
    "australia",
    "new zealand",
    "brazil",
    "india",
    "philippines",
)

_CURRENCY_MAP = {
    "$": "USD",
    "€": "EUR",
    "£": "GBP",
    "¥": "JPY",
    "US$": "USD",
}


def _clean_currency(curr: Any) -> str | None:
    if not curr:
        return None
    val = str(curr).strip()
    if val in _CURRENCY_MAP:
        return _CURRENCY_MAP[val]
    if len(val) == 3 and val.isalpha():
        return val.upper()
    return None


def classify_jobicy_eligibility(job_geo: str | None) -> str:
    """Classify applicant eligibility based strictly on jobGeo location restriction.

    Never infer worldwide eligibility from the word 'remote' alone.
    Returns: 'worldwide', 'pk_eligible', 'restricted_geo', or 'unknown'.
    """
    if not job_geo or not str(job_geo).strip():
        return "unknown"

    geo_lower = str(job_geo).strip().casefold()

    if "pakistan" in geo_lower:
        return "pk_eligible"

    if any(kw in geo_lower for kw in WORLDWIDE_KEYWORDS):
        return "worldwide"

    if any(re.search(rf"\b{re.escape(kw)}\b", geo_lower) for kw in RESTRICTED_KEYWORDS):
        return "restricted_geo"

    return "unknown"


class JobicyAdapter:
    """Collects international remote jobs open to applicants from Jobicy API."""

    source_name: str = "Jobicy"

    def __init__(
        self,
        base_url: str = DEFAULT_API_URL,
        *,
        count: int = 20,
        geo: str | None = "anywhere",
        industry: str | None = None,
        timeout: float = 15.0,
        requester: Callable[..., Any] | None = None,
    ) -> None:
        self.base_url = base_url
        self.count = max(1, min(count, 50))
        self.geo = geo
        self.industry = industry
        self.timeout = timeout
        self.requester = requester or requests.get

    def fetch_jobs(self) -> Iterable[Mapping[str, Any]]:
        params: dict[str, Any] = {"count": self.count}
        if self.geo:
            params["geo"] = self.geo
        if self.industry:
            params["industry"] = self.industry

        LOGGER.info("Fetching Jobicy jobs with params: %s", params)
        headers = {"User-Agent": USER_AGENT, "Accept": "application/json"}
        try:
            response = self.requester(
                self.base_url,
                params=params,
                headers=headers,
                timeout=self.timeout,
                verify=certifi.where(),
            )
            if response.status_code != 200:
                LOGGER.warning(
                    "Jobicy returned HTTP %s: %s",
                    response.status_code,
                    response.text[:200],
                )
                return
            payload = response.json()
        except Exception as exc:
            LOGGER.error("Failed to fetch Jobicy jobs: %s", exc)
            return

        items = payload.get("jobs", [])
        if not items:
            LOGGER.info("Jobicy returned 0 jobs")
            return

        for item in items:
            record = self._transform_item(item)
            if record:
                yield record

    def _transform_item(self, item: dict[str, Any]) -> dict[str, Any] | None:
        raw_id = item.get("id")
        if raw_id is None:
            return None

        job_id = f"jobicy-{raw_id}"
        source_job_id = str(raw_id)
        title = (item.get("jobTitle") or "Untitled Remote Position").strip()[:1000]
        company = item.get("companyName")
        job_geo = item.get("jobGeo")

        eligibility = classify_jobicy_eligibility(job_geo)

        url = item.get("url")
        if not url or not str(url).startswith("http"):
            url = f"https://jobicy.com/jobs/{raw_id}"

        # Clean salary
        s_min: float | None = None
        s_max: float | None = None
        s_curr: str | None = None
        try:
            min_raw = item.get("annualSalaryMin")
            max_raw = item.get("annualSalaryMax")
            if min_raw is not None and str(min_raw).strip() != "":
                s_min = float(min_raw)
            if max_raw is not None and str(max_raw).strip() != "":
                s_max = float(max_raw)
            if s_min is not None and s_max is not None and s_min > s_max:
                s_min, s_max = s_max, s_min
            if s_min is not None or s_max is not None:
                s_curr = _clean_currency(item.get("salaryCurrency")) or "USD"
        except (ValueError, TypeError):
            s_min = s_max = s_curr = None

        # Employment type
        jtype = item.get("jobType")
        if isinstance(jtype, list):
            emp_type = ", ".join(str(t).strip() for t in jtype if str(t).strip()) or None
        elif jtype:
            emp_type = str(jtype).strip()
        else:
            emp_type = None

        description = item.get("jobDescription") or item.get("jobExcerpt") or ""

        return {
            "job_id": job_id,
            "source_job_id": source_job_id,
            "source": self.source_name,
            "target_market": "international_remote",
            "applicant_eligibility": eligibility,
            "title": title,
            "description": description,
            "company": company,
            "location": job_geo or "Remote",
            "work_mode": "remote",
            "salary_min": s_min,
            "salary_max": s_max,
            "salary_currency": s_curr,
            "published_at": item.get("pubDate"),
            "deadline": None,
            "closed_at": None,
            "is_active": True,
            "canonical_url": url,
            "original_url": url,
            "skills": [],
            "required_skills": [],
            "preferred_skills": [],
            "experience_level": item.get("jobLevel"),
            "employment_type": emp_type,
        }
