# AI Trend Hunter Backend

The backend exposes the complete AI Trend Hunter data-mining and Career Intelligence engine through a high-performance FastAPI service consumed by the React + TypeScript frontend.

---

## 1. Architecture Overview

```text
backend/
├── api/
│   ├── core/           # Configuration, environment variables, CORS settings
│   ├── routes/         # HTTP endpoints (health, research, career)
│   ├── schemas/        # Pydantic v2 request/response contracts
│   ├── services/       # Business logic (research service, career service)
│   └── main.py         # FastAPI application factory & lifecycle management
├── data/
│   ├── raw/            # 5,000 arXiv papers CSV & immutable job JSONL batches
│   │   ├── arxiv_papers.csv
│   │   └── jobs/       # Append-only raw JSONL archives (Jobicy, SkillzDunya)
│   └── processed/      # Cleaned papers, TF-IDF matrix, clusters, canonical jobs.csv
│       ├── arxiv_papers_cleaned.csv
│       ├── clustered_papers.csv
│       ├── trend_analysis.csv
│       ├── opportunity_scores.csv
│       ├── tfidf_matrix.npz
│       ├── tfidf_matrix_metadata.json
│       └── jobs/
│           └── jobs.csv # Canonical deduplicated, skill-enriched job postings
├── models/             # Saved scikit-learn TF-IDF vectorizer & MiniBatchKMeans
├── reports/            # Complete academic analysis & engineering reports
├── scripts/            # Pilot ingestion runner & data utilities
├── src/                # Core algorithms & adapters
│   ├── data_collection.py  # arXiv paper harvester
│   └── job_market/         # Adapters, schema, NLP extraction, analytics, mining
│       ├── adapters/       # Concrete adapters for SkillzDunya & Jobicy
│       ├── analytics.py    # Market frequency, role/experience distributions
│       ├── association_mining.py # Support, Confidence, Lift calculation
│       ├── ingestion.py    # Canonical deduplication & lifecycle tracking
│       ├── job_matching.py # Overlap match scoring & apply link preservation
│       ├── predictive.py   # Chronological forecasting & forecast readiness
│       ├── recommendation.py # Transparent personalized skill scoring
│       ├── schema.py       # Pydantic JobRecord contract & normalizer
│       └── skill_extraction.py # NLP taxonomy, alias normalization, evidence
├── tests/              # 49 unit, integration, and E2E validation tests
│   ├── test_api.py
│   ├── test_career_intelligence.py
│   ├── test_e2e_validation.py
│   ├── test_job_adapters.py
│   └── test_job_market_ingestion.py
├── venv/               # Existing working Python 3.12 environment
├── requirements.txt
└── README.md
```

---

## 2. Technology Stack

- **Python**: 3.12 (inside existing `venv`)
- **Web Framework**: FastAPI 0.115+, Uvicorn (ASGI)
- **Data Validation**: Pydantic v2
- **Data Science & ML**: Scikit-learn, NumPy, Pandas, SciPy, Joblib, NLTK
- **HTTP & Security**: Requests, Certifi, Starlette TestClient, `unittest`

---

## 3. Launching the Backend API

From the project root:

```powershell
Set-Location D:\AI-Trend-Hunte
$bundle = (& ".\backend\venv\Scripts\python.exe" -m certifi)
$env:REQUESTS_CA_BUNDLE = $bundle
$env:SSL_CERT_FILE = $bundle
$env:PYTHONPATH = "backend"
.\backend\venv\Scripts\python.exe -m uvicorn api.main:app --host 127.0.0.1 --port 8000 --reload
```

- **Interactive Swagger Documentation**: <http://127.0.0.1:8000/docs>
- **ReDoc Technical Interface**: <http://127.0.0.1:8000/redoc>
- **OpenAPI Schema Specification**: <http://127.0.0.1:8000/openapi.json>

---

## 4. API Endpoints Reference

All service endpoints are registered under `/api`.

### 4.1 System & Health
| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/` | Root service metadata and version |
| `GET` | `/api/health` | Health check, artifact verification, paper counts |

### 4.2 Research Intelligence (arXiv)
| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/research/overview` | Corpus totals, dates, top categories, top topics |
| `GET` | `/api/research/topics` | 12 research topic summaries, representative keywords |
| `GET` | `/api/research/trends` | Yearly activity counts and growth rates (2022-2026) |
| `GET` | `/api/research/opportunities` | Ranked research opportunity scores with gap indicators |
| `GET` | `/api/research/clusters` | K-Means cluster summaries |
| `GET` | `/api/research/papers` | Paginated papers with search, year, and cluster filters |

### 4.3 Career Intelligence & Job Market
| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/career/skills` | Top demanded skills, Pakistan vs. Remote breakdown |
| `GET` | `/api/career/rules` | Mined association rules (Support, Confidence, Lift) |
| `POST` | `/api/career/recommend` | Scored personalized skill recommendations |
| `POST` | `/api/career/match-jobs` | Real job vacancies matching user profile |
| `GET` | `/api/career/trends` | Predictive momentum & forecast readiness disclosure |
| `POST` | `/api/career/extract-skills` | Extracts skills and evidence offsets from raw text |

---

## 5. Running Backend Tests

Run all 49 backend unit, integration, and E2E validation tests:

```powershell
Set-Location D:\AI-Trend-Hunte
$bundle = (& ".\backend\venv\Scripts\python.exe" -m certifi)
$env:REQUESTS_CA_BUNDLE = $bundle
$env:SSL_CERT_FILE = $bundle
$env:PYTHONPATH = "backend"
.\backend\venv\Scripts\python.exe -m unittest discover -s backend/tests -v
```

All 49 tests execute in ~8 seconds and pass with 100% success.
