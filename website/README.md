# AVISHKAR 2026 AMR Prediction Website

Full-stack clinical research prototype connecting a **Next.js (TypeScript + Tailwind CSS + Recharts)** frontend to a **FastAPI** inference backend powered by the serialized **AVISHKAR 2026 ML models** in `../artifacts/` and `../src/`.

---

## Architecture

```text
website/
├── frontend/                   # Next.js 15 App Router (deployable on Vercel)
│   ├── app/
│   │   ├── page.tsx            # Home Page (Overview, Methodology, Start Prediction CTA, Disclaimer)
│   │   ├── predict/page.tsx    # Patient, Clinical & Multi-Select Bacterial Species Form
│   │   └── results/page.tsx    # Results Dashboard (MDR Gauge, Class Resistance Chart, Tables)
│   ├── components/
│   │   ├── prediction-form/    # Searchable Proposal Sec. 5.5 SpeciesMultiSelect + PredictionForm
│   │   ├── result-cards/       # OverallSummaryCard, SpeciesResultCard, AntibioticTables
│   │   └── charts/             # Recharts MdrGauge & ClassResistanceBarChart
│   ├── lib/                    # Typed API client & Proposal dropdown constants
│   └── types/                  # TypeScript interfaces matching FastAPI schema
│
└── backend/                    # FastAPI ML Inference Server (Python)
    ├── app/
    │   ├── main.py             # Lifespan artifact loading, CORS, routing
    │   ├── routes/             # /api/health, /api/metadata, /api/predict
    │   ├── schemas/            # Strict Pydantic v2 validation (including 'Other' custom species)
    │   └── services/           # Singleton wrapper around src.inference.predictor.AMRPredictor
    ├── tests/test_api.py       # FastAPI TestClient integration tests
    └── requirements.txt
```

---

## Local Setup & Run Instructions

### 1. Start the FastAPI ML Backend
From the **repository root** (`vighnesh/`):

```powershell
cd website/backend
pip install -r requirements.txt
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

Verify the backend is live:
- Health: `http://127.0.0.1:8000/api/health`
- Metadata: `http://127.0.0.1:8000/api/metadata`
- Swagger Docs: `http://127.0.0.1:8000/docs`

### 2. Start the Next.js Frontend
In a second terminal:

```powershell
cd website/frontend
npm install
copy .env.local.example .env.local
npm run dev
```

Open `http://localhost:3000`.

### 3. Run Automated API Tests
From the **repository root** (`vighnesh/`):

```powershell
python -m pytest -v website/backend/tests/test_api.py
```

---

## Deployment Architecture (Vercel Frontend + Separate Python ML Backend)

Because the FastAPI service loads scikit-learn/joblib ML artifacts (`artifacts/*.joblib`) and exceeds serverless Python bundle constraints, deploy the **frontend on Vercel** and the **backend on a Python container/PaaS host** (such as **Render**, **Railway**, **Fly.io**, or **Google Cloud Run**):

### Step A — Deploy the FastAPI Backend (Render / Railway / Cloud Run)
1. Deploy from the **repository root** so `src/`, `artifacts/`, `configs/`, and `data/reference/` are available alongside `website/backend/`.
2. Install dependencies:
   ```bash
   pip install -r website/backend/requirements.txt
   ```
3. Set start command (with `PYTHONPATH=website/backend`):
   ```bash
   uvicorn app.main:app --app-dir website/backend --host 0.0.0.0 --port $PORT
   ```
4. Configure environment variable `CORS_ORIGINS` to include your Vercel production URL (e.g. `https://avishkar-amr.vercel.app`). Note: `https://*.vercel.app` preview URLs are also permitted via `allow_origin_regex`.

### Step B — Deploy the Next.js Frontend on Vercel
1. Import the repository into Vercel and set **Root Directory** to `website/frontend`.
2. Add environment variable in Vercel Project Settings:
   - `NEXT_PUBLIC_API_BASE_URL=https://<your-deployed-backend-domain>`
3. Deploy — Vercel automatically builds and serves the Next.js App Router frontend.
