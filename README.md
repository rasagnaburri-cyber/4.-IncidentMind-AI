# IncidentMind AI

**AI-Powered Incident Response Agent Using Hindsight Persistent Memory & Groq LLM**

IncidentMind AI helps software engineering and DevOps teams diagnose and resolve recurring production incidents faster. It combines Hindsight persistent memory with Groq-powered LLM analysis to learn from previous incidents and their recorded resolutions.

Instead of relying only on stateless chatbot responses, IncidentMind retrieves historical incident context, analyzes current logs, and provides recommendations informed by previous incident experiences.

## Core Capabilities

- **Structured Incident Submission:** Submit incident title, description, service name, severity, timestamps, error logs, and stack traces.
- **Hindsight Persistent Memory:** Stores incident reports and resolution feedback in the `incidentmind-incidents` memory bank. Data persists across backend restarts.
- **Historical Incident Recall (`arecall`):** Retrieves similar historical incidents before AI analysis, helping the agent use previous incident context.
- **Groq LLM Incident Analysis:** Analyzes current incident information and recalled memories to generate summaries, root-cause hypotheses, and troubleshooting recommendations.
- **Human-Verified Feedback Loop:** Engineers record whether recommendations worked, along with actual root causes and resolution details. Feedback is persisted in Hindsight.
- **Memory Insights:** Displays stored memory units, incident history, tags, and memory-bank statistics.
- **Safety-First Recommendations:** Provides confidence estimates and uncertainty disclaimers. Never automatically executes production changes.

**Current implementation note:** Hindsight is configured in chunk-retention mode for reliable text persistence. Advanced graph retrieval, temporal retrieval, and automatic fact extraction are not enabled in the current demo configuration.

## Tech Stack

| Component | Technology |
|---|---|
| Frontend | React, Vite, Tailwind CSS |
| Backend | Python, FastAPI |
| LLM | Groq API |
| Primary model | `openai/gpt-oss-120b` |
| Fallback model | `qwen/qwen3-32b` |
| Persistent memory | Hindsight |
| API documentation | FastAPI Swagger UI |

## Project Structure

```text
IncidentMind-AI/
├── .env.example
├── .gitignore
├── README.md
├── docs/
│   ├── ARCHITECTURE.md
│   └── API.md
├── sample_data/
│   └── incidents.json
├── backend/
│   ├── requirements.txt
│   ├── pytest.ini
│   ├── app/
│   │   ├── main.py
│   │   ├── config.py
│   │   ├── dependencies.py
│   │   ├── models/
│   │   │   └── incident.py
│   │   ├── services/
│   │   │   ├── hindsight_service.py
│   │   │   ├── groq_service.py
│   │   │   └── incident_agent.py
│   │   └── routers/
│   │       ├── health.py
│   │       ├── incidents.py
│   │       └── memory.py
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
        ├── api/
        │   └── client.js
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

## Setup & Installation

### Prerequisites

- Python 3.11+
- Node.js 20+ and npm
- Groq API key: https://console.groq.com/keys
- Docker Desktop
- Hindsight server

### 1. Clone the Repository

```bash
git clone https://github.com/rasagnaburri-cyber/4.-IncidentMind-AI.git
cd 4.-IncidentMind-AI
```

### 2. Configure Environment Variables

Copy the example environment file:

**Windows PowerShell**
```powershell
Copy-Item .env.example .env
```

**Linux / macOS**
```bash
cp .env.example .env
```

Open `.env` and configure your credentials:

```env
GROQ_API_KEY=your_groq_api_key
GROQ_MODEL=openai/gpt-oss-120b
GROQ_FALLBACK_MODEL=qwen/qwen3-32b
GROQ_TIMEOUT_SECONDS=60

HINDSIGHT_BASE_URL=http://localhost:8888
HINDSIGHT_API_KEY=
HINDSIGHT_BANK_ID=incidentmind-incidents
HINDSIGHT_TIMEOUT_SECONDS=60

APP_ENV=development
LOG_LEVEL=INFO
BACKEND_HOST=0.0.0.0
BACKEND_PORT=8000
CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
```

Never commit your `.env` file or expose API keys in frontend code.

### 3. Start Hindsight

Start a self-hosted Hindsight server using Docker:

```bash
docker run --rm -it \
  -p 8888:8888 \
  -p 9999:9999 \
  -e HINDSIGHT_API_LLM_PROVIDER=groq \
  -e HINDSIGHT_API_LLM_API_KEY="$GROQ_API_KEY" \
  -e HINDSIGHT_API_LLM_MODEL=openai/gpt-oss-120b \
  -v "$HOME/.hindsight-pg0:/home/hindsight/.pg0" \
  ghcr.io/vectorize-io/hindsight:latest
```

For Windows PowerShell, use the following command after setting `$env:GROQ_API_KEY` from your `.env` value:

```powershell
docker run --rm -it `
  -p 8888:8888 `
  -p 9999:9999 `
  -e HINDSIGHT_API_LLM_PROVIDER=groq `
  -e HINDSIGHT_API_LLM_API_KEY="$env:GROQ_API_KEY" `
  -e HINDSIGHT_API_LLM_MODEL=openai/gpt-oss-120b `
  -v "$HOME/.hindsight-pg0:/home/hindsight/.pg0" `
  ghcr.io/vectorize-io/hindsight:latest
```

Alternatively, use Hindsight Cloud by configuring its URL and API key in `.env`.

### 4. Start the Backend

Open a new terminal:

```powershell
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Backend API:

`http://localhost:8000`

Interactive API documentation:

`http://localhost:8000/docs`

### 5. Start the Frontend

Open another terminal:

```powershell
cd frontend
npm install
npm run dev
```

Open the application:

`http://localhost:5173`

The frontend communicates with the FastAPI backend through the configured Vite API proxy.

## Live Hackathon Demo Scenario

**Scenario: Recurring PostgreSQL Connection Pool Exhaustion**

The demo demonstrates how IncidentMind uses previous incident memory to assist with a recurring incident.

### Step 1: Submit the Initial Incident

1. Open the Submit Incident page.
2. Select **Demo Step 1: Initial Database Connection Timeout**.
3. Click **Analyze & Store in Hindsight**.
4. The backend analyzes the incident using Groq and stores the incident information in Hindsight.

### Step 2: Record Resolution Feedback

1. Open the AI Analysis page.
2. Navigate to Continuous Learning — Resolution Feedback.
3. Enter the verified resolution details.
4. Record whether the recommendation worked.
5. Submit the feedback to persist the outcome in Hindsight.

**Demo root cause:**

The PostgreSQL connection pool maximum size of 5 was insufficient for peak checkout-service request concurrency.

**Recorded resolution:**

The connection pool maximum size was increased to 15 after validating database connection capacity. The change was deployed to a canary and monitored. The waiting queue cleared and checkout requests recovered.

### Step 3: Submit a Recurring Incident

1. Return to Submit Incident.
2. Select **Demo Step 2: Recurring Database Connection Timeout**.
3. Submit the incident.
4. IncidentMind recalls the previous matching incident from Hindsight.
5. Groq uses the recalled context to generate analysis and recommendations.

The Similar Historical Incidents section demonstrates the use of previous incident context.

### Step 4: Inspect Persistent Memory

Open Memory Insights to inspect stored incident records, feedback, tags, and memory-bank statistics.

The demo verifies that incident records and feedback remain available through Hindsight persistence.

**Note:** The recorded resolution is demo feedback data. IncidentMind provides recommendations and does not make actual production infrastructure changes.

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/health` | Backend and integration health |
| GET | `/api/incidents/samples` | Retrieve sample incidents |
| POST | `/api/incidents` | Submit and analyze an incident |
| GET | `/api/incidents` | List incidents |
| GET | `/api/incidents/{incident_id}` | Retrieve incident details |
| POST | `/api/incidents/{incident_id}/feedback` | Submit resolution feedback |
| GET | `/api/memory/insights` | Retrieve memory insights |
| POST | `/api/memory/reflect` | Query accumulated memory |

## Running Tests

From the backend directory:

```bash
pytest -v
```

For frontend production build verification:

```bash
cd frontend
npm install
npm run build
```

## Safety & Limitations

- AI-generated root-cause hypotheses are recommendations, not guaranteed diagnoses.
- Engineers must validate suggested resolutions before applying them.
- No automatic production changes are executed.
- Current Hindsight configuration uses chunk-based text retention.
- Advanced graph retrieval, temporal retrieval, and automatic fact extraction are not enabled in the current demo configuration.
- Natural-language memory reflection depends on available LLM provider capacity and API limits.

## Future Improvements

- Enable advanced Hindsight retrieval and fact extraction.
- Improve memory-based incident ranking.
- Add more incident categories and integrations.
- Improve automated evaluation of resolution feedback.
- Add richer incident analytics and reporting.

## Repository

**GitHub:** https://github.com/rasagnaburri-cyber/4.-IncidentMind-AI

---

**Built for HackWithHyderabad 4.0**

*AI Agents That Learn Using Hindsight*
