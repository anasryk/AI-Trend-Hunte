# AI Trend Hunter Backend

The backend exposes the completed AI Trend Hunter data-mining results through a
read-only FastAPI service consumed by the React + TypeScript frontend. The
optional job-market ingestion package is provider-neutral scaffolding only; it
does not collect job data or alter the arXiv analysis pipeline.

## Architecture

```text
backend/
├── api/
│   ├── core/       # Environment-backed paths and CORS settings
│   ├── routes/     # Health and research HTTP endpoints
│   ├── schemas/    # Pydantic response models
│   ├── services/   # Cached, validated access to saved artifacts
│   └── main.py     # FastAPI application
├── data/
│   ├── raw/        # Original arXiv metadata CSV
│   └── processed/  # Cleaned papers, TF-IDF, clusters, trends, scores
├── models/         # Saved TF-IDF vectorizer and MiniBatchKMeans model
├── reports/        # Five analysis reports and generated figures
├── src/            # Original data collection and data-mining modules
│   ├── job_market/ # Canonical job record and provider-neutral ingestion
│   ├── skill_extraction/ # Future module boundary only
│   ├── forecasting/      # Future module boundary only
│   └── recommendations/ # Future module boundary only
├── docs/           # Integration architecture notes
├── tests/          # API tests
├── venv/           # Existing working Python environment
├── requirements.txt
└── README.md
```

The API reads the existing 5,000-paper sample and saved analysis outputs. It
validates required files, paper IDs/order, cluster totals, score ranges, and
the saved model payload. Artifacts are loaded once per process, not once per
request. `AI_TREND_HUNTER_BACKEND_ROOT` can override the default root, and
`AI_TREND_HUNTER_CORS_ORIGINS` can set comma-separated allowed browser origins.
Defaults permit local React development on ports 3000 and 5173.

## Technology

- Python 3.12
- FastAPI, Uvicorn, Pydantic
- Pandas, NumPy, Scikit-learn, SciPy, Joblib
- Existing data-mining dependencies in `requirements.txt`
- `unittest` and FastAPI `TestClient` for API verification

The unused Python Plotly dependency from the removed Streamlit dashboard is
not part of the backend requirements; charts are rendered by the React
frontend. `tqdm` remains available transitively through NLTK.

The existing environment is `venv`; it is reused rather than recreated.

The job-market data layout, canonical schema, source-adapter contract, future
ML boundaries, and proposed API extension points are documented in
[`docs/JOB_MARKET_INTEGRATION.md`](./docs/JOB_MARKET_INTEGRATION.md). No market
or career endpoints are registered until real, approved data is available.

## Install dependencies

From `backend/`, install the declared API and data-mining dependencies into the
existing environment:

```powershell
.\venv\Scripts\python.exe -m pip install -r .\requirements.txt
```

This installs missing requirements only as needed. It does not retrain models
or regenerate datasets. The dependency manifest no longer includes the former
web UI package.

## Start the API

From `backend/`:

```powershell
.\venv\Scripts\python.exe -m uvicorn api.main:app --host 127.0.0.1 --port 8000
```

From the project root:

```powershell
Set-Location .\backend
.\venv\Scripts\python.exe -m uvicorn api.main:app --host 127.0.0.1 --port 8000
```

Interactive Swagger documentation: <http://127.0.0.1:8000/docs>  
ReDoc: <http://127.0.0.1:8000/redoc>

## API endpoints

All service endpoints are under `/api`.

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/health` | API status, artifact availability, dataset readiness |
| `GET` | `/api/research/overview` | Record/date totals, sample counts, categories, top topics, limitations |
| `GET` | `/api/research/topics` | Existing cluster-derived topic summaries and keywords |
| `GET` | `/api/research/trends` | Saved yearly topic counts and existing trend indicators |
| `GET` | `/api/research/opportunities` | Saved opportunity rankings and their research-only interpretation |
| `GET` | `/api/research/papers` | Paginated paper search and filtering |
| `GET` | `/api/research/clusters` | Cluster sizes, shares, keywords, and saved topic indicators |

### Paper query parameters

`/api/research/papers` accepts:

| Parameter | Type | Constraints |
|---|---|---|
| `page` | integer | 1 or greater; default 1 |
| `page_size` | integer | 1–100; default 20 |
| `search` | string | Optional title/abstract substring, up to 200 characters |
| `year` | integer | Optional 2022–2026 publication year |
| `category` | string | Optional exact arXiv category, e.g. `cs.CV` |
| `cluster_id` | integer | Optional saved cluster ID 0–11 |

Filters combine together. An invalid parameter returns HTTP 422. A missing or
invalid required artifact returns HTTP 503 on data endpoints; health remains
available and reports `"status": "degraded"`.

### Example responses

`GET /api/health`:

```json
{
  "status": "ready",
  "version": "1.0.0",
  "dataset_ready": true,
  "paper_count": 5000,
  "cluster_count": 12,
  "required_artifacts": {
    "raw_dataset": true,
    "cleaned_dataset": true,
    "tfidf_matrix": true,
    "tfidf_metadata": true,
    "clustered_papers": true,
    "trend_analysis": true,
    "opportunity_scores": true,
    "tfidf_vectorizer": true,
    "cluster_model": true
  },
  "warnings": []
}
```

`GET /api/research/overview` (abbreviated):

```json
{
  "total_papers": 5000,
  "dataset_date_range": {
    "start": "2022-01-01",
    "end": "2026-11-12"
  },
  "cluster_count": 12,
  "topic_count": 12,
  "yearly_sample_counts": {
    "2022": 1000,
    "2023": 1000,
    "2024": 1000,
    "2025": 1000,
    "2026": 1000
  },
  "top_categories": [
    {"category": "cs.LG", "papers": 2255},
    {"category": "cs.AI", "papers": 1743},
    {"category": "cs.CV", "papers": 1693}
  ],
  "top_emerging_topic": {
    "cluster_id": 4,
    "topic_name": "optimization / llm",
    "cluster_name": "optimization / llm",
    "paper_count": 2352,
    "sample_share_percent": 47.04,
    "representative_keywords": [
      "optimization", "llm", "llms", "model", "prediction"
    ],
    "emerging_topic_score": 75.6847,
    "research_opportunity_score": 59.823
  },
  "top_research_opportunity": {
    "cluster_id": 6,
    "topic_name": "language model / large",
    "cluster_name": "model / language",
    "paper_count": 208,
    "sample_share_percent": 4.16,
    "representative_keywords": [
      "model", "language model", "language", "large", "large language"
    ],
    "emerging_topic_score": 45.9541,
    "research_opportunity_score": 76.1955
  },
  "limitations": [
    "The dataset is a fixed quota sample selected from early and late submissions, not a representative sample of all arXiv publications."
  ]
}
```

`GET /api/research/papers?page=1&page_size=1`:

```json
{
  "papers": [
    {
      "paper_id": "2611.17336",
      "title": "Back to Pixels: Lifting Latent Video Diffusion into Pixel Space",
      "abstract": "Frontier video generation models work in a VAE latent space that compresses video in both space and time. This compression made training tractable, but now limits high-resolution, controllable, and interactive generation ...",
      "published": "2026-11-12T18:59:55Z",
      "publication_year": 2026,
      "authors": [
        "Yanke Song", "Shuo Chen", "Chris Rockwell", "Guande He",
        "Nan Liu", "Desai Xie", "Tianpei Gu", "Yong-Hyun Park",
        "Aryan V S", "Dennis Yuren Menn", "Ming-Hsuan Yang", "Xun Huang"
      ],
      "categories": ["cs.CV"],
      "paper_url": "http://arxiv.org/abs/2611.17336v1",
      "cluster_id": 4,
      "cluster_name": "optimization / llm",
      "topic_name": "optimization / llm"
    }
  ],
  "total": 5000,
  "page": 1,
  "page_size": 1,
  "pages": 5000
}
```

Examples above are drawn from the existing API responses and saved artifacts.

## Data-mining artifacts and limitations

The completed pipeline and its outputs remain available under `src/`, `data/`,
`models/`, and `reports/`. The API does not recollect data, rerun EDA or
preprocessing, rebuild TF-IDF, retrain clustering, or recalculate trend scores.

The 5,000 records were selected with a fixed 1,000-paper yearly quota from
early and late submissions. Annual counts therefore describe this sample, not
total arXiv publication activity. The 2026 records are incomplete. K-Means
clusters are exploratory and may be broad or overlapping. Emerging Topic and
Research Opportunity Scores are relative, research-based indicators; they are
not commercial demand, probabilities, or guarantees.

## Tests

From `backend/`, run the automated API tests using the existing interpreter:

```powershell
.\venv\Scripts\python.exe -m unittest discover -s .\tests -v
```

Tests cover health/readiness, response validation, saved totals and clusters,
trend/opportunity outputs, pagination, search, combined filters, empty results,
missing artifacts, CORS preflight, and invalid query parameters.
