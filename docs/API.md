# IncidentMind AI — REST API Reference

Base URL (local development): `http://localhost:8000`
Interactive OpenAPI / Swagger UI: `http://localhost:8000/docs`

---

## 1. Health & Readiness

### `GET /api/health`
Verifies live connectivity to Hindsight and configuration status for Groq. Never simulates healthy status when credentials or services are missing.

**Response `200 OK`**:
```json
{
  "status": "healthy",
  "app_env": "development",
  "hindsight_connected": true,
  "hindsight_base_url": "http://localhost:8888",
  "hindsight_bank_id": "incidentmind-incidents",
  "hindsight_version": "1.3.2",
  "hindsight_error": null,
  "groq_configured": true,
  "groq_model": "openai/gpt-oss-120b",
  "groq_fallback_model": "qwen/qwen3-32b",
  "available_models": ["openai/gpt-oss-120b", "qwen/qwen3-32b"],
  "missing_configuration": []
}
```

---

## 2. Incidents

### `GET /api/incidents/samples`
Returns sample incident payloads from `sample_data/incidents.json` for testing and demonstrations.

### `POST /api/incidents`
Submits an incident, recalls historical Hindsight context, analyzes via Groq, and persists the record in Hindsight.

**Request Body**:
```json
{
  "title": "PostgreSQL connection pool timeout in checkout-service",
  "description": "Checkout API pods returning 503 during traffic spike.",
  "error_logs": "TimeoutError: Pool exhausted; max_pool_size=5 waiting=48",
  "stack_trace": "asyncpg/pool.py:922",
  "severity": "critical",
  "service_name": "checkout-service",
  "timestamp": "2026-12-17T10:30:00Z",
  "model": "openai/gpt-oss-120b"
}
```

**Status Codes**:
- `201 Created`: Analysis completed and persistence status reported (`memory_persistence.saved`).
- `422 Unprocessable Entity`: Invalid or missing required fields.
- `502 Bad Gateway`: Groq API returned an error or malformed output.
- `503 Service Unavailable`: `GROQ_API_KEY` is missing or not configured.

### `GET /api/incidents`
Lists incidents stored in Hindsight memory.

**Query Parameters**:
- `service_name` (optional)
- `severity` (`critical | high | medium | low`, optional)
- `status` (`open | investigating | mitigated | resolved`, optional)
- `limit` (`1..200`, default `100`)

### `GET /api/incidents/{incident_id}`
Retrieves full incident details, telemetry, AI analysis, similar Hindsight matches, and feedback history.

### `POST /api/incidents/{incident_id}/feedback`
Records developer verification (`worked: true/false`), actual root cause, resolution steps, and post-mortem notes into Hindsight.

**Request Body**:
```json
{
  "worked": true,
  "actual_root_cause": "Incorrect connection pool configuration (max_pool_size=5).",
  "resolution_steps": "Updated DB_POOL_MAX_SIZE to 30, validated in staging, restarted checkout-service.",
  "post_mortem_notes": "p99 latency returned below 180ms.",
  "resolved_by": "sre-oncall"
}
```

---

## 3. Hindsight Memory Insights

### `GET /api/memory/insights?limit=50`
Returns Hindsight bank stats (`total_nodes`, `total_documents`, `total_links`, `total_observations`), extracted memory units, entities, and tags.

### `POST /api/memory/reflect`
Runs Hindsight's `areflect` synthesis over stored incident memories.

**Request Body**:
```json
{
  "query": "What caused checkout-service timeouts and how were they resolved?",
  "budget": "mid"
}
```
