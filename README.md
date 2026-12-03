# AI Trend Hunter: Predictive Career Intelligence Platform

[![Python](https://img.shields.io/badge/Python-3.12-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688.svg)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-18-61dafb.svg)](https://react.dev/)
[![TypeScript](https://img.shields.io/badge/TypeScript-5.6-3178c6.svg)](https://www.typescriptlang.org/)
[![Vite](https://img.shields.io/badge/Vite-7.3-646cff.svg)](https://vitejs.dev/)
[![License](https://img.shields.io/badge/License-Academic%20Use-green.svg)]()

> **AI Trend Hunter** is a data-driven Career Intelligence platform bridging academic research trends with real-world labour market demand. It answers the critical career question:
> 
> *"Which technology skills should I learn next to maximize my opportunities in Pakistan and international remote labour markets?"*

---

## 1. Project Purpose & Problem Statement

Technical professionals and students frequently face a disconnect between academic research velocity and actual industry hiring requirements. While frontier technologies emerge rapidly in academic literature (e.g., Large Language Models, Multi-Modal Systems, Distributed Cloud AI), learners often struggle to identify which skills translate into high-demand, well-compensated career pathways in their local job markets (specifically Pakistan) or in worldwide remote roles open to Pakistani applicants.

Generic job boards provide raw keyword searches without career guidance, while AI chatbots hallucinate employment guarantees and salary statistics. **AI Trend Hunter** provides an evidence-based, transparent platform that mines:
1. **Academic Research Velocity**: 5,000 arXiv research papers clustered into semantic technical topics.
2. **Industry Hiring Demand**: Verified vacancies collected from domestic Pakistan job feeds (SkillzDunya) and international remote opportunities (Jobicy).
3. **Data-Driven Career Recommendations**: Association rule mining (Support, Confidence, Lift) and transparent scoring formulas without fabricated promises.

---

## 2. Core Objectives & Unique Contribution

- **Cross-Domain Intelligence**: Synthesizes academic literature momentum with live market hiring signals to compute a *Research-to-Industry Momentum Index*.
- **Market Decoupling**: Explicitly separates geographic job location from applicant eligibility (`pk_eligible`, `worldwide`, `restricted_geo`), ensuring remote jobs are never conflated with Pakistan-eligible vacancies without evidence.
- **NLP Skill Taxonomy**: Employs a maintained 40+ technology taxonomy with alias normalization and context disambiguation, eliminating common false positives.
- **Affinity & Association Mining**: Applies Market Basket Analysis to discover which technologies naturally co-occur in employer requirements.
- **Transparent Recommendation Scoring**: Recommends personalized learning paths using weighted multi-factor formulas (Market Demand $40\%$, Target Role Fit $35\%$, Skill Synergy $25\%$).
- **Scientific Honesty & Forecast Readiness**: Uses chronological holdout evaluation on complete yearly data (2022–2025 across 12 clusters; train: 2022–2024, test: 2025). The Naive Persistence Baseline achieves an MAE of **8.17 papers**, outperforming linear extrapolation (MAE: **10.00 papers**), while single-snapshot job datasets are documented as "Forecast-Ready" rather than fabricating artificial time-series variance.

---

## 3. Technology Stack & Architecture

```
AI-Trend-Hunter/
├── backend/
│   ├── api/
│   │   ├── core/           # Configuration, environment, CORS settings
│   │   ├── routes/         # REST API endpoints (health, research, career)
│   │   ├── schemas/        # Pydantic v2 validation contracts
│   │   ├── services/       # Business logic (research service, career service)
│   │   └── main.py         # FastAPI application factory
│   ├── data/
│   │   ├── raw/            # 5,000 arXiv papers CSV & immutable job JSONL batches
│   │   └── processed/      # Cleaned papers, TF-IDF matrix, clusters, canonical jobs.csv
│   ├── models/             # Saved scikit-learn TF-IDF vectorizer & MiniBatchKMeans
│   ├── reports/            # Data mining reports and validation figures
│   ├── src/                # Core algorithms
│   │   ├── data_collection.py  # arXiv harvester
│   │   └── job_market/         # Adapters, extraction, analytics, mining, matching
│   ├── tests/              # 49 unit, integration, and E2E validation tests
│   └── venv/               # Dedicated Python 3.12 virtual environment
└── frontend/
    ├── src/
    │   ├── components/     # UI components (MetricCard, ScoreBar, States)
    │   ├── layouts/        # AppLayout shell and responsive navigation
    │   ├── pages/          # 7 Pages (Dashboard, Career, Explorer, Topics, Trends, Opportunities, Methodology)
    │   ├── services/       # Axios API client
    │   └── types/          # TypeScript interfaces matching API schemas
    └── package.json
```

- **Backend**: Python 3.12, FastAPI, Uvicorn, Pydantic v2, Scikit-learn, NumPy, Pandas, NLTK, Certifi, Requests.
- **Frontend**: React 18, TypeScript 5.6, Vite 7.3, Lucide React, Axios, React Router 6.

---

## 4. Datasets & Source Attribution

| Dataset | Scope | Source / Attribution | Role in Platform |
|---|---|---|---|
| **arXiv Research Corpus** | 5,000 papers (2022–2026) | arXiv.org open access API | Academic topic clustering (12 clusters), opportunity scoring, research velocity |
| **Pakistan Domestic Jobs** | 40 canonical records | SkillzDunya Public API (`skillzdunya.com/api/v1/jobs`) | Local Pakistan labour demand, institutional requirements |
| **International Remote Jobs** | 20 canonical records | Jobicy Remote API (`jobicy.com/api/v2/remote-jobs?geo=anywhere`) | Global remote demand open to Pakistani applicants |

All raw provider responses are archived in append-only UTC-timestamped JSONL files (`backend/data/raw/jobs/`) preserving provenance and attribution.

---

## 5. Data Mining & NLP Methodologies

### 5.1 Academic Research Mining
- **Text Vectorization**: TF-IDF vectorizer ($5,000$ documents, $3,000$ features, sublinear term frequency scaling).
- **Topic Clustering**: `MiniBatchKMeans` ($k=12$ clusters) discovering semantic research areas (LLMs, Computer Vision, Reinforcement Learning, Diffusion Models, etc.).
- **Research Opportunity Index**: Multi-factor ranking:
  $$\text{Score} = w_1 \cdot \text{Growth} + w_2 \cdot \text{Consistency} + w_3 \cdot \text{RecentActivity} + w_4 \cdot (1 - \text{Frequency}) + w_5 \cdot \text{KeywordBreadth}$$

### 5.2 NLP Skill Extraction Pipeline
- **Taxonomy**: 40+ technologies across Programming Languages, Web Frameworks, AI/Data, Cloud/DevOps, and Databases.
- **Alias Normalization**:
  - `k8s` $\rightarrow$ `Kubernetes`
  - `postgres` $\rightarrow$ `PostgreSQL`
  - `react.js` $\rightarrow$ `React`
  - `golang` $\rightarrow$ `Go`
  - `sklearn` $\rightarrow$ `scikit-learn`
- **Context Disambiguation**: Employs boundary conditions and context matching to prevent false positives (e.g. common verb "go", "mali", "sweeper", or "send CV" never trigger skill detections).
- **Evidence Span Tracking**: Records matched alias, source field, start/end character offsets, and confidence (1.0 for canonical names, 0.95 for aliases).

### 5.3 Association Rule Mining (Skill Synergy)
Evaluates co-occurring skills across vacancies using Market Basket Analysis:
- **Support**: $\text{Support}(A \cap B) = \frac{\text{Count}(A \cap B)}{N}$
- **Confidence**: $\text{Confidence}(A \rightarrow B) = \frac{\text{Support}(A \cap B)}{\text{Support}(A)}$
- **Lift**: $\text{Lift}(A \rightarrow B) = \frac{\text{Confidence}(A \rightarrow B)}{\text{Support}(B)}$
  - $\text{Lift} > 1.0$: Strong complementary synergy (e.g. Docker $\rightarrow$ Python has $\text{Lift} = 4.0\text{x}$).

### 5.4 Recommendation & Job Matching Formulas

#### Skill Recommendation Formula
For each candidate skill $k$ missing from the user's profile:
$$\text{Score}(k) = 0.40 \cdot \text{DemandScore}(k) + 0.35 \cdot \text{RoleFitScore}(k) + 0.25 \cdot \text{SynergyLift}(k)$$
- **Priority Tiers**: High Priority ($\ge 65$), Medium Priority ($45-64$), Growth / Exploration ($< 45$).

#### Real Job Match Formula
For each vacancy $j$:
$$\text{MatchScore}(j) = \min\left(100, \left(\frac{|\text{UserSkills} \cap \text{JobSkills}_j|}{\max(1, |\text{JobSkills}_j|)} \times 80\right) + \text{RoleBonus}(20\text{ pts})\right)$$

---

## 6. Predictive Intelligence & Limitations

### Validated Research Forecasting
- Evaluated on 5,000 arXiv papers spanning 2022–2026 with chronological holdout testing across all 12 topic clusters (train on complete years: 2022–2024, test on out-of-sample complete year: 2025; 2026 excluded as an incomplete partial year).
- **Naive Persistence Baseline**: $\text{MAE} = 8.17\text{ papers}$.
- **Linear Trend Extrapolation**: $\text{MAE} = 10.00\text{ papers}$.
- Empirically demonstrates that naive persistence is the superior baseline when yearly cluster sample volumes stabilize.

### Job Market Forecast Readiness Disclosure
The job dataset currently represents a pilot snapshot collected on 2026-11-21. To maintain scientific integrity, **no synthetic future job demands are fabricated**. The ingestion engine is architected with append-only JSONL logging and monotonic lifecycle timestamps (`first_seen_at`, `last_seen_at`), ready to feed rolling-window ARIMA models once 30+ longitudinal snapshots are accumulated via scheduled polling.

---

## 7. Installation & Quick Start

### Prerequisites
- Windows 10/11 (or Linux / macOS)
- Python 3.12 (inside existing `backend/venv`)
- Node.js 18+ and npm

### 1. Start the FastAPI Backend

Open **Terminal 1**:
```powershell
Set-Location D:\AI-Trend-Hunte
$bundle = (& ".\backend\venv\Scripts\python.exe" -m certifi)
$env:REQUESTS_CA_BUNDLE = $bundle
$env:SSL_CERT_FILE = $bundle
$env:PYTHONPATH = "backend"
.\backend\venv\Scripts\python.exe -m uvicorn api.main:app --host 127.0.0.1 --port 8000 --reload
```
- API Base URL: `http://127.0.0.1:8000`
- Interactive Swagger UI: `http://127.0.0.1:8000/docs`
- ReDoc Documentation: `http://127.0.0.1:8000/redoc`

### 2. Start the React Frontend

Open **Terminal 2**:
```powershell
Set-Location D:\AI-Trend-Hunte\frontend
npm run dev
```
- Open your browser at: `http://localhost:5173`
- Career Intelligence Hub: `http://localhost:5173/career`

### 3. Run the Verification Test Suite

```powershell
Set-Location D:\AI-Trend-Hunte
$bundle = (& ".\backend\venv\Scripts\python.exe" -m certifi)
$env:REQUESTS_CA_BUNDLE = $bundle
$env:SSL_CERT_FILE = $bundle
$env:PYTHONPATH = "backend"

# Run all 49 backend unit, integration, and E2E tests
.\backend\venv\Scripts\python.exe -m unittest discover -s backend/tests -v

# Run frontend typecheck & production build
npm --prefix frontend run typecheck
npm --prefix frontend run build
```

---

## 8. API Endpoint Reference

| Category | Method | Endpoint | Description |
|---|---|---|---|
| **System** | `GET` | `/` | Service root and metadata |
| | `GET` | `/api/health` | Health check and artifact readiness |
| **Research** | `GET` | `/api/research/overview` | Corpus overview, sample counts, top topics |
| | `GET` | `/api/research/topics` | 12 research topic clusters and keywords |
| | `GET` | `/api/research/trends` | Yearly activity trends and growth rates |
| | `GET` | `/api/research/opportunities` | Ranked research opportunities with gap scores |
| | `GET` | `/api/research/clusters` | K-Means cluster summaries |
| | `GET` | `/api/research/papers` | Paginated papers with search, year, and cluster filters |
| **Career** | `GET` | `/api/career/skills` | Top demanded skills, Pakistan vs Remote breakdown |
| | `GET` | `/api/career/rules` | Mined association rules (Support, Confidence, Lift) |
| | `POST` | `/api/career/recommend` | Personalized skill recommendations scored against user profile |
| | `POST` | `/api/career/match-jobs` | Real job vacancies matching user profile with apply links |
| | `GET` | `/api/career/trends` | Predictive momentum, research evaluation, forecast readiness |
| | `POST` | `/api/career/extract-skills` | Extracts skills and evidence offsets from arbitrary text |

---

## 9. Application UI Walkthrough

The React client features 7 integrated pages:

1. **Dashboard (`/`)**: High-level intelligence metrics, recent research volume, top emerging fields, and dataset notices.
2. **Career Intelligence (`/career`)**:
   - *Tab 1: Skill Recommender*: Profile input with interactive tag chips, quick-add buttons, transparent score bars, and narrative justifications.
   - *Tab 2: Market Comparison*: Comparative table contrasting Pakistan Local vs. International Remote demand and salary disclosures.
   - *Tab 3: Skill Association Rules*: Interactive association table filterable by minimum Lift.
   - *Tab 4: Real Job Matches*: Real matching job cards with match percentage, green matching chips, amber missing chips, and direct application links.
   - *Tab 5: Predictive Momentum*: Cross-domain momentum index and time-series forecast readiness disclosures.
3. **Research Explorer (`/explorer`)**: Searchable, filterable catalogue of all 5,000 arXiv papers.
4. **AI Topics (`/topics`)**: Centroid profiles, keywords, and cluster shares.
5. **Trend Analysis (`/trends`)**: Yearly publication trajectories (2022–2026).
6. **Opportunity Finder (`/opportunities`)**: Underexplored topic rankings.
7. **Methodology (`/methodology`)**: Mathematical formulas and academic integrity disclaimers.

```
+-----------------------------------------------------------------------------------+
|  AI Trend Hunter - Career Intelligence Hub (/career)                              |
+-----------------------------------------------------------------------------------+
|  [Tab 1: Recommendations] [Tab 2: Market] [Tab 3: Rules] [Tab 4: Jobs] [Tab 5]    |
|                                                                                   |
|  +---------------------------+  +----------------------------------------------+  |
|  | Your Career Profile       |  | Top Recommended Skills for You               |  |
|  | Current Skills:           |  | 1. Docker (Score: 78.5) [High Priority]      |  |
|  | [Python x] [SQL x]        |  |    Demand: 75% | Role Fit: 80% | Lift: 4.0x  |  |
|  | Role: Software Engineer   |  |    Evidence: Present in 16.7% of roles...    |  |
|  | Market: Both Markets      |  | 2. Kubernetes (Score: 72.1) [High Priority]  |  |
|  | [Update Recommendations]  |  | 3. Linux (Score: 68.4) [High Priority]       |  |
|  +---------------------------+  +----------------------------------------------+  |
+-----------------------------------------------------------------------------------+
```

---

## 10. Academic Integrity & Ethics Statement

- **Zero Hallucination Policy**: No job vacancies, salary figures, skill demand percentages, or predictive forecasts are fabricated.
- **Attribution**: Every vacancy links back to its verified origin (`SkillzDunya` or `Jobicy`).
- **Eligibility Accuracy**: Global remote eligibility is verified via `jobGeo` metadata; Pakistan eligibility is never claimed on remote listings without explicit evidence.
- **Reproducibility**: All models and processed datasets are deterministically versioned in `backend/data/processed/` and `backend/models/`.

---

## 11. Authors & Academic Submission

Developed for the final demonstration and academic project submission for **AI Trend Hunter**.  
Full technical audit and ingestion reports are archived in `backend/reports/`:
- [career_intelligence_engine_report.md](file:///d:/AI-Trend-Hunte/backend/reports/career_intelligence_engine_report.md)
- [job_ingestion_pilot.md](file:///d:/AI-Trend-Hunte/backend/reports/job_ingestion_pilot.md)
- [job_source_research.md](file:///d:/AI-Trend-Hunte/backend/reports/job_source_research.md)
