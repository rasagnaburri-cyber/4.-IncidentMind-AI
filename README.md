# IncidentMind AI

**AI-Powered Incident Response Agent Using Hindsight Persistent Memory & Groq LLM**

IncidentMind AI helps software engineering and DevOps teams diagnose and resolve recurring production incidents faster. Instead of stateless chatbot responses or plain chat logs, IncidentMind AI uses **Hindsight** (`hindsight-client`) as its persistent agent memory layer and **Groq** (`openai/gpt-oss-120b` / `qwen/qwen3-32b`) for structured root-cause analysis.

---

## Core Capabilities

- **Structured Incident Submission**: Submit incident title, description, service name, severity, timestamp, error logs, and stack traces—or load realistic sample incidents with one click.
- **Hindsight Persistent Memory**: Automatically retains incidents, extracted entities, root causes, and verified post-mortem feedback in a Hindsight Memory Bank (`incidentmind-incidents`). Memory persists across backend restarts.
- **Historical Context Recall (`arecall`)**: Before running LLM analysis, retrieves matching historical incidents using Hindsight's semantic, keyword (BM25), graph, and temporal search.
- **Groq LLM Incident Analysis**: Analyzes current telemetry alongside retrieved Hindsight memories to generate plain-English summaries, technical findings, ranked root-cause hypotheses, and human-verified troubleshooting steps.
- **Honest Uncertainty & Safety**: Displays confidence scores and explicit uncertainty disclaimers, never guarantees a historical fix will work, and never auto-executes production fixes.
- **Continuous Learning Loop**: Engineers mark whether suggested solutions worked or failed, persisting actual root causes and verified resolutions back into Hindsight.
- **Memory Insights & Reflection (`areflect`)**: Inspect stored Hindsight memory units, extracted entities, tags, bank stats, and ask natural-language questions across accumulated incident history.

---

## Project Structure

```text
IncidentMind-AI/
├── .env.example                    # Environment configuration template
├── .gitignore
├── README.md
├── docs/
│   ├── ARCHITECTURE.md             # System architecture, Hindsight lifecycle & workflow
│   └── API.md                      # REST API documentation & schemas
├── sample_data/
│   └── incidents.json              # Sample incidents (including 2-step DB timeout demo)
├── backend/
│   ├── requirements.txt
│   ├── pytest.ini
│   ├── app/
│   │   ├── main.py                 # FastAPI entrypoint, CORS, lifespan bank init
│   │   ├── config.py               # Typed Pydantic settings (.env)
│   │   ├── dependencies.py         # FastAPI dependency providers
│   │   ├── models/
│   │   │   └── incident.py         # Request/response Pydantic models
│   │   ├── services/
│   │   │   ├── hindsight_service.py # Official Hindsight Python SDK wrapper
│   │   │   ├── groq_service.py     # AsyncGroq LLM integration
│   │   │   └── incident_agent.py   # 10-step incident workflow orchestrator
│   │   └── routers/
│   │       ├── health.py           # GET /api/health
│   │       ├── incidents.py        # /api/incidents endpoints
│   │       └── memory.py           # /api/memory/insights & /api/memory/reflect
│   └── tests/
│       ├── test_api_workflow.py
│       ├── test_groq_service.py
│       └── test_hindsight_service.py
└── frontend/
    ├── package.json
    ├── index.html
    ├── vite.config.js
    ├── tailwind.config.js
    ├── postcss.config.js
    └── src/
        ├── App.jsx
        ├── index.css
        ├── api/client.js
        ├── components/
        │   ├── Layout.jsx
        │   ├── SeverityBadge.jsx
        │   ├── ConfidenceMeter.jsx
        │   ├── IncidentStatsCharts.jsx
        │   ├── SimilarIncidentsPanel.jsx
        │   ├── RecommendationsPanel.jsx
        │   └── FeedbackModal.jsx
        └── pages/
            ├── DashboardPage.jsx
            ├── SubmitIncidentPage.jsx
            ├── AnalysisPage.jsx
            ├── HistoryPage.jsx
            └── MemoryInsightsPage.jsx
```

---

## Setup & Installation

### Prerequisites

- **Python 3.11+** (tested with Python 3.14)
- **Node.js 20+** and **npm**
- **Groq API Key** ([console.groq.com](https://console.groq.com/keys))
- **Hindsight Server** (choose one):
  - **Self-hosted via Docker** (recommended for local persistent demos):
    ```bash
    docker run --rm -it -p 8888:8888 -p 9999:9999 \
      -e HINDSIGHT_API_LLM_PROVIDER=groq \
      -e HINDSIGHT_API_LLM_API_KEY=$GROQ_API_KEY \
      -e HINDSIGHT_API_LLM_MODEL=openai/gpt-oss-120b \
      -v $HOME/.hindsight-pg0:/home/hindsight/.pg0 \
      ghcr.io/vectorize-io/hindsight:latest
    ```
  - **Hindsight Cloud**: Set `HINDSIGHT_BASE_URL=https://api.hindsight.vectorize.io` and `HINDSIGHT_API_KEY=<your-key>` in `.env`.

### 1. Configure Environment Variables

Copy `.env.example` to `.env` in the repository root and add your credentials:

```bash
cp .env.example .env
```

Edit `.env`:
```env
GROQ_API_KEY=gsk_your_real_groq_api_key
GROQ_MODEL=openai/gpt-oss-120b
GROQ_FALLBACK_MODEL=qwen/qwen3-32b

HINDSIGHT_BASE_URL=http://localhost:8888
HINDSIGHT_API_KEY=
HINDSIGHT_BANK_ID=incidentmind-incidents
```

### 2. Start the Backend (FastAPI)

```bash
cd backend
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

FastAPI interactive docs will be available at `http://localhost:8000/docs`.

### 3. Start the Frontend (React + Vite + Tailwind)

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173` in your browser. Vite proxies `/api/*` requests directly to `http://127.0.0.1:8000`.

---

## Live Hackathon Demo Scenario (Database Connection Timeout)

1. Open **Submit Incident** (`http://localhost:5173`) and click **"Demo Step 1: Initial Database Connection Timeout"**.
2. Click **Analyze & Store in Hindsight**.
   - IncidentMind checks Hindsight (no prior match yet), analyzes the `asyncpg` pool exhaustion logs via Groq, and confirms persistence in Hindsight.
3. On the **AI Analysis** page, scroll to **Continuous Learning — Resolution Feedback**, click **"Fill Demo DB Pool Resolution"** (or enter your own), and click **Store Verified Outcome in Hindsight**.
   - Root cause: `Incorrect connection pool configuration (max_pool_size=5, timeout=1500ms)`.
   - Resolution: `Update DB_POOL_MAX_SIZE to 30, validate in staging, and restart checkout-service`.
4. *(Optional Restart Test)* Stop and restart the FastAPI backend (`uvicorn`). Check **Incident History** — the first incident and its verified resolution are still loaded from Hindsight.
5. Go back to **Submit Incident**, click **"Demo Step 2: Recurring Database Connection Timeout"**, and submit.
   - Hindsight retrieves Incident #1 via `arecall`, Groq explains the similarity and prior root cause, and **Similar Historical Incidents** + **Recommended Solutions** highlight checking the connection pool configuration and applying the validated fix.

---

## Running Tests

```bash
cd backend
pytest -v
```

For frontend production build verification:

```bash
cd frontend
npm run build
```
