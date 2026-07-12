# Feature Request & Roadmap Prioritization Agent

An AI hackathon MVP that turns scattered feature requests (email, Jira, support,
sales, UAT) into a consolidated, business-value-aware, explainable sprint
roadmap - powered by the Anthropic Claude API.

Full product spec: `Feature_Request_Prioritization_Agent_v2.docx` (source doc).

## Architecture

```
frontend/   Angular 21 dashboard (standalone components, signals)
backend/    FastAPI (Python) - Claude orchestration, scoring, persistence
```

| Layer | Tech |
|---|---|
| Frontend | Angular 21, standalone components, signals, native `HttpClient` |
| Backend | FastAPI, SQLAlchemy |
| AI reasoning | Anthropic Claude API (tool-use / structured JSON output) |
| Database | PostgreSQL via [Neon](https://neon.tech) - serverless, free tier, integrates natively with Vercel |

## How the pipeline maps to the spec's 10 steps

| Step | Where it lives |
|---|---|
| 1. Collect requests | `backend/app/routers/requests.py` (`/api/requests/sample-data`, `/api/requests/upload`) |
| 2. Normalize | `backend/app/services/ingestion.py::normalize_text` |
| 3-5. Understand / categorize / de-duplicate | `backend/app/claude_client.py::consolidate_requests` (one Claude tool-use call per pipeline run) |
| 6-7. Customer impact + complexity | `backend/app/claude_client.py::assess_features` (impact/sentiment/complexity from Claude; enterprise-customer/ACV aggregation computed in code) |
| 8. Priority scoring | `backend/app/services/scoring.py` - deterministic weighted formula (Request Count 30%, Customer Revenue 25%, Business Impact 20%, Sentiment 10%, Effort 15%), kept out of the LLM so every score is reproducible |
| 9. AI recommendation | `backend/app/claude_client.py::generate_recommendations` |
| 10. Roadmap generation | `backend/app/claude_client.py::generate_roadmap` |

`backend/app/services/pipeline.py` orchestrates all of the above end to end.

## Local setup

### 1. Backend

Requires **Python 3.11+** and a [Neon](https://neon.tech) Postgres database
(free tier - create a project and copy its connection string).

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate          # Windows
pip install -r requirements.txt
copy .env.example .env          # fill in ANTHROPIC_API_KEY and DATABASE_URL (Neon connection string)
uvicorn app.main:app --reload --port 8000
```

`DATABASE_URL` must start with `postgresql+psycopg2://` (not just `postgresql://`)
so SQLAlchemy picks the driver this project installs - see the example in `.env.example`.

API docs available at `http://localhost:8000/docs` once running.

### 2. Frontend

```bash
cd frontend
npm install
npm start
```

Opens at `http://localhost:4200`, calling the backend at `http://localhost:8000/api`
(see `src/environments/environment.ts`).

### 3. Try it

1. On the **Dashboard** tab, click **Load Sample Data** (seeds the Dark
   Mode / PDF Export examples from the spec doc across 5 channels + 4
   customers with different account tiers), or **Upload CSV** using
   `backend/sample_data/sample_requests.csv` as a template.
2. Click **Run Pipeline** - this calls Claude to consolidate, categorize,
   assess impact/effort, score, and generate a roadmap.
3. Check the **Backlog** tab for the scored, de-duplicated feature list
   (click a row to see Claude's reasoning), and **Roadmap** for the
   generated sprint plan.

## Deploying (future - not yet configured/tested)

You mentioned deploying on Vercel eventually:

- **Frontend**: deploys as a standard static Angular build (`ng build`) -
  works on Vercel with zero extra config.
- **Backend**: `backend/vercel.json` + `backend/api/index.py` are stubbed in
  for deploying the FastAPI app as a second Vercel project using
  `@vercel/python`, but this has **not been tested** (this sandbox has no
  Python or Vercel CLI available). Verify locally with `vercel dev` before
  relying on it.
- **Database**: already Neon (see setup above) - Vercel's own "Vercel Postgres"
  offering is Neon under the hood, so the same connection string / project
  can be linked directly from the Vercel dashboard when you deploy.

## Notes / scope

- This is a hackathon MVP: it ingests via sample data or CSV upload, not live
  Gmail/Jira/Zendesk/Salesforce connectors (those are listed as future/possible
  tooling in the spec doc, not built here).
- Re-running the pipeline currently reprocesses **all** raw requests from
  scratch (see `pipeline.py::_reset_previous_run`) rather than incrementally
  merging into existing features - fine for a demo dataset, would need
  revisiting before production volume.
