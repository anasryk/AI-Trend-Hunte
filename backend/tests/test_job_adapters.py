"""Unit tests for SkillzDunya and Jobicy job adapters and lifecycle tracking."""

from __future__ import annotations

import json
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from unittest.mock import MagicMock

from src.job_market import (
    IngestionPaths,
    JobicyAdapter,
    SkillzDunyaAdapter,
    ingest_jobs,
    normalize_job_record,
)
from src.job_market.adapters.jobicy import classify_jobicy_eligibility
from src.job_market.adapters.skillzdunya import _parse_salary_range


class JobAdaptersUnitTests(unittest.TestCase):
    """Test individual adapter transformation, parsing, and classification logic."""

    def test_jobicy_eligibility_classification(self) -> None:
        self.assertEqual(classify_jobicy_eligibility("Anywhere"), "worldwide")
        self.assertEqual(classify_jobicy_eligibility("Worldwide (100% Remote)"), "worldwide")
        self.assertEqual(classify_jobicy_eligibility("Global / All Regions"), "worldwide")
        self.assertEqual(classify_jobicy_eligibility("Pakistan"), "pk_eligible")
        self.assertEqual(classify_jobicy_eligibility("Lahore, Pakistan"), "pk_eligible")
        self.assertEqual(classify_jobicy_eligibility("USA Only"), "restricted_geo")
        self.assertEqual(classify_jobicy_eligibility("United Kingdom / Europe"), "restricted_geo")
        self.assertEqual(classify_jobicy_eligibility("Canada / LATAM"), "restricted_geo")
        self.assertEqual(classify_jobicy_eligibility(""), "unknown")
        self.assertEqual(classify_jobicy_eligibility(None), "unknown")
        self.assertEqual(classify_jobicy_eligibility("Remote - Other"), "unknown")

    def test_skillzdunya_salary_parsing(self) -> None:
        self.assertEqual(_parse_salary_range("PKR 50,000 - 80,000"), (50000.0, 80000.0, "PKR"))
        self.assertEqual(_parse_salary_range("Rs. 100,000"), (100000.0, 100000.0, "PKR"))
        self.assertEqual(_parse_salary_range("As per company policy"), (None, None, None))
        self.assertEqual(_parse_salary_range("Market competitive"), (None, None, None))
        self.assertEqual(_parse_salary_range(None), (None, None, None))

    def test_skillzdunya_adapter_transform(self) -> None:
        mock_payload = {
            "data": [
                {
                    "id": 101,
                    "slug": "senior-python-dev-101",
                    "title": "Senior Python Developer",
                    "url": "https://skillzdunya.com/job/senior-python-dev-101",
                    "organization": {"title": "Tech Solutions PK", "slug": "tech-solutions"},
                    "cities": [{"title": "Lahore", "slug": "lahore"}],
                    "is_expired": False,
                    "published_at": "2026-03-01T12:00:00Z",
                    "deadline": "2026-03-31",
                    "salary_range": "PKR 150,000 - 250,000",
                    "education_required": "BS Computer Science",
                    "experience_required": "3-5 years",
                    "apply_url": "https://mustakbil.com/jobs/101",
                    "source_url": "https://jobz.pk/job-101.html",
                },
                {
                    "id": 102,
                    "slug": "expired-post-102",
                    "title": "Old Administrative Assistant",
                    "url": "https://skillzdunya.com/job/expired-post-102",
                    "organization": "Govt Dept",
                    "cities": [],
                    "is_expired": True,
                    "published_at": "2025-01-01T00:00:00Z",
                    "deadline": "2025-01-20",
                    "salary_range": "As per rules",
                    "apply_url": None,
                    "source_url": None,
                },
            ]
        }

        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = mock_payload
        mock_requester = MagicMock(return_value=mock_resp)

        adapter = SkillzDunyaAdapter(max_pages=1, requester=mock_requester)
        items = list(adapter.fetch_jobs())
        self.assertEqual(len(items), 2)

        # Test normalization into JobRecord
        job1 = normalize_job_record(items[0], source=adapter.source_name)
        self.assertEqual(job1.job_id, "skillzdunya-101")
        self.assertEqual(job1.source_job_id, "101")
        self.assertEqual(job1.target_market, "pakistan_local")
        self.assertEqual(job1.applicant_eligibility, "pk_eligible")
        self.assertEqual(job1.company, "Tech Solutions PK")
        self.assertEqual(job1.location, "Lahore, Pakistan")
        self.assertEqual(job1.salary_min, 150000.0)
        self.assertEqual(job1.salary_max, 250000.0)
        self.assertEqual(job1.salary_currency, "PKR")
        self.assertTrue(job1.is_active)
        self.assertIsNone(job1.closed_at)
        self.assertEqual(str(job1.original_url), "https://mustakbil.com/jobs/101")
        self.assertEqual(str(job1.canonical_url), "https://skillzdunya.com/job/senior-python-dev-101")

        # Expired job
        job2 = normalize_job_record(items[1], source=adapter.source_name)
        self.assertEqual(job2.job_id, "skillzdunya-102")
        self.assertFalse(job2.is_active)
        self.assertIsNotNone(job2.closed_at)
        self.assertIsNone(job2.salary_min)
        self.assertEqual(str(job2.original_url), "https://skillzdunya.com/job/expired-post-102")

    def test_jobicy_adapter_transform(self) -> None:
        mock_payload = {
            "jobs": [
                {
                    "id": 901,
                    "jobTitle": "Lead Backend Engineer",
                    "companyName": "Global Scale Inc",
                    "jobGeo": "Anywhere",
                    "jobLevel": "Senior",
                    "jobType": ["Full-Time"],
                    "annualSalaryMin": 120000,
                    "annualSalaryMax": 160000,
                    "salaryCurrency": "USD",
                    "pubDate": "2026-02-15T09:00:00+00:00",
                    "url": "https://jobicy.com/jobs/901-lead-backend-engineer",
                    "jobDescription": "<p>Build high-concurrency microservices.</p>",
                },
                {
                    "id": 902,
                    "jobTitle": "US Support Specialist",
                    "companyName": "US Services",
                    "jobGeo": "USA Only",
                    "jobLevel": "Mid",
                    "jobType": "Full-Time",
                    "annualSalaryMin": None,
                    "annualSalaryMax": None,
                    "salaryCurrency": "$",
                    "pubDate": "2026-02-16T10:00:00+00:00",
                    "url": "https://jobicy.com/jobs/902-us-support",
                    "jobDescription": "Customer support for US clients.",
                },
            ]
        }

        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = mock_payload
        mock_requester = MagicMock(return_value=mock_resp)

        adapter = JobicyAdapter(count=2, requester=mock_requester)
        items = list(adapter.fetch_jobs())
        self.assertEqual(len(items), 2)

        job1 = normalize_job_record(items[0], source=adapter.source_name)
        self.assertEqual(job1.job_id, "jobicy-901")
        self.assertEqual(job1.source_job_id, "901")
        self.assertEqual(job1.target_market, "international_remote")
        self.assertEqual(job1.applicant_eligibility, "worldwide")
        self.assertEqual(job1.work_mode, "remote")
        self.assertEqual(job1.salary_min, 120000.0)
        self.assertEqual(job1.salary_max, 160000.0)
        self.assertEqual(job1.salary_currency, "USD")
        self.assertEqual(job1.experience_level, "Senior")
        self.assertEqual(job1.employment_type, "Full-Time")

        job2 = normalize_job_record(items[1], source=adapter.source_name)
        self.assertEqual(job2.target_market, "international_remote")
        self.assertEqual(job2.applicant_eligibility, "restricted_geo")
        self.assertIsNone(job2.salary_min)
        self.assertIsNone(job2.salary_max)

    def test_lifecycle_and_deduplication(self) -> None:
        """Verify that re-ingesting the same job updates last_seen_at and preserves first_seen_at."""
        with tempfile.TemporaryDirectory() as temp_dir:
            paths = IngestionPaths.from_backend_root(Path(temp_dir))

            item = {
                "id": 501,
                "slug": "data-analyst-501",
                "title": "Data Analyst",
                "url": "https://skillzdunya.com/job/data-analyst-501",
                "organization": "Analytics Corp",
                "cities": [{"title": "Karachi"}],
                "is_expired": False,
                "published_at": "2026-01-10T08:00:00Z",
                "deadline": "2026-02-10",
                "salary_range": "PKR 80,000 - 120,000",
                "apply_url": "https://mustakbil.com/jobs/501",
                "source_url": "https://jobz.pk/job-501.html",
            }

            class SingleItemAdapter:
                source_name = "SkillzDunya"

                def fetch_jobs(self):
                    yield SkillzDunyaAdapter()._transform_item(item)

            # First ingestion run
            summary1 = ingest_jobs(SingleItemAdapter(), paths)
            self.assertEqual(summary1.received, 1)
            self.assertEqual(summary1.accepted, 1)
            self.assertEqual(summary1.total_processed, 1)

            # Verify saved record
            with paths.processed_file.open("r", encoding="utf-8") as f:
                import csv

                reader = list(csv.DictReader(f))
                self.assertEqual(len(reader), 1)
                row1 = reader[0]
                first_seen_1 = row1["first_seen_at"]
                last_seen_1 = row1["last_seen_at"]

            # Second ingestion run (simulating a later crawl)
            summary2 = ingest_jobs(SingleItemAdapter(), paths)
            self.assertEqual(summary2.received, 1)
            self.assertEqual(summary2.accepted, 1)
            self.assertEqual(summary2.total_processed, 1)  # No duplicate added

            with paths.processed_file.open("r", encoding="utf-8") as f:
                reader = list(csv.DictReader(f))
                self.assertEqual(len(reader), 1)
                row2 = reader[0]
                first_seen_2 = row2["first_seen_at"]
                last_seen_2 = row2["last_seen_at"]

            # first_seen_at MUST be preserved
            self.assertEqual(first_seen_1, first_seen_2)
            # last_seen_at MUST be updated or equal (same or later UTC time)
            dt_last_1 = datetime.fromisoformat(last_seen_1)
            dt_last_2 = datetime.fromisoformat(last_seen_2)
            self.assertGreaterEqual(dt_last_2, dt_last_1)


if __name__ == "__main__":
    unittest.main()
