"""End-to-end API workflow tests simulating persistent Hindsight storage across restarts."""

from __future__ import annotations

import json
from types import SimpleNamespace
from typing import Any, Dict, List
from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app


class InMemoryHindsightSimulator:
    """Persistent in-test simulator adhering strictly to `hindsight_client.Hindsight`."""

    def __init__(self) -> None:
        self.banks: Dict[str, Dict[str, Any]] = {}
        self.docs: Dict[str, Dict[str, Any]] = {}
        self.memories: List[Dict[str, Any]] = []
        self.documents = SimpleNamespace(get_document=self._get_document)
        self.banks_api = SimpleNamespace(get_agent_stats=self._get_agent_stats)
        self.entities = SimpleNamespace(list_entities=self._list_entities)
        self.memory = SimpleNamespace(list_tags=self._list_tags)
        self.monitoring = SimpleNamespace(health_endpoint_health_get=self._health)

    @property
    def banks(self):  # type: ignore[override]
        return self._banks_api_ns

    @banks.setter
    def banks(self, val):
        self._banks_store = val
        self._banks_api_ns = SimpleNamespace(get_agent_stats=self._get_agent_stats)

    async def aclose(self) -> None:
        return None

    async def _health(self):
        return SimpleNamespace(status="ok")

    async def aget_version(self):
        return SimpleNamespace(api_version="1.3.2")

    async def acreate_bank(self, bank_id: str, **kwargs):
        self._banks_store[bank_id] = kwargs
        return SimpleNamespace(bank_id=bank_id, name=kwargs.get("name"))

    async def aretain(
        self,
        bank_id: str,
        content: str,
        timestamp: Any = None,
        context: str | None = None,
        document_id: str | None = None,
        metadata: Dict[str, str] | None = None,
        entities: List[Dict[str, str]] | None = None,
        tags: List[str] | None = None,
        update_mode: str | None = None,
        **kwargs,
    ):
        doc_id = document_id or f"doc-{len(self.docs) + 1}"
        now_ts = str(timestamp or "2026-12-17T10:00:00Z")
        self.docs[doc_id] = {
            "id": doc_id,
            "bank_id": bank_id,
            "original_text": content,
            "created_at": self.docs.get(doc_id, {}).get("created_at", now_ts),
            "updated_at": now_ts,
            "memory_unit_count": 2,
            "tags": tags or [],
            "document_metadata": metadata or {},
        }
        # Remove old memories for replaced document and store fresh fact units
        if update_mode == "replace":
            self.memories = [m for m in self.memories if m["document_id"] != doc_id]

        summary_line = content.split("\n---INCIDENT_RECORD_JSON---", 1)[0].strip()
        self.memories.append(
            {
                "id": f"mem-{len(self.memories) + 1}",
                "text": summary_line[:600],
                "type": "experience",
                "context": context,
                "document_id": doc_id,
                "occurred_start": now_ts,
                "mentioned_at": now_ts,
                "tags": tags or [],
                "entities": [e["text"] for e in (entities or [])],
            }
        )
        return SimpleNamespace(
            success=True,
            bank_id=bank_id,
            items_count=1,
            operation_id=f"op-{len(self.memories)}",
        )

    async def arecall(self, bank_id: str, query: str, **kwargs):
        query_tokens = set(query.lower().split())
        scored = []
        for mem in self.memories:
            mem_tokens = set(mem["text"].lower().split())
            overlap = len(query_tokens & mem_tokens)
            if overlap == 0:
                continue
            score = min(0.99, overlap / max(4, len(query_tokens) * 0.25))
            scored.append(
                SimpleNamespace(
                    id=mem["id"],
                    text=mem["text"],
                    type=mem["type"],
                    document_id=mem["document_id"],
                    occurred_start=mem["occurred_start"],
                    mentioned_at=mem["mentioned_at"],
                    tags=mem["tags"],
                    scores=SimpleNamespace(
                        final=score,
                        semantic=score,
                        keyword=score * 0.9,
                        reranker=score,
                    ),
                )
            )
        scored.sort(key=lambda r: r.scores.final, reverse=True)
        return SimpleNamespace(results=scored[:5])

    async def alist_documents(self, bank_id: str, limit: int = 100, offset: int = 0, **kwargs):
        items = [SimpleNamespace(**doc) for doc in self.docs.values()]
        return SimpleNamespace(items=items[offset : offset + limit], total=len(items), limit=limit, offset=offset)

    async def _get_document(self, bank_id: str, document_id: str):
        if document_id not in self.docs:
            raise RuntimeError("404 Not Found")
        return SimpleNamespace(**self.docs[document_id])

    async def alist_memories(self, bank_id: str, limit: int = 100, offset: int = 0, **kwargs):
        items = [SimpleNamespace(**m) for m in self.memories]
        return SimpleNamespace(items=items[offset : offset + limit], total=len(items), limit=limit, offset=offset)

    async def _get_agent_stats(self, bank_id: str):
        return SimpleNamespace(
            model_dump=lambda: {
                "bank_id": bank_id,
                "total_nodes": len(self.memories),
                "total_documents": len(self.docs),
                "total_links": len(self.memories) * 2,
                "total_observations": 0,
            }
        )

    async def _list_entities(self, bank_id: str, limit: int = 50):
        seen = {}
        for m in self.memories:
            for e in m["entities"]:
                seen[e] = seen.get(e, 0) + 1
        items = [
            SimpleNamespace(
                id=f"ent-{idx}",
                canonical_name=name,
                name=name,
                type="service" if "service" in name else "incident",
                mention_count=count,
                model_dump=lambda n=name, c=count: {"name": n, "mention_count": c},
            )
            for idx, (name, count) in enumerate(seen.items())
        ]
        return SimpleNamespace(items=items, total=len(items), limit=limit, offset=0)

    async def _list_tags(self, bank_id: str):
        tags = sorted({t for d in self.docs.values() for t in d.get("tags", [])})
        return SimpleNamespace(items=tags)

    async def areflect(self, bank_id: str, query: str, **kwargs):
        facts = [SimpleNamespace(id=m["id"], text=m["text"], type=m["type"], context=m["context"]) for m in self.memories[:3]]
        return SimpleNamespace(
            text="Recurring checkout-service timeouts were caused by connection pool exhaustion (max_pool_size=5).",
            based_on=SimpleNamespace(memories=facts),
        )


def _mock_groq_client():
    async def _create(**kwargs):
        user_msg = kwargs["messages"][1]["content"]
        has_history = "Historical Match #1" in user_msg
        payload = {
            "summary": (
                "Recurring DB connection timeout matching prior connection pool exhaustion incident."
                if has_history
                else "Checkout service experiencing PostgreSQL connection pool timeouts."
            ),
            "technical_findings": ["asyncpg TimeoutError after 1500ms", "max_pool_size=5"],
            "possible_root_causes": [
                {
                    "cause": "Incorrect connection pool configuration (max_pool_size too low)",
                    "likelihood": "high" if has_history else "medium",
                    "evidence": "Historical match in Hindsight + pool waiting=62" if has_history else "active=5, waiting=48",
                    "uncertainty_note": "Confirm current deployed Helm pool env vars.",
                }
            ],
            "recommended_solutions": [
                {
                    "step_number": 1,
                    "action": "Inspect and increase DB_POOL_MAX_SIZE and DB_POOL_ACQUIRE_TIMEOUT_MS, validate in staging, then restart checkout-service.",
                    "rationale": "Previously resolved similar incident." if has_history else "Addresses pool exhaustion.",
                    "validation_check": "Verify pool waiting count drops to 0 and p99 < 200ms.",
                    "risk_level": "staged_config_change",
                }
            ],
            "historical_comparison": (
                "Retrieved prior checkout-service pool timeout incident from Hindsight; previous root cause was incorrect connection pool configuration."
                if has_history
                else "No prior incidents found in Hindsight memory."
            ),
            "confidence": "high" if has_history else "medium",
            "confidence_score": 0.85 if has_history else 0.62,
            "uncertainty_disclaimer": "Not guaranteed; validate DB max_connections headroom before restarting.",
        }
        return SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content=json.dumps(payload)))]
        )

    return SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=AsyncMock(side_effect=_create))))


def _build_test_app(simulator: InMemoryHindsightSimulator, groq_key: str = "gsk_test_live"):
    settings = Settings(groq_api_key=groq_key, hindsight_base_url="http://localhost:8888")
    return create_app(
        custom_settings=settings,
        hindsight_client=simulator,
        groq_client=_mock_groq_client() if groq_key else None,
    )


def test_full_demo_workflow_across_simulated_restart():
    persistent_hindsight = InMemoryHindsightSimulator()

    # --- Session 1: Submit Incident #1 and record verified feedback ---
    app1 = _build_test_app(persistent_hindsight)
    with TestClient(app1) as client1:
        health = client1.get("/api/health").json()
        assert health["status"] == "healthy"
        assert health["hindsight_connected"] is True
        assert health["groq_configured"] is True

        samples = client1.get("/api/incidents/samples").json()["samples"]
        assert len(samples) >= 2

        res1 = client1.post(
            "/api/incidents",
            json={
                "title": "PostgreSQL connection pool timeout in checkout-service",
                "service_name": "checkout-service",
                "severity": "critical",
                "description": "Checkout pods timing out acquiring PostgreSQL connections under load.",
                "error_logs": "TimeoutError: Pool exhausted; max_pool_size=5 waiting=48",
                "stack_trace": "asyncpg/pool.py:922",
            },
        )
        assert res1.status_code == 201
        body1 = res1.json()
        assert body1["memory_persistence"]["saved"] is True
        assert body1["memory_recall_count"] == 0
        inc1_id = body1["incident"]["incident_id"]

        fb_res = client1.post(
            f"/api/incidents/{inc1_id}/feedback",
            json={
                "worked": True,
                "actual_root_cause": "Incorrect connection pool configuration (max_pool_size=5).",
                "resolution_steps": "Increase max_pool_size to 30 and restart checkout-service after staging validation.",
                "post_mortem_notes": "Confirmed p99 recovered.",
                "resolved_by": "oncall-sre",
            },
        )
        assert fb_res.status_code == 200
        fb_body = fb_res.json()
        assert fb_body["incident"]["status"] == "resolved"
        assert fb_body["feedback_memory_persistence"]["saved"] is True
        assert fb_body["incident_memory_persistence"]["saved"] is True

    # --- Session 2: Fresh app instance (simulating backend restart!) ---
    app2 = _build_test_app(persistent_hindsight)
    with TestClient(app2) as client2:
        history = client2.get("/api/incidents").json()
        assert len(history) == 1
        assert history[0]["incident_id"] == inc1_id
        assert history[0]["status"] == "resolved"
        assert history[0]["verified_worked"] is True

        res2 = client2.post(
            "/api/incidents",
            json={
                "title": "Database connection timeout errors on checkout-service",
                "service_name": "checkout-service",
                "severity": "critical",
                "description": "Pods logging PostgreSQL connection pool acquisition timeouts after deploy.",
                "error_logs": "TimeoutError: Failed to acquire PostgreSQL connection within 1500ms",
                "stack_trace": "asyncpg/pool.py:922",
            },
        )
        assert res2.status_code == 201
        body2 = res2.json()
        assert body2["memory_recall_status"] == "recalled"
        assert body2["memory_recall_count"] >= 1
        similar = body2["incident"]["similar_incidents"][0]
        assert similar["incident_id"] == inc1_id
        assert "connection pool configuration" in (similar["previous_root_cause"] or "").lower()
        assert "max_pool_size" in (similar["previous_resolution"] or "")

        insights = client2.get("/api/memory/insights").json()
        assert insights["hindsight_connected"] is True
        assert insights["total_memories"] >= 2

        reflect = client2.post("/api/memory/reflect", json={"query": "What caused checkout timeouts?"}).json()
        assert "connection pool" in reflect["answer"].lower()


def test_missing_groq_key_returns_503_and_does_not_fake_ai():
    simulator = InMemoryHindsightSimulator()
    app = _build_test_app(simulator, groq_key="")
    with TestClient(app) as client:

        health = client.get("/api/health").json()
        assert health["status"] == "degraded"
        assert health["groq_configured"] is False

        res = client.post(
            "/api/incidents",
            json={
                "title": "Test incident",
                "service_name": "api-gateway",
                "description": "Testing missing Groq key failure behavior.",
            },
        )
        assert res.status_code == 503
        assert "GROQ_API_KEY" in res.json()["detail"]
