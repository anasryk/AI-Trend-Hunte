# AI Trend Hunter — Live Academic Demonstration Guide

**Project**: AI Trend Hunter  
**Location**: `D:\AI-Trend-Hunte`  
**Target Markets**:
1. **Pakistan Domestic Tech Jobs** (`target_market = "pakistan_local"`)
2. **International Remote Jobs** (`target_market = "international_remote"`, open to applicants from Pakistan)

---

## 1. Quick Startup Commands

Open two separate PowerShell terminal windows.

### Terminal 1: Start Backend API (FastAPI)
```powershell
cd D:\AI-Trend-Hunte

# 1. Configure SSL certificate bundle and Python path
$bundle = (& ".\backend\venv\Scripts\python.exe" -m certifi)
$env:REQUESTS_CA_BUNDLE = $bundle
$env:SSL_CERT_FILE = $bundle
$env:PYTHONPATH = "backend"

# 2. Launch FastAPI backend on port 8000
.\backend\venv\Scripts\python.exe -m uvicorn api.main:app --host 127.0.0.1 --port 8000 --reload
```

### Terminal 2: Start Frontend Client (React + Vite)
```powershell
cd D:\AI-Trend-Hunte

# Launch React + TypeScript frontend on port 5173
npm --prefix frontend run dev
```

---

## 2. Local Service URLs

| Interface | Local URL | Description |
|---|---|---|
| **Web Application** | [http://127.0.0.1:5173/](http://127.0.0.1:5173/) | Interactive React 18 dashboard & career hub |
| **API Root** | [http://127.0.0.1:8000/](http://127.0.0.1:8000/) | Backend metadata and version payload |
| **Interactive OpenAPI Docs** | [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs) | Swagger UI testing all 12 research and career routes |
| **API Health Check** | [http://127.0.0.1:8000/api/health](http://127.0.0.1:8000/api/health) | Verifies 5,000 papers, 12 clusters, and model artifact status |

---

## 3. Recommended Live Demonstration Walkthrough

Follow this 5-stage demonstration sequence to showcase both academic data mining rigor and practical career utility:

### Stage 1: Problem Formulation & Architecture Overview
* **URL**: [http://127.0.0.1:5173/](http://127.0.0.1:5173/)
* **Talking Points**:
  - Point out the Dual-Corpus Header: **5,000 arXiv academic papers** (2022–2026) alongside a **real-world job market pilot** (SkillzDunya + Jobicy).
  - Emphasize the core research question: *"Which technology skills should a developer in Pakistan learn next to maximize employment opportunities in domestic and international remote markets?"*
  - Review the corpus statistics cards and the upfront academic limitations disclosure notice.

### Stage 2: Academic Research Mining (arXiv Corpus)
* **AI Topics** (`/topics`):
  - Highlight the 12 unsupervised $K$-Means clusters ($k=12$).
  - Review centroid keyword profiles across Deep Learning, Computer Vision, Robotics, and NLP.
* **Trend Analysis** (`/trends`):
  - Display the historical publication trajectory (2022–2026, complete years 2022–2025).
  - Explain that volume stabilization in mature clusters explains why persistence models are effective.
* **Opportunity Finder** (`/opportunities`):
  - Walk through the composite Opportunity Score ($0.45 \cdot \text{Growth} + 0.35 \cdot \text{Velocity} + 0.20 \cdot \text{Gap}$).
* **Research Explorer** (`/explorer`):
  - Demonstrate real-time search across all 5,000 papers (e.g., search for `"reinforcement learning"` or `"transformer"`).

### Stage 3: The Career Intelligence Engine
* **URL**: [http://127.0.0.1:5173/career](http://127.0.0.1:5173/career)
* **Tab 1: Skill Recommender**:
  - Enter the sample profile (see Section 4 below).
  - Click **"Update Recommendations"**.
  - Show the transparent scoring equation:
    $$\text{Score} = 0.40 \cdot \text{MarketDemand} + 0.35 \cdot \text{RoleFit} + 0.25 \cdot \text{SynergyLift}$$
  - Point out that every recommendation provides clear narrative justifications citing real job counts.
* **Tab 2: Market Comparison**:
  - Contrast Pakistan Local vs. International Remote skill demand distributions.
  - Review the salary transparency card, showing disclosed ranges and sample size warnings.
* **Tab 3: Skill Association Rules**:
  - Show mined Market Basket Analysis patterns (Support, Confidence, Lift).
  - Point out strong complementary synergies (e.g., $\text{Docker} \rightarrow \text{Python}$ with $\text{Lift} = 4.0\text{x}$).
* **Tab 4: Real Job Matches**:
  - Show candidate-to-job matching:
    - Match percentage score.
    - Green badges for **Matching Skills**.
    - Amber badges for **Skill Gaps to Acquire**.
  - Click **"Apply on Jobicy"** or **"Apply on SkillzDunya"** to demonstrate that vacancies link to real job listings.
* **Tab 5: Predictive Momentum**:
  - Highlight the research-to-industry Cross-Domain Momentum Index.
  - Show the empirical forecast evaluation on arXiv data:
    - Hold-out Year 2025 evaluation across 12 clusters.
    - Naive Persistence Baseline MAE: **8.17 papers**.
    - Linear Extrapolation MAE: **10.00 papers**.
  - Explain the **Forecast-Ready Architecture** for the job market.

### Stage 4: Methodological Integrity & Disclaimers
* **URL**: [http://127.0.0.1:5173/methodology](http://127.0.0.1:5173/methodology)
* **Talking Points**:
  - Review the complete mathematical formulation for TF-IDF, K-Means clustering, Association Mining, and Multi-Factor Recommendations.
  - Reiterate scientific honesty: no synthetic data was fabricated to force artificial trend curves.

---

## 4. Recommended Demonstration Profiles

### Profile A: Full-Stack / Backend Engineer (Recommended Default)
- **Current Skills**: `Python`, `SQL`, `Docker`
- **Target Role**: `Software Engineer`
- **Preferred Market**: `Both Markets`
- **Expected Recommendations**:
  - `Kubernetes` (High Priority — Cloud/DevOps complement with strong lift)
  - `Linux` (High Priority — High market demand in international remote roles)
  - `PostgreSQL` (Synergy with existing SQL)
- **Matching Jobs**: Real vacancies from Jobicy and SkillzDunya displaying ~60–85% match rates with explicit green/amber skill chips.

### Profile B: Cloud & DevOps Specialist
- **Current Skills**: `Kubernetes`, `Linux`, `Git`
- **Target Role**: `DevOps Engineer`
- **Preferred Market**: `International Remote`
- **Expected Recommendations**:
  - `Docker` (High Lift synergy)
  - `AWS` (Cloud infrastructure demand)
  - `Python` (Automation and scripting)

### Profile C: AI / Machine Learning Specialist
- **Current Skills**: `Python`, `Machine Learning`
- **Target Role**: `Data Scientist / ML Engineer`
- **Preferred Market**: `Both Markets`
- **Expected Recommendations**:
  - `PyTorch` / `TensorFlow`
  - `SQL` / `Docker`

---

## 5. Important Academic Disclosures & Limitations to Highlight

When presenting to evaluators, proactively explain these points:

1. **Dual-Corpus Temporal Scope**:
   - The arXiv research corpus covers **5,000 papers spanning 2022–2026** (complete years 2022–2025; 2026 is partial through November).
   - The job market dataset is a **pilot corpus of 60 real vacancies** collected on 2026-11-21 via official public APIs (SkillzDunya and Jobicy).
2. **Scientific Honesty Regarding Forecasting**:
   - Time-series autoregression (ARIMA, Prophet) requires longitudinal multi-timestamp observations. Fitting time-series models on a single snapshot timestamp is scientifically invalid.
   - The platform implements a **Forecast-Ready Architecture**: immutable append-only JSONL files capture UTC timestamps and lifecycle tracking (`first_seen_at`, `last_seen_at`) so rolling-window time series models engage automatically as snapshots accumulate.
   - On the multi-year arXiv dataset, time-series evaluation was conducted on complete years (Train: 2022–2024, Test: 2025). The Naive Persistence Baseline achieved **MAE = 8.17 papers**, outperforming Linear Extrapolation (**MAE = 10.00 papers**) because mature cluster publication volumes stabilized.
3. **Pakistan Remote Eligibility**:
   - All international remote jobs included in recommendations are verified worldwide vacancies (`location = "Anywhere"`, `applicant_eligibility = "worldwide"`), ensuring Pakistani applicants are legitimately eligible.
4. **Salary Disclosures**:
   - Less than 50% of real job postings disclose numeric salary ranges. The application explicitly flags sample sizes to prevent distorted compensation projections.

---

## 6. Troubleshooting & Diagnostics

### Backend Fails to Start (`uvicorn: command not found` or module errors)
- Ensure you run using the virtual environment's Python:
  ```powershell
  .\backend\venv\Scripts\python.exe -m uvicorn api.main:app --host 127.0.0.1 --port 8000
  ```

### SSL / CA Certificate Verification Errors
- Run with the certifi bundle explicitly exported:
  ```powershell
  $bundle = (& ".\backend\venv\Scripts\python.exe" -m certifi)
  $env:REQUESTS_CA_BUNDLE = $bundle
  $env:SSL_CERT_FILE = $bundle
  ```

### Port 8000 or 5173 Already in Use
- Check occupying processes:
  ```powershell
  Get-NetTCPConnection -LocalPort 8000, 5173 -ErrorAction SilentlyContinue | Select-Object LocalAddress, LocalPort, OwningProcess
  ```
- Terminate if necessary:
  ```powershell
  Stop-Process -Id <OwningProcessId> -Force
  ```

### Verify End-to-End System Health
- Run the automated test suite (49 passing tests):
  ```powershell
  $bundle = (& ".\backend\venv\Scripts\python.exe" -m certifi); $env:REQUESTS_CA_BUNDLE = $bundle; $env:SSL_CERT_FILE = $bundle; $env:PYTHONPATH = "backend"
  .\backend\venv\Scripts\python.exe -m unittest discover -s backend/tests -v
  ```
