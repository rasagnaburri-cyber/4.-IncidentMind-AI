# IncidentMind AI — System Architecture

## Architectural Overview

IncidentMind AI separates presentation, orchestration, LLM reasoning, and persistent agent memory into clear layers:

1. **Frontend (`frontend/`)**: React + Vite + Tailwind CSS DevOps dashboard communicating exclusively via `/api/*` REST endpoints. Never holds API keys.
2. **API & Orchestration Layer (`backend/app/routers/`, `backend/app/services/incident_agent.py`)**: Validates requests with Pydantic v2, executes the 10-step incident response workflow, and handles error states honestly.
3. **Persistent Memory Layer (`backend/app/services/hindsight_service.py`)**: Uses the official `hindsight-client` async methods (`acreate_bank`, `aretain`, `arecall`, `areflect`, `alist_documents`, `documents.get_document`, `alist_memories`, `entities.list_entities`, `banks.get_agent_stats`) against a Hindsight Memory Bank (`incidentmind-incidents`).
4. **LLM Reasoning Layer (`backend/app/services/groq_service.py`)**: Calls Groq (`AsyncGroq`) with `openai/gpt-oss-120b` (or `qwen/qwen3-32b`) to correlate current incident telemetry with Hindsight historical context and produce structured JSON analysis.

---

## End-to-End 10-Step Workflow

```
User / SRE
   │
   ▼  1. Submit Incident (POST /api/incidents)
FastAPI Router (Pydantic validation)
   │
   ▼  2. Delegate to IncidentAgent
HindsightService.recall_similar()
   ├──► 3. client.arecall(bank_id, query, budget="high", include_entities=True)
   └──►    Enrich matched document_id("incident:...") via client.documents.get_document()
   │
   ▼  4-6. Send current telemetry + Hindsight context
GroqService.analyze_incident()
   └──► AsyncGroq chat.completions.create(model="openai/gpt-oss-120b", response_format=json_object)
        Returns summary, findings, root causes, steps, confidence & uncertainty
   │
   ▼  7-8. Persist incident + analysis
HindsightService.retain_incident()
   └──► client.aretain(bank_id, content, document_id="incident:<id>", tags, metadata)
        Returns MemoryPersistenceStatus(saved=True/False)
   │
   ▼  9-10. Developer Feedback (POST /api/incidents/{id}/feedback)
HindsightService.retain_feedback() + retain_incident(..., update_mode="replace")
   └──► Stores verified outcome ("worked" / "failed"), actual root cause, & resolution
```

---

## How Hindsight Replaces Ordinary Databases

- **Fact & Entity Extraction**: When `aretain` stores an incident or feedback narrative, Hindsight automatically extracts entities (e.g., `checkout-service`, `INC-...`), world facts, experiences, and consolidated observations.
- **Multi-Strategy Retrieval (`arecall`)**: Queries run semantic similarity, BM25 keyword search, entity graph traversal, and temporal ranking with cross-encoder reranking—allowing Incident #2 (`order-checkout-api` / `connection acquisition timeout`) to recall Incident #1 even when phrasing differs.
- **Persistence Across Restarts**: Incidents, AI analyses, and feedback history are stored as Hindsight documents (`incident:<id>` and `feedback:<id>:<fb_id>`) with string-typed metadata (`document_metadata`) and embedded structured JSON blocks, so restarting the FastAPI process preserves 100% of incident history and memory.
- **Reflection (`areflect`)**: The Memory Insights page exposes Hindsight's `areflect` endpoint so engineers can query synthesized runbook knowledge across all stored incidents.
