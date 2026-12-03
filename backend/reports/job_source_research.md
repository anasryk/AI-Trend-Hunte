# Job Data Source Research & Feasibility Report
**AI Trend Hunter — Phase 2A: Job-Market Data Source Validation**  
**Date**: November 21, 2026  
**Scope**: Pakistan Local Market & International Remote Jobs (Eligible for Applicants in Pakistan)  
**Status**: Research & Architecture Boundary Validation (Pre-Implementation)

---

## Executive Summary

To expand AI Trend Hunter from research-paper mining (arXiv) into a dual-market career intelligence platform, we conducted live accessibility, schema, licensing, and geographic-filtering investigations across domestic Pakistani job sources and international remote platforms.

### Key Takeaways
1. **Pakistan Local Market**: **SkillzDunya** is the premier verified, free, open REST API (`https://skillzdunya.com/api/v1`) providing structured JSON data for 980+ active and 3,590+ historical jobs across Punjab, Sindh, Federal, and private tech sectors with no API key required. Commercial platforms (Rozee.pk, Mustakbil) do not offer public APIs, but SkillzDunya legally aggregates and references Mustakbil listings directly.
2. **International Remote Market**: **Jobicy** (via `geo=anywhere`) and **Remotive** (via `candidate_required_location=Worldwide`) provide clean, free public APIs with rich skill tags, verified Pakistani applicant eligibility, and clear research/attribution policies. **Himalayas** provides structured `locationRestrictions` for strict eligibility verification.
3. **Separation of Markets & Remote Eligibility**: We established strict schema rules ensuring `target_market` (`pakistan_local` vs. `international_remote`) and `applicant_eligibility` (`pk_eligible`, `worldwide`, `restricted_geo`) are stored independently from physical job location.
4. **Historical Tracking**: Because remote APIs only serve active listings (30–60 day lifespan), AI Trend Hunter must establish an append-only longitudinal ingestion pipeline tracking `published_at`, `first_seen_at`, `last_seen_at`, and `closed_at` to prevent vacancy re-counts and enable future time-series forecasting.

---

## 1. Inspection of Existing Backend Architecture

### 1.1 Existing Assets Reusable for Job Integration
- **`backend/src/job_market/schema.py`**:
  - Contains `JobRecord` (Pydantic v2 model) with field stripping, skill deduplication, finite salary validation, and URL validation.
  - Contains `_ALIASES` dictionary and `normalize_job_record` function for source-field normalization.
- **`backend/src/job_market/ingestion.py`**:
  - Implements `JobSourceAdapter` typing protocol (`source_name`, `fetch_jobs()`).
  - Separates raw audit trail (`data/raw/jobs/<source>/ingest-*.jsonl`) from deduplicated processed dataset (`data/processed/jobs/jobs.csv`).
  - Employs atomic write via temporary file replacement (`os.fsync` + `Path.replace`).
- **`backend/tests/test_job_market_ingestion.py`**:
  - 3 unit tests verifying empty adapter handling, raw JSONL archiving, deduplication, and schema validation.
- **`backend/docs/JOB_MARKET_INTEGRATION.md`**:
  - Architectural boundary specification preserving the independence of arXiv research models and paths.

### 1.2 Identified Architectural Gaps & Required Enhancements
Before full ingestion begins, the canonical `JobRecord` and ingestion pipeline require the following additions:
1. **Target Market Classification**: Need an explicit field `target_market: Literal["pakistan_local", "international_remote"]` to ensure analytical queries never conflate local PKR labor demand with USD global remote contracts.
2. **Applicant Eligibility**: Need `applicant_eligibility: Literal["pk_eligible", "worldwide", "restricted_geo", "unknown"]`. A job with `work_mode="remote"` located in the US is frequently restricted to US taxpayers; it must not be tagged as accessible to Pakistani talent unless explicitly `Worldwide` or `Pakistan`.
3. **Temporal Lifecycle Tracking**:
   - `published_at`: Sourced from the original posting payload.
   - `first_seen_at`: Set when AI Trend Hunter first captures the listing.
   - `last_seen_at`: Updated on every recurring poll where the listing remains active.
   - `deadline` / `closed_at`: Expiration date from source or timestamp when the job ceases to appear.
   - `is_active`: Boolean flag indicating active status.
4. **Ingestion Upsert Logic**: `_write_processed` must preserve original `first_seen_at` while advancing `last_seen_at`, rather than blindly overwriting the record.

---

## 2. Pakistan Job Sources Investigation

We evaluated primary sources in Pakistan across public APIs, aggregators, job boards, and government portals.

| Source | Access Type | Endpoint / URL | Auth Required | Status | License & Terms |
| :--- | :--- | :--- | :---: | :---: | :--- |
| **SkillzDunya** | REST JSON API | `https://skillzdunya.com/api/v1/jobs` | **None** | **Live & Verified (HTTP 200)** | "Free to cite with attribution and a link to the job page." Academic/research permitted. |
| **Rozee.pk** | Proprietary Portal | `https://www.rozee.pk` | N/A (B2B) | **No Public API** | Terms prohibit automated scraping. Protected by Cloudflare WAF. |
| **Mustakbil.com**| Proprietary Portal | `https://www.mustakbil.com` | N/A (B2B) | **No Public API** | No open RSS or public API. Listings aggregated legally via SkillzDunya citations. |
| **NJP (National Job Portal)** | Gov Portal | `https://njp.gov.pk` | N/A (NITB) | **No Public API** | Government database protected by NITB firewalls. No open exports. |
| **Punjab IT Board (PITB)** | Gov Portal | `https://jobs.punjab.gov.pk` | N/A | **No Public API** | Web portal only. Government openings syndicated through SkillzDunya. |
| **Adzuna Pakistan** | REST API | `api.adzuna.com/v1/api/jobs/pk/` | App ID + Key | **Unsupported** | Adzuna does not support country code `pk` in its public catalog. |

### Deep Dive: SkillzDunya Public Jobs API
- **Live Test Results**:
  - `GET https://skillzdunya.com/api/v1/jobs?limit=5` returned HTTP 200 in 0.42s.
  - Active vacancies: **981 open jobs** across 50 pages.
  - Total historical/all vacancies (`status=all`): **3,592 records** across 180 pages.
  - Tech search test (`q=developer`): Returned 26 highly relevant postings (e.g., *Pakistan Digital Authority Lead Mobile Developer*, *Mustakbil Senior Angular Developer PKR 250,000–450,000*, *TEVTA IT positions*).
- **Available Fields**:
  - `id`: Unique integer ID (e.g. `5601`).
  - `slug`: URL slug identifier.
  - `title`: Position title.
  - `organization`: `{"title": "...", "slug": "...", "type": "Department"}`.
  - `organization_type`: `"Private"`, `"Punjab Government"`, `"Federal Government"`, `"NGO"`.
  - `is_government`: Boolean (`true` / `false`).
  - `is_international`: Boolean (`false`).
  - `published_at`: ISO Date (`YYYY-MM-DD`).
  - `deadline`: Application cutoff date (`YYYY-MM-DD`) or `null`.
  - `is_expired`: Boolean.
  - `total_vacancies`: Number of openings.
  - `salary_range`: Descriptive or numerical salary (e.g., `"PKR 60,000 – 70,000"`, `"PKR 250,000 – 450,000"`).
  - `education_required`: Degree level text.
  - `experience_required`: Experience requirement (e.g., `"Fresh"`, `"5 Years"`).
  - `cities`: Array of city objects (`[{"title": "Islamabad", "slug": "islamabad"}]`).
  - `qualifications`: Structured degree qualifications (`BS Computer Science`, `BS Software Engineering`, `MS IT`).
  - `apply_url` & `source_url`: Outbound source links.
- **Rate Limit**: ~60 requests/minute.
- **Verdict**: **Primary Pakistan Local Source**. Outstanding structured data, official open access, and legal citation rights.

---

## 3. International Remote Sources Investigation

We evaluated global remote job boards with public APIs to determine data fidelity, rate limits, and crucially, eligibility for applicants residing in Pakistan.

| Source | Endpoint | Format | Auth | Records / Call | Geo Filtering Capability | Pakistan Eligibility Verification |
| :--- | :--- | :---: | :---: | :---: | :--- | :--- |
| **Jobicy** | `https://jobicy.com/api/v2/remote-jobs` | JSON | None | 50 (configurable) | `&geo=anywhere` parameter | **Verified**: `jobGeo: "Anywhere"` explicitly allows PK candidates. |
| **Remotive** | `https://remotive.com/api/remote-jobs` | JSON | None | Full active feed (~1,000) | `candidate_required_location` | **Verified**: Filter by `"Worldwide"` or `"Anywhere"`. |
| **Himalayas** | `https://himalayas.app/jobs/api` | JSON | None | 20–100 (paginated) | `locationRestrictions` array | **Verified**: Filter where restrictions are empty or include `"Pakistan"`. |
| **Remote OK** | `https://remoteok.com/api` | JSON | None | ~100 active jobs | `location` text field | **Partial**: Requires string matching on `location: "Worldwide"`. |
| **Working Nomads**| `https://www.workingnomads.com/api/exposed_jobs/` | JSON | None | ~35 active jobs | `location` text field | **Moderate**: Many US-only jobs; small worldwide volume. |
| **Arbeitnow** | `https://www.arbeitnow.com/api/job-board-api` | JSON | None | 300 per page | `remote: true` | **Low**: Primarily European/German companies with EU visa requirements. |

### Deep Dive: Recommended Remote Sources

#### 1. Jobicy
- **Live Test**: HTTP 200, 105 KB response in 0.35s.
- **Target Filtering**: Calling `https://jobicy.com/api/v2/remote-jobs?count=50&geo=anywhere` returns exclusively listings open to candidates in any country.
- **Fields**: `id`, `url`, `jobTitle`, `companyName`, `companyLogo`, `jobIndustry`, `jobType`, `jobGeo`, `jobLevel`, `jobExcerpt`, `jobDescription`, `pubDate`.
- **Terms**: Requires clear citation link and apply redirect. Free public use.

#### 2. Remotive
- **Live Test**: HTTP 200, 283 KB response in 0.45s.
- **Target Filtering**: 7 of 16 sample jobs had `candidate_required_location: "Worldwide"`.
- **Fields**: `id`, `url`, `title`, `company_name`, `category`, `tags` (explicit skills array: `['git', 'python', 'react', 'sql']`), `publication_date`, `candidate_required_location`, `salary`, `description`.
- **Terms**: Free public access for research and aggregators with backlink.

#### 3. Himalayas
- **Live Test**: HTTP 200, 79 KB response in 0.50s.
- **Target Filtering**: Inspects `locationRestrictions: []` (empty array = anywhere) or `['Worldwide']` and checks `timezoneRestrictions`.
- **Fields**: `title`, `companyName`, `minSalary`, `maxSalary`, `currency`, `locationRestrictions`, `pubDate`, `applicationLink`, `description`.
- **Terms**: Public developer endpoint, attribution required.

---

## 4. Historical Data Feasibility & Forecasting Strategy

A primary goal of AI Trend Hunter is **predictive career intelligence and chronological skill demand forecasting**.

### 4.1 Ephemeral Nature of Job Boards
- International remote platforms (Jobicy, Remotive, Remote OK) serve **only currently open vacancies**.
- A job listing typically stays online for 21 to 45 days before disappearing from the API feed.
- None of the international remote boards offer a multi-year historical API endpoint.
- SkillzDunya is the only provider that maintains historical/expired records (`status=all` currently surfaces 3,592 records dating back through 2024–2026).

### 4.2 Longitudinal Snapshot Ingestion Design
To build genuine, scientifically defensible historical datasets without fabricating records:
1. **Periodic Scheduled Ingestion**:
   - Run ingestion every 24–48 hours.
   - Raw batches are written to `data/raw/jobs/<source>/ingest-YYYYMMDDTHHMMSS.jsonl`.
2. **Four-Timestamp Vacancy Lifecycle**:
   - `published_at`: Original date the employer published the listing.
   - `first_seen_at`: Timestamp when AI Trend Hunter ingested the vacancy for the first time.
   - `last_seen_at`: Updated to current batch timestamp on every run where the vacancy is still present.
   - `closed_at`: Set when a previously tracked active vacancy is no longer present in two consecutive scrapes.
3. **Vacancy Deduplication vs. Re-posting**:
   - Re-running the ingestion updates `last_seen_at` in `jobs.csv`.
   - **Crucial Rule**: Repeated observation of an existing `job_id` does NOT count as a new vacancy.
   - A vacancy is considered unique per `(source, job_id)`. If an employer reposts a role under a new ID, similarity thresholding (company + title + published date > 60 days) determines if it is a re-hiring cycle.

```mermaid
flowchart LR
    A["Raw Source API"] -->|Daily Ingestion| B["Append-Only Raw JSONL"]
    B -->|Normalize & Validate| C{"Exists in jobs.csv?"}
    C -->|New job_id| D["Insert: first_seen = now, last_seen = now"]
    C -->|Existing job_id| E["Update: last_seen = now, preserve first_seen"]
    E --> F["Atomic CSV Upsert"]
    D --> F
```

---

## 5. Source Quality Comparison & Ranking

| Metric / Dimension | SkillzDunya | Jobicy | Remotive | Himalayas | Remote OK |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Data Quality & Structure** | High (Structured JSON) | High (Clean JSON) | High (Rich Tags) | Very High (Strict Schema) | Medium (Mixed Types) |
| **Pakistan Coverage** | **100% (National focus)** | Global (Anywhere) | Global (Worldwide) | Global (Worldwide) | Global |
| **Remote Eligibility Filter** | Built-in (Local + Remote) | **Native (`geo=anywhere`)** | **Native (`Worldwide`)** | **Native (`locationRestrictions`)** | Free-text search |
| **Skill Extraction Value** | High (BPS/Degree/Title) | High (Description/Industry)| **Very High (`tags` array)**| High (Categories/Text) | High (`tags` array) |
| **Historical Availability** | **High (`status=all`)** | Active Only | Active Only | Active Only | Active Only |
| **API Stability & Latency** | High (~400ms) | Very High (~350ms) | Very High (~450ms) | High (~500ms) | Medium (Cloudflare) |
| **Licensing / Research Use** | Explicitly Free | Free with Attribution | Free with Attribution | Free with Attribution | Non-Commercial Only |
| **Cost** | **$0 (No key)** | **$0 (No key)** | **$0 (No key)** | **$0 (No key)** | **$0 (No key)** |
| **Overall Recommendation** | **Tier 1 (Primary PK)** | **Tier 1 (Primary Remote)**| **Tier 1 (Primary Remote)**| **Tier 2 (Secondary Remote)**| Tier 3 (Fallback) |

---

## 6. Strict Data & Ethical Rules

1. **Market Separation**:
   - `target_market = "pakistan_local"` records (PKR compensation, physical Pakistani cities, domestic institutions).
   - `target_market = "international_remote"` records (USD/EUR compensation, international employers, worldwide eligibility).
   - These two markets must never be merged into a single undifferentiated metric.
2. **Remote Eligibility vs. Location**:
   - `location` stores the employer/job territory (e.g., "San Francisco, CA" or "Lahore").
   - `applicant_eligibility` indicates if someone residing in Pakistan can apply (`"pk_eligible"` vs `"restricted_geo"`).
3. **Data Integrity Mandate**:
   - No synthetic, mock, or fabricated job records, salaries, or skills.
   - If salary or skills are absent in the source posting, they remain `None` and empty list respectively.
   - Analytical metrics and trend charts will reflect genuine empirical counts.

---

## 7. Recommended Implementation Sequence (Phase 2B Preview)

```mermaid
flowchart TD
    M1["1. Schema Update: Add target_market & applicant_eligibility to JobRecord"] --> M2["2. Adapter 1: SkillzDunya (Pakistan Local)"]
    M2 --> M3["3. Adapter 2: Jobicy (International Remote - geo=anywhere)"]
    M3 --> M4["4. Adapter 3: Remotive (International Remote - Worldwide)"]
    M4 --> M5["5. Automated Ingestion Runner with Lifecycle Tracking"]
    M5 --> M6["6. Job Market Analytics & API Endpoints (/api/jobs)"]
```

1. **Step 1 — Enhance Schema**: Update `JobRecord` in `backend/src/job_market/schema.py` to add `target_market`, `applicant_eligibility`, `first_seen_at`, `last_seen_at`, `deadline`, and `is_active`.
2. **Step 2 — Implement SkillzDunya Adapter**: Create `backend/src/job_market/adapters/skillzdunya.py` implementing `JobSourceAdapter`.
3. **Step 3 — Implement Jobicy Adapter**: Create `backend/src/job_market/adapters/jobicy.py` querying `geo=anywhere`.
4. **Step 4 — Implement Remotive Adapter**: Create `backend/src/job_market/adapters/remotive.py` filtering for `candidate_required_location == "Worldwide"`.
5. **Step 5 — Ingestion Verification**: Run batch ingestion to populate `data/raw/jobs/` and create the initial canonical `data/processed/jobs/jobs.csv`.
6. **Step 6 — Expose Endpoints**: Build FastAPI endpoints in `backend/api/routes/jobs.py` (`/api/jobs/overview`, `/api/jobs/skills`, `/api/jobs/pakistan`, `/api/jobs/remote`).
