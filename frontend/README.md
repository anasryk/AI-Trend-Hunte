# AI Trend Hunter Frontend

Responsive React + TypeScript research analytics UI backed by the existing
FastAPI service. All displayed metrics, topics, papers, and charts are loaded
from the backend; the frontend contains no synthetic research records.

## Stack

- React 19, TypeScript, Vite
- Tailwind CSS 4 (Vite plugin) and a small set of custom design-system styles
- React Router, Axios, Lucide React, Recharts

## Structure

```text
src/
├── components/   # Shared metrics, loading/error states, paper cards
├── hooks/        # Cancellable API resource hook
├── layouts/      # Responsive app shell and navigation
├── pages/        # Dashboard, explorer, topics, trends, opportunities, methodology
├── services/     # Centralized typed API client
├── types/        # Interfaces matching FastAPI Pydantic response models
├── App.tsx
├── main.tsx
└── styles.css
```

## Requirements and setup

Use Node.js 20.19+ or 22.12+ (Vite 8 requirement), and npm.

```powershell
Set-Location D:\AI-Trend-Hunte\frontend
npm install
Copy-Item .env.example .env
```

By default, the frontend requests `http://127.0.0.1:8000`. Configure a
different API root in `.env`:

```dotenv
VITE_API_BASE_URL=http://127.0.0.1:8000
```

The backend must be running and allow the frontend origin through CORS. Its
existing configuration permits `http://127.0.0.1:5173` and
`http://localhost:5173`.

## Run and build

Start the backend in a separate terminal:

```powershell
Set-Location D:\AI-Trend-Hunte\backend
.\venv\Scripts\python.exe -m uvicorn api.main:app --host 127.0.0.1 --port 8000
```

Start the frontend:

```powershell
Set-Location D:\AI-Trend-Hunte\frontend
npm run dev
```

Open <http://127.0.0.1:5173>. Validate types and create a production build:

```powershell
npm run typecheck
npm run build
```

## Backend contract

The API client uses `/api/health`, `/api/research/overview`, `/topics`,
`/trends`, `/opportunities`, `/papers`, and `/clusters`. Paper filters are
sent to the backend as `search`, `year`, `category`, and `cluster_id`, with
`page` and `page_size` pagination. Category choices are taken from the
overview response and cluster choices from the saved cluster endpoint.

Annual values describe a fixed-quota sample, not all arXiv publications. The
2026 sample is incomplete; opportunity scores are research indicators and not
commercial demand estimates.

## Future feature boundaries

The current six routes remain focused on research analysis. Future market,
skill-demand, forecasting, career-profile, recommendations, and job-search
features should be added as typed feature modules only alongside implemented
backend services and real approved data. Do not treat arXiv activity as
employment demand or add placeholder pages/charts. Backend boundaries and
data-handling requirements are in
[`../backend/docs/JOB_MARKET_INTEGRATION.md`](../backend/docs/JOB_MARKET_INTEGRATION.md).
