# Phase 2B Job Data Ingestion Pilot Report

**Project**: AI Trend Hunter  
**Location**: `D:\AI-Trend-Hunte`  
**Milestone**: Phase 2B — First Real Job Data Ingestion  
**Execution Date**: 2026-11-21  
**Target Markets**:
1. **Pakistan Local Jobs** (`target_market = "pakistan_local"`)
2. **International Remote Jobs** (`target_market = "international_remote"`, open to applicants from Pakistan)

---

## 1. Executive Summary

In Phase 2B, AI Trend Hunter established its first live data ingestion pipeline bridging academic research trends with real-world labour market demand. Following the validation in Phase 2A, two approved, keyless public APIs were integrated via concrete source adapters:
1. **SkillzDunya API** for the Pakistan domestic market.
2. **Jobicy Remote API** for the international remote market.

The pilot ingestion successfully archived raw immutable responses in UTC-timestamped JSONL files, validated each job record against the canonical `JobRecord` schema, enforced lifecycle tracking (`first_seen_at`, `last_seen_at`), deduplicated vacancies by `(source, source_job_id)`, and generated the unified canonical dataset `backend/data/processed/jobs/jobs.csv`.

A controlled pilot batch yielded **60 valid canonical jobs** (40 Pakistan local, 20 international remote worldwide) with **0 validation failures**, **0 unhandled exceptions**, and **100% deduplication integrity** verified via repeated crawl testing.

---

## 2. API Requests & Ingestion Protocol

| Parameter | SkillzDunya Adapter | Jobicy Adapter |
|---|---|---|
| **Base Endpoint** | `https://skillzdunya.com/api/v1/jobs` | `https://jobicy.com/api/v2/remote-jobs` |
| **Authentication** | None (100% Free Public API) | None (100% Free Public API) |
| **Request Protocol** | HTTPS GET with `certifi` CA verification | HTTPS GET with `certifi` CA verification |
| **Query Parameters** | `page=1,2`, `status=open` | `count=20`, `geo=anywhere` |
| **Requests Made** | 2 pages (pilot) + 1 page (dedup verification) | 1 request (`count=20`) |
| **HTTP Status Code** | 200 OK | 200 OK |
| **Rate Limit / Policy** | ~60 requests/minute | Hourly polling recommendation |
| **User Agent** | `AITrendHunter/1.0 (+https://github.com/AI-Trend-Hunter)` | `AITrendHunter/1.0 (+https://github.com/AI-Trend-Hunter)` |

---

## 3. Ingestion Summary & Record Accounting

### Controlled Pilot Execution

| Metric | SkillzDunya | Jobicy | Total Pilot |
|---|---|---|---|
| **Raw Records Received** | 40 | 20 | 60 |
| **Valid Canonical Records** | 40 | 20 | 60 |
| **Invalid / Rejected Records** | 0 | 0 | 0 |
| **Duplicate Records in Batch** | 0 | 0 | 0 |
| **Target Market** | `pakistan_local` | `international_remote` | Mixed |
| **Accepted into Processed** | 40 | 20 | 60 |

### Lifecycle Deduplication Verification Run

To verify that repeated ingestion of identical vacancies does not duplicate records and correctly advances lifecycle timestamps:
- SkillzDunya Page 1 was re-ingested immediately after the initial crawl.
- **Records Received**: 20.
- **Accepted / Upserted**: 20.
- **Total Processed Records in CSV**: 60 (remained unchanged).
- **`first_seen_at` Integrity**: Verified unchanged across all 20 re-ingested vacancies.
- **`last_seen_at` Integrity**: Verified advanced from `08:24:42Z` to `08:24:45Z`.

---

## 4. Market & Eligibility Breakdown

A strict rule of the project architecture is that geographic location and applicant eligibility must remain decoupled. A job marked "remote" is never automatically assumed to be open to Pakistani applicants.

| Category | Field Value | Count | Percentage |
|---|---|---|---|
| **Target Market** | `pakistan_local` | 40 | 66.7% |
| | `international_remote` | 20 | 33.3% |
| **Applicant Eligibility** | `pk_eligible` (domestic Pakistan) | 40 | 66.7% |
| | `worldwide` (confirmed global remote) | 20 | 33.3% |
| | `restricted_geo` | 0 | 0.0% (excluded by `geo=anywhere` filter) |
| | `unknown` | 0 | 0.0% |
| **Work Mode** | `onsite` | 40 | 66.7% |
| | `remote` | 20 | 33.3% |
| | `hybrid` | 0 | 0.0% |
| **Active Vacancies** | `is_active = True` | 60 | 100.0% |

---

## 5. Field Coverage & Data Quality Analysis

| Field Name | Non-Null Count | Coverage (%) | Notes |
|---|---|---|---|
| `job_id` | 60 / 60 | 100% | Source-prefixed unique ID (e.g. `skillzdunya-5601`, `jobicy-153669`) |
| `source_job_id` | 60 / 60 | 100% | Exact native ID from raw provider |
| `source` | 60 / 60 | 100% | `SkillzDunya` or `Jobicy` |
| `title` | 60 / 60 | 100% | Standardized position titles |
| `description` | 60 / 60 | 100% | Full HTML or structured text requirements |
| `company` | 60 / 60 | 100% | Extracted employer or government department |
| `location` | 60 / 60 | 100% | Normalized city/country or remote geographic region |
| `original_url` | 60 / 60 | 100% | Valid external application or source posting URL |
| `canonical_url` | 60 / 60 | 100% | Canonical provider URL |
| `published_at` | 60 / 60 | 100% | Provider publication timestamp |
| `deadline` | 40 / 60 | 66.7% | Present on domestic vacancies; omitted on remote open roles |
| `salary_min` / `max` | 24 / 60 | 40.0% | Explicit numeric salary ranges |
| `salary_currency` | 24 / 60 | 40.0% | `PKR` (for local roles), `USD` (for remote roles) |
| `skills` (pre-parsed) | 0 / 60 | 0.0% | Neither provider provides pre-parsed skill tags |

### Handling of Missing and Descriptive Data
- **Salary Values**: Neither SkillzDunya nor Jobicy mandates numeric salary disclosure. Where SkillzDunya returned non-numeric text such as `"As per company policy"` or `"Market competitive"`, `salary_min` and `salary_max` were kept as `None` (empty in CSV). No salary figures were fabricated.
- **Skill Extraction Reality**: Raw job boards do not provide reliable, fine-grained skill taxonomy tags. While job descriptions contain detailed tech stacks (e.g. `Ubuntu`, `Kubernetes`, `OpenStack`, `Python`, `Ceph`), they are embedded in prose. Per strict data integrity guidelines, skills were left as empty lists (`[]`) at ingestion. Automated skill entity recognition (NER) and taxonomy mapping will be performed in Phase 3.

---

## 6. Raw & Processed Artifacts

All ingested data conforms strictly to the separation of raw immutable snapshots and cleaned canonical outputs.

### Raw JSONL Archives (`backend/data/raw/jobs/`)

```
backend/data/raw/jobs/
├── Jobicy/
│   └── ingest-20261121T082443.981494Z.jsonl  (121,584 bytes, 20 records)
└── SkillzDunya/
    ├── ingest-20261121T082441.018965Z.jsonl  (39,423 bytes, 40 records)
    └── ingest-20261121T082445.648096Z.jsonl  (20,081 bytes, 20 records - dedup verification)
```

### Canonical Dataset (`backend/data/processed/jobs/`)

```
backend/data/processed/jobs/
└── jobs.csv  (137,783 bytes, 60 records, UTF-8-sig)
```

---

## 7. Representative Sample Records

### Sample 1: Pakistan Domestic Market (SkillzDunya)

```json
{
  "job_id": "skillzdunya-5601",
  "source_job_id": "5601",
  "source": "SkillzDunya",
  "target_market": "pakistan_local",
  "applicant_eligibility": "pk_eligible",
  "title": "Wapda Employees Cooperative Housing Society Islamabad Jobs 2026 — Mali",
  "company": "Wapda Employees Cooperative Housing Society",
  "location": "Islamabad, Pakistan",
  "work_mode": "onsite",
  "employment_type": "NGO",
  "experience_level": "Fresh / As per advertisement",
  "salary_min": null,
  "salary_max": null,
  "salary_currency": null,
  "published_at": "2026-11-21T00:00:00",
  "deadline": "2026-11-28T00:00:00",
  "first_seen_at": "2026-11-21T08:24:42.370523Z",
  "last_seen_at": "2026-11-21T08:24:45.648096Z",
  "closed_at": null,
  "is_active": true,
  "canonical_url": "https://skillzdunya.com/job/wapda-employees-cooperative-housing-society-islamabad-jobs-2026",
  "original_url": "https://www.jobz.pk/job_jobs-789890.html",
  "skills": []
}
```

### Sample 2: International Remote Market (Jobicy)

```json
{
  "job_id": "jobicy-153669",
  "source_job_id": "153669",
  "source": "Jobicy",
  "target_market": "international_remote",
  "applicant_eligibility": "worldwide",
  "title": "Graduate Customer Success Manager",
  "company": "Canonical",
  "location": "Anywhere",
  "work_mode": "remote",
  "employment_type": "Full-Time",
  "experience_level": "Any",
  "salary_min": null,
  "salary_max": null,
  "salary_currency": null,
  "published_at": "2026-11-21T03:10:24Z",
  "deadline": null,
  "first_seen_at": "2026-11-21T08:24:45.616082Z",
  "last_seen_at": "2026-11-21T08:24:45.616082Z",
  "closed_at": null,
  "is_active": true,
  "canonical_url": "https://jobicy.com/jobs/153669-graduate-customer-success-manager",
  "original_url": "https://jobicy.com/jobs/153669-graduate-customer-success-manager",
  "skills": []
}
```

---

## 8. Automated Testing & Verification Suite

All backend tests and frontend verifications passed with zero errors:

### Backend Test Suite (`python -m unittest discover -s backend/tests -v`)
- **Total Tests Executed**: 21
- **Passed**: 21
- **Failed**: 0
- **Test Modules**:
  1. `test_api.py`: 13 passed (research clusters, TF-IDF matrix, opportunity rankings, pagination, CORS).
  2. `test_job_adapters.py`: 5 passed (SkillzDunya parsing, Jobicy eligibility classification, salary normalization, lifecycle updates, deduplication).
  3. `test_job_market_ingestion.py`: 3 passed (CSV roundtripping, raw snapshot archiving, empty adapter handling).

### Frontend Verification (`npm run typecheck` & `npm run build`)
- **TypeScript Typecheck**: 0 errors (`tsc --noEmit` passed).
- **Production Build**: 0 errors (`vite build` created production bundle in 15.03s).

---

## 9. Readiness Assessment for Predictive Modeling

### Honest Technical Evaluation: NOT READY FOR FORECASTING YET

While Phase 2B successfully implemented the ingestion architecture and confirmed data flow, **this pilot dataset (60 records) cannot and should not be used for machine learning or trend forecasting**. 

The reasons are structural:
1. **Sample Volume**: 60 records represent a single snapshot in time. Meaningful statistical time-series or demand regression models require longitudinal datasets (thousands of postings collected over weeks or months).
2. **Skill Representation**: Skills currently reside in unstructured free-text descriptions. Machine learning models require structured vectors (TF-IDF, embeddings, or categorized skill tokens).
3. **Historical Continuity**: While SkillzDunya provides historical expired records via `status=all`, Jobicy only provides active listings. A time-series demand model requires regular recurring polling to compute genuine vacancy duration and hiring velocity.

### Next Technical Milestones Recommended
1. **Phase 2C / 3A — Skill Extraction & Normalization Pipeline**:
   - Implement NLP extraction (spaCy / regularized phrase matcher) to extract technology terms (e.g. `Python`, `React`, `Docker`, `PyTorch`) from job descriptions and education requirements.
   - Map extracted terms into a unified Skill Ontology matching the research paper taxonomy.
2. **Phase 3B — Scheduled Polling Daemon**:
   - Establish recurring cron/automation polling to accumulate longitudinal daily/weekly snapshots into `data/raw/jobs/`.
3. **Phase 3C — Cross-Domain Alignment API**:
   - Expose job market demand endpoints in FastAPI to compare academic research velocity with live market demand.
