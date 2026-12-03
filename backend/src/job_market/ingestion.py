"""Repeatable, provider-injected job posting ingestion."""

from __future__ import annotations

import csv
import json
import logging
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Mapping, Protocol

from pydantic import ValidationError

from .schema import JobRecord, normalize_job_record
from .skill_extraction import extract_skills_from_job

LOGGER = logging.getLogger("ai_trend_hunter.job_market.ingestion")
_LIST_FIELDS = {"required_skills", "preferred_skills", "skills"}
_DATETIME_FIELDS = {"published_at", "first_seen_at", "last_seen_at", "closed_at", "deadline"}
_CSV_FIELDS = tuple(JobRecord.model_fields)


class JobSourceAdapter(Protocol):
    """An approved source adapter."""

    @property
    def source_name(self) -> str: ...

    def fetch_jobs(self) -> Iterable[Mapping[str, Any]]: ...


@dataclass(frozen=True)
class IngestionPaths:
    """Separate append-only source snapshots from the normalized job dataset."""

    raw_root: Path
    processed_file: Path

    @classmethod
    def from_backend_root(cls, backend_root: Path) -> IngestionPaths:
        data_root = backend_root.resolve() / "data"
        return cls(
            raw_root=data_root / "raw" / "jobs",
            processed_file=data_root / "processed" / "jobs" / "jobs.csv",
        )


@dataclass(frozen=True)
class IngestionSummary:
    source: str
    raw_file: Path
    received: int
    accepted: int
    invalid: int
    duplicate_in_batch: int
    total_processed: int


def _source_directory_name(source: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9._-]+", "-", source.strip()).strip(".-_")
    if not slug:
        raise ValueError("The adapter source_name must contain a usable name.")
    return slug[:100]


def _record_to_csv_row(record: JobRecord) -> dict[str, str]:
    values = record.model_dump(mode="json")
    row: dict[str, str] = {}
    for key, value in values.items():
        if isinstance(value, list):
            row[key] = json.dumps(value, ensure_ascii=False)
        elif isinstance(value, bool):
            row[key] = "True" if value else "False"
        elif value is None:
            row[key] = ""
        else:
            row[key] = str(value)
    return row


def _parse_bool(value: Any, default: bool = True) -> bool:
    if value is None or value == "":
        return default
    if isinstance(value, bool):
        return value
    val = str(value).strip().casefold()
    if val in {"true", "1", "yes"}:
        return True
    if val in {"false", "0", "no"}:
        return False
    return default


def _parse_datetime(value: Any) -> datetime | None:
    if not value:
        return None
    if isinstance(value, datetime):
        return value
    try:
        dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt
    except (ValueError, TypeError):
        return None


def _optional_number(value: str | None) -> float | None:
    if value is None or value == "":
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _load_processed(path: Path) -> dict[str, JobRecord]:
    if not path.exists():
        return {}
    records: dict[str, JobRecord] = {}
    with path.open("r", encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        fieldnames = reader.fieldnames or ()
        missing = set(_CSV_FIELDS) - set(fieldnames)
        if missing:
            raise ValueError(
                f"Existing processed jobs CSV is missing columns: {sorted(missing)}."
            )
        for line_number, row in enumerate(reader, start=2):
            parsed: dict[str, Any] = dict(row)
            for field in _LIST_FIELDS:
                try:
                    parsed[field] = json.loads(row.get(field) or "[]")
                except json.JSONDecodeError as error:
                    raise ValueError(
                        f"Invalid {field} JSON in {path} line {line_number}."
                    ) from error

            parsed["salary_min"] = _optional_number(row.get("salary_min"))
            parsed["salary_max"] = _optional_number(row.get("salary_max"))
            parsed["company"] = row.get("company") or None
            parsed["experience_level"] = row.get("experience_level") or None
            parsed["employment_type"] = row.get("employment_type") or None
            parsed["location"] = row.get("location") or None
            parsed["salary_currency"] = row.get("salary_currency") or None
            parsed["canonical_url"] = row.get("canonical_url") or None
            parsed["is_active"] = _parse_bool(row.get("is_active"), default=True)

            for dt_field in _DATETIME_FIELDS:
                parsed[dt_field] = _parse_datetime(row.get(dt_field))

            try:
                record = JobRecord.model_validate(parsed)
            except ValidationError as error:
                raise ValueError(
                    f"Invalid processed job record in {path} line {line_number}."
                ) from error

            if record.job_id in records:
                raise ValueError(
                    f"Duplicate job_id {record.job_id!r} in existing processed file."
                )
            records[record.job_id] = record
    return records


def _write_processed(path: Path, records: dict[str, JobRecord]) -> None:
    import os
    import tempfile

    path.parent.mkdir(parents=True, exist_ok=True)
    temporary_name: str | None = None
    try:
        with tempfile.NamedTemporaryFile(
            "w",
            encoding="utf-8",
            newline="",
            dir=path.parent,
            prefix=f".{path.name}.",
            suffix=".tmp",
            delete=False,
        ) as stream:
            temporary_name = stream.name
            writer = csv.DictWriter(stream, fieldnames=_CSV_FIELDS)
            writer.writeheader()
            for record in records.values():
                writer.writerow(_record_to_csv_row(record))
            stream.flush()
            os.fsync(stream.fileno())
        Path(temporary_name).replace(path)
    finally:
        if temporary_name and Path(temporary_name).exists():
            Path(temporary_name).unlink()


def ingest_jobs(
    adapter: JobSourceAdapter, paths: IngestionPaths
) -> IngestionSummary:
    """Archive adapter records, validate/normalize them, and upsert by job_id.

    Invalid records remain in the raw source snapshot for audit but are not
    written to the processed CSV. Re-running ingestion updates last_seen_at
    and preserves original first_seen_at without creating duplicate processed rows.
    """
    source = adapter.source_name.strip()
    source_directory = _source_directory_name(source)
    raw_directory = paths.raw_root / source_directory
    raw_directory.mkdir(parents=True, exist_ok=True)
    now_utc = datetime.now(timezone.utc)
    stamp = now_utc.strftime("%Y%m%dT%H%M%S.%fZ")
    raw_file = raw_directory / f"ingest-{stamp}.jsonl"

    existing = _load_processed(paths.processed_file)
    batch: dict[str, JobRecord] = {}
    received = invalid = duplicate_in_batch = 0

    with raw_file.open("x", encoding="utf-8", newline="\n") as raw_stream:
        for row_number, raw_record in enumerate(adapter.fetch_jobs(), start=1):
            received = row_number
            raw_dict = dict(raw_record)
            raw_stream.write(
                json.dumps(raw_dict, ensure_ascii=False, default=str) + "\n"
            )
            try:
                record = normalize_job_record(raw_dict, source=source)
                if not record.skills:
                    extracted = extract_skills_from_job(raw_dict)
                    if extracted.skills:
                        record = record.model_copy(update={"skills": extracted.skills})
            except (ValidationError, TypeError, ValueError) as error:
                invalid += 1
                LOGGER.warning(
                    "Skipping invalid posting from source %s at batch row %d: %s",
                    source,
                    row_number,
                    error,
                )
                continue

            if record.job_id in batch:
                duplicate_in_batch += 1
                continue

            # Check if job already existed in previous runs
            if record.job_id in existing:
                prev = existing[record.job_id]
                # Preserve first_seen_at, advance last_seen_at
                record_dict = record.model_dump()
                record_dict["first_seen_at"] = prev.first_seen_at
                record_dict["last_seen_at"] = now_utc
                record = JobRecord.model_validate(record_dict)

            batch[record.job_id] = record

    existing.update(batch)
    _write_processed(paths.processed_file, existing)
    summary = IngestionSummary(
        source=source,
        raw_file=raw_file,
        received=received,
        accepted=len(batch),
        invalid=invalid,
        duplicate_in_batch=duplicate_in_batch,
        total_processed=len(existing),
    )
    LOGGER.info(
        "Job ingestion complete: source=%s received=%d accepted=%d invalid=%d "
        "duplicate_in_batch=%d total_processed=%d raw_file=%s",
        summary.source,
        summary.received,
        summary.accepted,
        summary.invalid,
        summary.duplicate_in_batch,
        summary.total_processed,
        summary.raw_file,
    )
    return summary
