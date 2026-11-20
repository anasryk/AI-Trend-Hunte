"""Provider-neutral job-market ingestion boundaries."""

from .ingestion import IngestionPaths, IngestionSummary, JobSourceAdapter, ingest_jobs
from .schema import JobRecord, normalize_job_record

__all__ = [
    "IngestionPaths",
    "IngestionSummary",
    "JobRecord",
    "JobSourceAdapter",
    "ingest_jobs",
    "normalize_job_record",
]
