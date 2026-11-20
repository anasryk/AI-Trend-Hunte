# Job-market integration foundation

This is an architecture boundary for a later data-backed product phase. It is
not a job-market data product: no provider, source credentials, job records,
skill-demand statistics, forecast, or recommendation model are included.

## What exists today

- The existing arXiv collection and research-analysis pipeline stays under
  `src/`, with its current input/output paths and trained artifacts unchanged.
- `src/job_market/schema.py` defines a canonical validated job record and maps
  common source field names into it.
- `src/job_market/ingestion.py` accepts an injected source adapter, archives
  source records to JSONL, validates and normalizes accepted records, counts
  rejected and duplicate batch records, and atomically upserts the processed
  CSV by `job_id`.
- The package protocols do not implement networking, scraping, provider
  selection, credentials, or collection scheduling.
- `src/skill_extraction/`, `src/forecasting/`, and `src/recommendations/` are
  module boundaries only. They contain no models or business logic yet.

## Data layout

```text
backend/
├── data/
│   ├── raw/                         # Existing arXiv raw file remains in place
│   │   └── jobs/<source>/*.jsonl    # Append-only, unmodified source snapshots
│   └── processed/
│       ├── <existing arXiv outputs> # Existing paths remain unchanged
│       └── jobs/jobs.csv            # Canonical, validated and deduplicated rows
├── src/
│   ├── job_market/                  # Canonical contract and provider-neutral ingestion
│   ├── skill_extraction/            # Future extraction, taxonomy, associations
│   ├── forecasting/                 # Future baselines, temporal evaluation, forecasts
│   └── recommendations/             # Future career-profile matching and ranking
├── api/
│   ├── routes/                      # Existing health/research routes stay unchanged
│   ├── schemas/                     # Future market/career response contracts
│   └── services/                    # Future job/skill/forecast/recommendation services
└── models/                          # Existing research model paths stay unchanged
```

The job ingestion paths are available through
`IngestionPaths.from_backend_root(backend_root)`. The default raw root is
`data/raw/jobs/`; the processed file is `data/processed/jobs/jobs.csv`.
`data/raw/external/` should be added only if a real, approved external source
requires it; it is not created speculatively.

## Canonical job record

`JobRecord` supports:

- `job_id`, `title`, `description`, `company`
- `required_skills`, `preferred_skills`
- `experience_level`, `employment_type`, `location`, `work_mode`
- Optional `salary_min`, `salary_max`, and `salary_currency`
- Optional `published_at`
- Required `source` attribution and validated `original_url`

Missing optional source fields are represented as `None`, empty skill arrays,
or `work_mode="unknown"`. Salary values must be finite and non-negative, and
the minimum cannot exceed the maximum. Provider-specific adapters should map
source identifiers into stable IDs and retain source attribution and original
URLs. Duplicate `job_id` values inside a batch keep the first valid row;
later ingestions upsert that ID so updated listings can be reflected.

The raw batch preserves source records (JSON-serializable fields are retained;
otherwise values are stringified) even when a row fails canonical validation.
Invalid rows are logged and counted, not written to the processed CSV. An
adapter exception is surfaced; the raw partial batch remains available for
inspection and the processed upsert is not performed.

## Adding a source

Implement `JobSourceAdapter` only after selecting a real provider and reviewing
its official API, terms of service, rate limits, attribution rules, and data
retention requirements. Prefer an official API or permitted data export.
Do not scrape a site without confirming that access is allowed. Keep network
transport in the adapter and source-specific field mapping at the ingestion
boundary; do not put provider code in the schema, research API, or frontend.
Never collect applicant personal information.

## Future ML boundaries

1. `skill_extraction/`: skill phrase extraction, canonical skill mapping,
   job-role/technology classification, co-occurrence and association mining.
2. `forecasting/`: historical demand series and baselines, then chronological
   train/test splits and rolling time-based validation. Compare suitable naive
   and seasonal baselines using documented scale-aware metrics (for example
   MAE/RMSE and MASE where appropriate). Never train or report evaluation
   metrics without licensed, dated job data.
3. `recommendations/`: match a user-provided career profile to validated
   observed skills and roles. Keep explicit consent and data minimization in
   scope before storing personal profiles.

Research-paper activity and employment demand must remain separate measures.
The arXiv sample is not a proxy for hiring demand, job availability, salaries,
or career outcomes.

## Future API extension

Do not register these routes until their datasets, schemas, and service logic
are ready. Proposed boundaries:

| Route | Future responsibility |
|---|---|
| `/api/market/overview` | Data coverage, source freshness, and collection quality |
| `/api/market/skills` | Observed skill taxonomy and co-occurrence summaries |
| `/api/market/demand` | Historical counts with source and time-window context |
| `/api/market/forecast` | Evaluated forecast values, horizon, baseline, and uncertainty |
| `/api/career/profile` | Validated user-controlled profile operations |
| `/api/career/recommendations` | Evidence-backed skill/role recommendations |
| `/api/jobs/search` | Paginated search over normalized records |

Integrate through separate Pydantic schemas, routers, and services, following
the existing `api/routes/research.py` → `api/services/research_service.py`
pattern. Include source, period, and coverage metadata; keep unavailable
market data as an explicit service-unavailable response rather than an empty
success-shaped payload. Preserve all existing `/api/research/*` contracts.

## Frontend extension

Keep the current six routes and shared design system. When real market
functionality exists, add feature modules for Market Intelligence, Skill
Demand, Demand Forecast, Career Profile, Recommendations, and Job Explorer;
give each a typed API service and response contract. Add navigation and routes
only with working backend functionality. Do not represent arXiv counts as job
demand, and do not add placeholder pages or charts.

## Configuration and deployment

The frontend API root is configured through `VITE_API_BASE_URL` (see
`frontend/.env.example`). The backend root and CORS allow-list use
`AI_TREND_HUNTER_BACKEND_ROOT` and `AI_TREND_HUNTER_CORS_ORIGINS`. The current
CORS defaults are for local development; production deployments must set an
explicit allow-list for their deployed frontend origin. Do not commit `.env`
files, API keys, or provider credentials. Keep development and deployment
configuration outside the source-controlled examples.
