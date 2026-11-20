# AI Trend Hunter

The repository is split into the completed data-mining/API backend and the
React research analytics frontend.

## Start both applications

Terminal 1 — FastAPI:

```powershell
Set-Location D:\AI-Trend-Hunte\backend
.\venv\Scripts\python.exe -m uvicorn api.main:app --host 127.0.0.1 --port 8000
```

Terminal 2 — React:

```powershell
Set-Location D:\AI-Trend-Hunte\frontend
npm install
npm run dev
```

Open <http://127.0.0.1:5173>. The API Swagger UI is at
<http://127.0.0.1:8000/docs>.

See [frontend/README.md](./frontend/README.md) for frontend setup and
[backend/README.md](./backend/README.md) for API, data artifacts, and backend
testing documentation.
