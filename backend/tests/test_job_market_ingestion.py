"""Tests for provider-neutral job normalization and repeatable ingestion."""

from __future__ import annotations

import csv
import json
import tempfile
import unittest
from pathlib import Path
from typing import Any, Iterable, Mapping

from src.job_market import IngestionPaths, ingest_jobs, normalize_job_record


class InMemoryAdapter:
    """Test-only adapter; its records are never written outside a temp folder."""

    source_name = "test source"

    def __init__(self, records: list[dict[str, Any]]) -> None:
        self.records = records

    def fetch_jobs(self) -> Iterable[Mapping[str, Any]]:
        return iter(self.records)


def valid_record(job_id: str = "test-001") -> dict[str, Any]:
    return {
        "id": job_id,
        "job_title": "Research Engineer",
        "job_description": "Build reliable research systems.",
        "company_name": "Test Organization",
        "skills": ["Python", "SQL", "python"],
        "preferred_skills": "PyTorch; communication",
        "seniority": "mid-level",
        "job_type": "full-time",
        "location": "Remote",
        "remote_status": "remote",
        "min_salary": "100000",
        "max_salary": "140000",
        "currency": "usd",
        "date_posted": "2025-03-01T10:00:00Z",
        "job_url": "https://example.invalid/jobs/test-001",
    }


class JobMarketIngestionTests(unittest.TestCase):
    def test_normalizes_source_fields_and_validates_optional_fields(self) -> None:
        job = normalize_job_record(valid_record(), source="test source")
        self.assertEqual(job.job_id, "test-001")
        self.assertEqual(job.required_skills, ["Python", "SQL"])
        self.assertEqual(job.preferred_skills, ["PyTorch", "communication"])
        self.assertEqual(job.work_mode, "remote")
        self.assertEqual(job.salary_currency, "USD")
        self.assertEqual(job.source, "test source")
        self.assertEqual(job.published_at.year if job.published_at else None, 2025)

    def test_ingestion_archives_raw_and_deduplicates_processed_records(self) -> None:
        first = valid_record()
        duplicate = valid_record()
        duplicate["job_description"] = "Second copy in the same source batch."
        invalid = valid_record("invalid-001")
        invalid.pop("job_url")

        with tempfile.TemporaryDirectory() as directory:
            paths = IngestionPaths.from_backend_root(Path(directory))
            summary = ingest_jobs(
                InMemoryAdapter([first, duplicate, invalid]), paths
            )
            self.assertEqual(summary.received, 3)
            self.assertEqual(summary.accepted, 1)
            self.assertEqual(summary.invalid, 1)
            self.assertEqual(summary.duplicate_in_batch, 1)
            self.assertEqual(summary.total_processed, 1)
            self.assertTrue(summary.raw_file.is_file())
            self.assertEqual(
                len(summary.raw_file.read_text(encoding="utf-8").splitlines()), 3
            )

            repeated = ingest_jobs(InMemoryAdapter([first]), paths)
            self.assertEqual(repeated.total_processed, 1)
            with paths.processed_file.open(
                "r", encoding="utf-8", newline=""
            ) as stream:
                rows = list(csv.DictReader(stream))
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["job_id"], "test-001")
            self.assertEqual(
                json.loads(rows[0]["required_skills"]), ["Python", "SQL"]
            )

    def test_empty_adapter_writes_header_and_reports_zero_received(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            paths = IngestionPaths.from_backend_root(Path(directory))
            summary = ingest_jobs(InMemoryAdapter([]), paths)
            self.assertEqual(summary.received, 0)
            self.assertEqual(summary.total_processed, 0)
            self.assertTrue(paths.processed_file.is_file())


if __name__ == "__main__":
    unittest.main()
