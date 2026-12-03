"""Pilot runner for Phase 2B Job Data Ingestion."""

from __future__ import annotations

import csv
import json
import logging
import sys
from datetime import datetime, timezone
from pathlib import Path

# Ensure backend root is on sys.path
BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from src.job_market import (
    IngestionPaths,
    JobicyAdapter,
    SkillzDunyaAdapter,
    ingest_jobs,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
LOGGER = logging.getLogger("ai_trend_hunter.job_pilot")


def run_pilot():
    paths = IngestionPaths.from_backend_root(BACKEND_DIR)
    LOGGER.info("Ingestion raw root: %s", paths.raw_root)
    LOGGER.info("Ingestion processed file: %s", paths.processed_file)

    # 1. Controlled ingestion from SkillzDunya (Pakistan local jobs)
    LOGGER.info("--- Starting SkillzDunya Pilot Ingestion (2 pages) ---")
    skillzdunya_adapter = SkillzDunyaAdapter(max_pages=2, status="open", timeout=20.0)
    sd_summary = ingest_jobs(skillzdunya_adapter, paths)
    LOGGER.info("SkillzDunya summary: %s", sd_summary)

    # 2. Controlled ingestion from Jobicy (International remote jobs)
    LOGGER.info("--- Starting Jobicy Pilot Ingestion (20 jobs, geo=anywhere) ---")
    jobicy_adapter = JobicyAdapter(count=20, geo="anywhere", timeout=20.0)
    jobicy_summary = ingest_jobs(jobicy_adapter, paths)
    LOGGER.info("Jobicy summary: %s", jobicy_summary)

    # 3. Deduplication and Lifecycle Verification Run
    # Re-run a single page to demonstrate that first_seen_at is preserved and last_seen_at updated
    LOGGER.info("--- Testing Deduplication & Lifecycle Update ---")
    pre_reingest_time = datetime.now(timezone.utc)
    sd_reingest = SkillzDunyaAdapter(max_pages=1, status="open", timeout=20.0)
    sd_re_summary = ingest_jobs(sd_reingest, paths)
    LOGGER.info("Re-ingestion summary: %s", sd_re_summary)

    # 4. Generate Comprehensive Audit Metrics
    LOGGER.info("--- Analyzing Ingested Dataset ---")
    if not paths.processed_file.exists():
        LOGGER.error("Processed file %s does not exist!", paths.processed_file)
        return

    records = []
    with paths.processed_file.open("r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for row in reader:
            records.append(row)

    total_records = len(records)
    by_source = {}
    by_market = {}
    by_eligibility = {}
    by_work_mode = {}
    by_active = {}
    with_salary = 0
    with_skills = 0
    sample_sd = None
    sample_jobicy = None

    for r in records:
        src = r.get("source", "Unknown")
        by_source[src] = by_source.get(src, 0) + 1

        market = r.get("target_market", "Unknown")
        by_market[market] = by_market.get(market, 0) + 1

        elig = r.get("applicant_eligibility", "Unknown")
        by_eligibility[elig] = by_eligibility.get(elig, 0) + 1

        mode = r.get("work_mode", "Unknown")
        by_work_mode[mode] = by_work_mode.get(mode, 0) + 1

        active = r.get("is_active", "Unknown")
        by_active[active] = by_active.get(active, 0) + 1

        if r.get("salary_min") or r.get("salary_max"):
            with_salary += 1

        try:
            skills_list = json.loads(r.get("skills") or "[]")
            if skills_list:
                with_skills += 1
        except Exception:
            pass

        if src == "SkillzDunya" and sample_sd is None:
            sample_sd = r
        if src == "Jobicy" and sample_jobicy is None:
            sample_jobicy = r

    # Collect raw file statistics
    raw_files = []
    for p in paths.raw_root.glob("*/*.jsonl"):
        raw_files.append({
            "path": str(p),
            "size_bytes": p.stat().st_size,
            "line_count": len(p.read_text(encoding="utf-8").splitlines()),
        })

    report_data = {
        "total_records_processed": total_records,
        "processed_file": str(paths.processed_file),
        "processed_file_size_bytes": paths.processed_file.stat().st_size,
        "by_source": by_source,
        "by_target_market": by_market,
        "by_applicant_eligibility": by_eligibility,
        "by_work_mode": by_work_mode,
        "by_is_active": by_active,
        "salary_coverage": {
            "count_with_salary": with_salary,
            "percentage": round((with_salary / total_records) * 100, 2) if total_records else 0,
        },
        "skill_coverage": {
            "count_with_explicit_skills": with_skills,
            "percentage": round((with_skills / total_records) * 100, 2) if total_records else 0,
        },
        "raw_files": raw_files,
        "pilot_summaries": [
            {
                "source": sd_summary.source,
                "received": sd_summary.received,
                "accepted": sd_summary.accepted,
                "invalid": sd_summary.invalid,
                "duplicate_in_batch": sd_summary.duplicate_in_batch,
                "raw_file": str(sd_summary.raw_file),
            },
            {
                "source": jobicy_summary.source,
                "received": jobicy_summary.received,
                "accepted": jobicy_summary.accepted,
                "invalid": jobicy_summary.invalid,
                "duplicate_in_batch": jobicy_summary.duplicate_in_batch,
                "raw_file": str(jobicy_summary.raw_file),
            },
        ],
        "dedup_verification": {
            "source": sd_re_summary.source,
            "received": sd_re_summary.received,
            "accepted": sd_re_summary.accepted,
            "total_processed_after": sd_re_summary.total_processed,
        },
        "sample_records": {
            "SkillzDunya": sample_sd,
            "Jobicy": sample_jobicy,
        },
    }

    print("=== PILOT AUDIT JSON ===")
    print(json.dumps(report_data, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    run_pilot()
