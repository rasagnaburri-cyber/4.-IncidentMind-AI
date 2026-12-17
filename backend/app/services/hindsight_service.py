"""Official Hindsight SDK integration for persistent incident memory."""

from __future__ import annotations

import json
import logging
import re
from typing import Any, Dict, List, Optional, Tuple

from hindsight_client import Hindsight

from app.config import Settings
from app.models.incident import (
    EntitySummary,
    FeedbackEntry,
    IncidentCreate,
    IncidentDetail,
    IncidentStatus,
    IncidentSummary,
    MemoryInsightsResponse,
    MemoryPersistenceStatus,
    MemoryUnitSummary,
    ReflectFactItem,
    ReflectResponsePayload,
    SeverityLevel,
    SimilarIncidentMatch,
)

logger = logging.getLogger(__name__)

JSON_START_MARKER = "---INCIDENT_RECORD_JSON---"
JSON_END_MARKER = "---END_INCIDENT_RECORD_JSON---"


class HindsightServiceError(RuntimeError):
    """Raised when Hindsight cannot be reached or rejects a request."""


class HindsightService:
    """Wrapper around the official `hindsight_client.Hindsight` async API."""

    def __init__(self, settings: Settings, client: Optional[Hindsight] = None) -> None:
        self.settings = settings
        self.bank_id = settings.hindsight_bank_id
        self.client = client or Hindsight(
            base_url=settings.hindsight_base_url,
            api_key=settings.hindsight_api_key or None,
            timeout=settings.hindsight_timeout_seconds,
            user_agent="incidentmind-ai/1.0.0",
        )

    async def close(self) -> None:
        """Close underlying aiohttp client resources."""
        try:
            await self.client.aclose()
        except Exception as exc:  # pragma: no cover - defensive cleanup
            logger.warning("Error closing Hindsight client: %s", exc)

    async def check_health(self) -> Tuple[bool, Optional[str], Optional[str]]:
        """Check live connectivity and version of the Hindsight server."""
        try:
            await self.client.monitoring.health_endpoint_health_get()
            version_str: Optional[str] = None
            try:
                version_resp = await self.client.aget_version()
                version_str = getattr(version_resp, "api_version", None)
            except Exception:
                version_str = None
            return True, version_str, None
        except Exception as exc:
            logger.warning("Hindsight health check failed: %s", exc)
            return False, None, str(exc)

    async def ensure_bank(self) -> bool:
        """Ensure the IncidentMind memory bank exists with incident-optimized config."""
        try:
            await self.client.acreate_bank(
                bank_id=self.bank_id,
                name="IncidentMind AI Persistent Memory",
                retain_mission=(
                    "Extract software incident symptoms, service names, error codes, stack trace signals, "
                    "root causes, troubleshooting steps, verified resolutions, and whether solutions worked or failed."
                ),
                reflect_mission=(
                    "Synthesize recurring incident patterns, root causes, and verified runbooks accurately. "
                    "Clearly distinguish verified successful resolutions from failed attempts and unverified hypotheses."
                ),
                enable_observations=True,
                enable_text_search=True,
                enable_temporal_retrieval=True,
                enable_graph_retrieval=True,
                enable_reranking=True,
            )
            return True
        except Exception as exc:
            logger.warning("Could not initialize Hindsight bank '%s': %s", self.bank_id, exc)
            return False

    @staticmethod
    def _build_recall_query(incident: IncidentCreate) -> str:
        parts = [
            f"Service: {incident.service_name}",
            f"Severity: {incident.severity.value}",
            f"Incident: {incident.title}",
            f"Symptoms: {incident.description[:800]}",
        ]
        if incident.error_logs:
            parts.append(f"Error logs:\n{incident.error_logs[:1200]}")
        if incident.stack_trace:
            parts.append(f"Stack trace:\n{incident.stack_trace[:800]}")
        return "\n".join(parts)

    @staticmethod
    def _extract_parent_incident_id(document_id: Optional[str]) -> Optional[str]:
        if not document_id:
            return None
        if document_id.startswith("incident:"):
            return document_id.split("incident:", 1)[1]
        if document_id.startswith("feedback:"):
            # Format: feedback:<incident_id>:<feedback_id>
            segments = document_id.split(":", 2)
            if len(segments) >= 2:
                return segments[1]
        return None

    @staticmethod
    def _serialize_incident_content(detail: IncidentDetail) -> str:
        """Render an incident as both Hindsight-extractable prose and structured JSON."""
        root_causes_text = (
            "; ".join(
                f"{rc.cause} (likelihood: {rc.likelihood.value})"
                for rc in detail.ai_analysis.possible_root_causes
            )
            if detail.ai_analysis and detail.ai_analysis.possible_root_causes
            else "Pending analysis"
        )
        recommended_text = (
            " | ".join(
                f"Step {s.step_number}: {s.action} (validate: {s.validation_check})"
                for s in detail.ai_analysis.recommended_solutions
            )
            if detail.ai_analysis and detail.ai_analysis.recommended_solutions
            else "None"
        )
        feedback_lines = []
        for fb in detail.feedback_history:
            outcome = "WORKED" if fb.worked else "DID NOT WORK"
            feedback_lines.append(
                f"- [{fb.submitted_at}] Outcome={outcome} by {fb.resolved_by}. "
                f"Actual Root Cause: {fb.actual_root_cause}. "
                f"Resolution Steps: {fb.resolution_steps}. "
                f"Post-mortem: {fb.post_mortem_notes}"
            )
        feedback_block = "\n".join(feedback_lines) if feedback_lines else "No developer feedback recorded yet."

        narrative = (
            f"INCIDENT REPORT {detail.incident_id}\n"
            f"Title: {detail.title}\n"
            f"Service: {detail.service_name}\n"
            f"Severity: {detail.severity.value}\n"
            f"Status: {detail.status.value}\n"
            f"Occurred At: {detail.occurred_at}\n"
            f"Description: {detail.description}\n"
            f"Error Logs:\n{detail.error_logs or 'None'}\n"
            f"Stack Trace:\n{detail.stack_trace or 'None'}\n"
            f"AI Summary: {detail.ai_analysis.summary if detail.ai_analysis else 'N/A'}\n"
            f"Hypothesized Root Causes: {root_causes_text}\n"
            f"Recommended Troubleshooting Steps: {recommended_text}\n"
            f"Verified Root Cause: {detail.verified_root_cause or 'Unverified'}\n"
            f"Verified Resolution: {detail.verified_resolution or 'Unverified'}\n"
            f"Developer Feedback History:\n{feedback_block}\n"
        )

        payload_json = detail.model_dump_json(indent=2)
        return f"{narrative}\n{JSON_START_MARKER}\n{payload_json}\n{JSON_END_MARKER}"

    @staticmethod
    def _parse_incident_from_document(doc: Any) -> Optional[IncidentDetail]:
        """Reconstruct `IncidentDetail` from a Hindsight DocumentResponse."""
        original_text = getattr(doc, "original_text", None) or ""
        doc_id = getattr(doc, "id", "")
        created_at = getattr(doc, "created_at", "") or ""
        updated_at = getattr(doc, "updated_at", "") or ""
        memory_unit_count = getattr(doc, "memory_unit_count", 0) or 0
        metadata = getattr(doc, "document_metadata", None) or {}
        tags = getattr(doc, "tags", None) or []

        pattern = re.compile(
            re.escape(JSON_START_MARKER) + r"\s*(\{.*?\})\s*" + re.escape(JSON_END_MARKER),
            re.DOTALL,
        )
        match = pattern.search(original_text)
        if match:
            try:
                data = json.loads(match.group(1))
                data["created_at"] = data.get("created_at") or created_at
                data["updated_at"] = updated_at or data.get("updated_at") or ""
                data["memory_unit_count"] = memory_unit_count
                return IncidentDetail.model_validate(data)
            except Exception as exc:
                logger.warning("Failed parsing embedded incident JSON for %s: %s", doc_id, exc)

        # Fallback reconstruction from metadata + original_text if JSON marker wasn't preserved
        incident_id = metadata.get("incident_id") or doc_id.replace("incident:", "", 1)
        if not incident_id:
            return None

        severity_raw = metadata.get("severity", "high")
        status_raw = metadata.get("status", "open")
        return IncidentDetail(
            incident_id=incident_id,
            document_id=doc_id,
            title=metadata.get("title") or f"Incident {incident_id}",
            description=original_text[:2000] if original_text else "Stored in Hindsight memory.",
            severity=SeverityLevel(severity_raw) if severity_raw in SeverityLevel._value2member_map_ else SeverityLevel.high,
            status=IncidentStatus(status_raw) if status_raw in IncidentStatus._value2member_map_ else IncidentStatus.open,
            service_name=metadata.get("service_name", "unknown-service"),
            occurred_at=metadata.get("occurred_at") or created_at,
            created_at=created_at,
            updated_at=updated_at,
            memory_unit_count=memory_unit_count,
            tags=list(tags),
        )

    @staticmethod
    def _incident_metadata(detail: IncidentDetail) -> Dict[str, str]:
        """Build string-only metadata dict required by Hindsight MemoryItem."""
        verified_worked = "pending"
        if detail.feedback_history:
            latest = detail.feedback_history[-1]
            verified_worked = "true" if latest.worked else "false"
        summary_preview = ""
        if detail.ai_analysis and detail.ai_analysis.summary:
            summary_preview = detail.ai_analysis.summary[:280]
        else:
            summary_preview = detail.description[:280]

        return {
            "record_type": "incident",
            "incident_id": detail.incident_id,
            "title": detail.title[:240],
            "service_name": detail.service_name[:120],
            "severity": detail.severity.value,
            "status": detail.status.value,
            "occurred_at": detail.occurred_at,
            "verified_worked": verified_worked,
            "summary_preview": summary_preview,
        }

    @staticmethod
    def _incident_tags(detail: IncidentDetail) -> List[str]:
        tags = [
            "record:incident",
            f"incident:{detail.incident_id}",
            f"service:{detail.service_name}",
            f"severity:{detail.severity.value}",
            f"status:{detail.status.value}",
        ]
        if detail.feedback_history:
            latest = detail.feedback_history[-1]
            tags.append(f"outcome:{'worked' if latest.worked else 'failed'}")
        return tags

    async def recall_similar(self, incident: IncidentCreate) -> Tuple[List[SimilarIncidentMatch], str]:
        """Retrieve relevant historical incidents & memories from Hindsight via `arecall`."""
        query = self._build_recall_query(incident)
        try:
            recall_resp = await self.client.arecall(
                bank_id=self.bank_id,
                query=query,
                budget="high",
                max_tokens=4096,
                include_entities=True,
                include_chunks=False,
            )
        except Exception as exc:
            logger.warning("Hindsight recall failed: %s", exc)
            return [], f"error: {exc}"

        raw_results = getattr(recall_resp, "results", None) or []
        if not raw_results:
            return [], "no_prior_memories"

        incident_cache: Dict[str, Optional[IncidentDetail]] = {}
        seen_incidents: Dict[str, SimilarIncidentMatch] = {}
        standalone_matches: List[SimilarIncidentMatch] = []

        for result in raw_results:
            scores = getattr(result, "scores", None)
            final_score = float(scores.final) if scores and scores.final is not None else None
            semantic_score = float(scores.semantic) if scores and scores.semantic is not None else None
            keyword_score = float(scores.keyword) if scores and scores.keyword is not None else None
            reranker_score = float(scores.reranker) if scores and scores.reranker is not None else None

            doc_id = getattr(result, "document_id", None)
            parent_incident_id = self._extract_parent_incident_id(doc_id)

            enriched: Optional[IncidentDetail] = None
            if parent_incident_id:
                if parent_incident_id not in incident_cache:
                    try:
                        incident_cache[parent_incident_id] = await self.get_incident(parent_incident_id)
                    except Exception:
                        incident_cache[parent_incident_id] = None
                enriched = incident_cache[parent_incident_id]

            previous_root_cause: Optional[str] = None
            previous_resolution: Optional[str] = None
            verified_outcome: Optional[str] = None

            if enriched:
                if enriched.verified_root_cause:
                    previous_root_cause = enriched.verified_root_cause
                elif enriched.ai_analysis and enriched.ai_analysis.possible_root_causes:
                    previous_root_cause = enriched.ai_analysis.possible_root_causes[0].cause

                if enriched.verified_resolution:
                    previous_resolution = enriched.verified_resolution
                elif enriched.ai_analysis and enriched.ai_analysis.recommended_solutions:
                    previous_resolution = enriched.ai_analysis.recommended_solutions[0].action

                if enriched.feedback_history:
                    latest = enriched.feedback_history[-1]
                    verified_outcome = "worked" if latest.worked else "failed"
                else:
                    verified_outcome = "unverified"

            match = SimilarIncidentMatch(
                memory_id=getattr(result, "id", ""),
                document_id=doc_id,
                incident_id=parent_incident_id,
                title=enriched.title if enriched else None,
                service_name=enriched.service_name if enriched else None,
                severity=enriched.severity.value if enriched else None,
                status=enriched.status.value if enriched else None,
                memory_type=getattr(result, "type", None),
                memory_text=getattr(result, "text", ""),
                similarity_score=final_score,
                semantic_score=semantic_score,
                keyword_score=keyword_score,
                reranker_score=reranker_score,
                occurred_at=(
                    enriched.occurred_at
                    if enriched
                    else getattr(result, "occurred_start", None) or getattr(result, "mentioned_at", None)
                ),
                previous_root_cause=previous_root_cause,
                previous_resolution=previous_resolution,
                verified_outcome=verified_outcome,
                tags=list(getattr(result, "tags", None) or []),
            )

            if parent_incident_id:
                existing = seen_incidents.get(parent_incident_id)
                existing_score = existing.similarity_score or 0.0 if existing else -1.0
                new_score = match.similarity_score or 0.0
                if existing is None or new_score > existing_score:
                    seen_incidents[parent_incident_id] = match
            else:
                standalone_matches.append(match)

        combined = sorted(
            list(seen_incidents.values()) + standalone_matches,
            key=lambda item: item.similarity_score or 0.0,
            reverse=True,
        )
        return combined[:8], "recalled"

    async def retain_incident(
        self,
        detail: IncidentDetail,
        replace_existing: bool = False,
    ) -> MemoryPersistenceStatus:
        """Persist an incident record to Hindsight via `aretain`."""
        content = self._serialize_incident_content(detail)
        metadata = self._incident_metadata(detail)
        tags = self._incident_tags(detail)
        entities = [
            {"text": detail.service_name, "type": "service"},
            {"text": detail.incident_id, "type": "incident"},
        ]

        try:
            resp = await self.client.aretain(
                bank_id=self.bank_id,
                content=content,
                timestamp=detail.occurred_at,
                context=f"incident_report service:{detail.service_name} severity:{detail.severity.value}",
                document_id=detail.document_id,
                metadata=metadata,
                entities=entities,
                tags=tags,
                update_mode="replace" if replace_existing else None,
            )
            saved = bool(getattr(resp, "success", False))
            return MemoryPersistenceStatus(
                saved=saved,
                bank_id=getattr(resp, "bank_id", self.bank_id),
                document_id=detail.document_id,
                items_count=int(getattr(resp, "items_count", 0) or 0),
                operation_id=getattr(resp, "operation_id", None),
                error=None if saved else "Hindsight retain returned success=False",
            )
        except Exception as exc:
            logger.error("Failed to retain incident %s in Hindsight: %s", detail.incident_id, exc)
            return MemoryPersistenceStatus(
                saved=False,
                bank_id=self.bank_id,
                document_id=detail.document_id,
                items_count=0,
                error=str(exc),
            )

    async def retain_feedback(
        self,
        detail: IncidentDetail,
        feedback: FeedbackEntry,
    ) -> MemoryPersistenceStatus:
        """Persist a verified resolution / post-mortem feedback memory in Hindsight."""
        outcome_label = "WORKED (Verified Solution)" if feedback.worked else "FAILED (Did Not Resolve)"
        content = (
            f"RESOLUTION FEEDBACK FOR {detail.incident_id} ({detail.title})\n"
            f"Service: {detail.service_name}\n"
            f"Severity: {detail.severity.value}\n"
            f"Outcome: {outcome_label}\n"
            f"Actual Root Cause: {feedback.actual_root_cause}\n"
            f"Resolution Steps Taken: {feedback.resolution_steps}\n"
            f"Post-Mortem Notes: {feedback.post_mortem_notes or 'None'}\n"
            f"Submitted By: {feedback.resolved_by} at {feedback.submitted_at}\n"
        )
        doc_id = f"feedback:{detail.incident_id}:{feedback.feedback_id}"
        tags = [
            "record:feedback",
            f"incident:{detail.incident_id}",
            f"service:{detail.service_name}",
            f"outcome:{'worked' if feedback.worked else 'failed'}",
        ]
        metadata = {
            "record_type": "feedback",
            "incident_id": detail.incident_id,
            "feedback_id": feedback.feedback_id,
            "service_name": detail.service_name,
            "worked": "true" if feedback.worked else "false",
        }
        try:
            resp = await self.client.aretain(
                bank_id=self.bank_id,
                content=content,
                timestamp=feedback.submitted_at,
                context=f"resolution_feedback service:{detail.service_name} outcome:{'worked' if feedback.worked else 'failed'}",
                document_id=doc_id,
                metadata=metadata,
                entities=[
                    {"text": detail.service_name, "type": "service"},
                    {"text": detail.incident_id, "type": "incident"},
                ],
                tags=tags,
            )
            saved = bool(getattr(resp, "success", False))
            return MemoryPersistenceStatus(
                saved=saved,
                bank_id=getattr(resp, "bank_id", self.bank_id),
                document_id=doc_id,
                items_count=int(getattr(resp, "items_count", 0) or 0),
                operation_id=getattr(resp, "operation_id", None),
                error=None if saved else "Hindsight feedback retain returned success=False",
            )
        except Exception as exc:
            logger.error("Failed to retain feedback for %s: %s", detail.incident_id, exc)
            return MemoryPersistenceStatus(
                saved=False,
                bank_id=self.bank_id,
                document_id=doc_id,
                items_count=0,
                error=str(exc),
            )

    async def list_incidents(
        self,
        service_name: Optional[str] = None,
        severity: Optional[SeverityLevel] = None,
        status: Optional[IncidentStatus] = None,
        limit: int = 100,
    ) -> List[IncidentSummary]:
        """List all persisted incidents from Hindsight documents."""
        try:
            docs_resp = await self.client.alist_documents(
                bank_id=self.bank_id,
                limit=min(max(limit, 50), 200),
                offset=0,
            )
        except Exception as exc:
            raise HindsightServiceError(f"Failed to list incidents from Hindsight: {exc}") from exc

        items = getattr(docs_resp, "items", None) or []
        summaries: List[IncidentSummary] = []

        for doc in items:
            doc_id = getattr(doc, "id", "")
            meta = getattr(doc, "document_metadata", None) or {}
            if not (doc_id.startswith("incident:") or meta.get("record_type") == "incident"):
                continue

            inc_id = meta.get("incident_id") or doc_id.replace("incident:", "", 1)
            svc = meta.get("service_name") or "unknown-service"
            sev_raw = meta.get("severity") or "high"
            stat_raw = meta.get("status") or "open"

            sev = SeverityLevel(sev_raw) if sev_raw in SeverityLevel._value2member_map_ else SeverityLevel.high
            stat = IncidentStatus(stat_raw) if stat_raw in IncidentStatus._value2member_map_ else IncidentStatus.open

            if service_name and svc.lower() != service_name.lower():
                continue
            if severity and sev != severity:
                continue
            if status and stat != status:
                continue

            worked_raw = meta.get("verified_worked", "pending")
            verified_worked: Optional[bool] = None
            if worked_raw == "true":
                verified_worked = True
            elif worked_raw == "false":
                verified_worked = False

            summaries.append(
                IncidentSummary(
                    incident_id=inc_id,
                    document_id=doc_id,
                    title=meta.get("title") or f"Incident {inc_id}",
                    service_name=svc,
                    severity=sev,
                    status=stat,
                    occurred_at=meta.get("occurred_at") or getattr(doc, "created_at", "") or "",
                    created_at=getattr(doc, "created_at", "") or "",
                    updated_at=getattr(doc, "updated_at", "") or "",
                    memory_unit_count=int(getattr(doc, "memory_unit_count", 0) or 0),
                    verified_worked=verified_worked,
                    summary_preview=meta.get("summary_preview") or "",
                    tags=list(getattr(doc, "tags", None) or []),
                )
            )

        summaries.sort(key=lambda s: s.occurred_at or s.created_at, reverse=True)
        return summaries[:limit]

    async def get_incident(self, incident_id: str) -> Optional[IncidentDetail]:
        """Fetch full incident record from Hindsight by incident ID."""
        doc_id = incident_id if incident_id.startswith("incident:") else f"incident:{incident_id}"
        try:
            doc = await self.client.documents.get_document(self.bank_id, doc_id)
        except Exception as exc:
            msg = str(exc).lower()
            if "404" in msg or "not found" in msg:
                return None
            raise HindsightServiceError(f"Failed to retrieve incident '{incident_id}' from Hindsight: {exc}") from exc

        return self._parse_incident_from_document(doc)

    async def get_memory_insights(self, limit: int = 50) -> MemoryInsightsResponse:
        """Inspect Hindsight memory bank stats, extracted facts, entities, and tags."""
        connected, _, health_err = await self.check_health()
        if not connected:
            return MemoryInsightsResponse(
                bank_id=self.bank_id,
                hindsight_connected=False,
                hindsight_error=health_err or "Hindsight server unreachable",
            )

        stats_dict: Dict[str, Any] = {}
        try:
            stats_obj = await self.client.banks.get_agent_stats(self.bank_id)
            stats_dict = stats_obj.model_dump() if hasattr(stats_obj, "model_dump") else {}
        except Exception as exc:
            logger.info("Bank stats unavailable (bank may be empty): %s", exc)

        memories: List[MemoryUnitSummary] = []
        total_memories = 0
        try:
            mem_resp = await self.client.alist_memories(bank_id=self.bank_id, limit=limit, offset=0)
            total_memories = int(getattr(mem_resp, "total", 0) or 0)
            for m in getattr(mem_resp, "items", None) or []:
                raw_entities = getattr(m, "entities", None) or []
                entity_names = [
                    e if isinstance(e, str) else getattr(e, "name", str(e))
                    for e in raw_entities
                ]
                memories.append(
                    MemoryUnitSummary(
                        id=getattr(m, "id", ""),
                        text=getattr(m, "text", ""),
                        type=getattr(m, "type", None),
                        context=getattr(m, "context", None),
                        document_id=getattr(m, "document_id", None),
                        occurred_start=getattr(m, "occurred_start", None),
                        mentioned_at=getattr(m, "mentioned_at", None),
                        tags=list(getattr(m, "tags", None) or []),
                        entities=entity_names,
                    )
                )
        except Exception as exc:
            logger.info("List memories returned error: %s", exc)

        entities: List[EntitySummary] = []
        try:
            ent_resp = await self.client.entities.list_entities(self.bank_id, limit=50)
            for ent in getattr(ent_resp, "items", None) or []:
                raw_dict = ent.model_dump() if hasattr(ent, "model_dump") else {}
                entities.append(
                    EntitySummary(
                        id=getattr(ent, "id", None),
                        name=getattr(ent, "canonical_name", None) or getattr(ent, "name", "unknown"),
                        type=getattr(ent, "type", None),
                        mention_count=getattr(ent, "mention_count", None),
                        raw=raw_dict,
                    )
                )
        except Exception as exc:
            logger.info("List entities returned error: %s", exc)

        tags: List[str] = []
        try:
            tags_resp = await self.client.memory.list_tags(self.bank_id)
            raw_tags = getattr(tags_resp, "items", None) or getattr(tags_resp, "tags", None) or []
            tags = [t if isinstance(t, str) else getattr(t, "tag", str(t)) for t in raw_tags]
        except Exception:
            tags = []

        docs_count = int(stats_dict.get("total_documents", 0) or 0)
        if not docs_count:
            try:
                docs_resp = await self.client.alist_documents(bank_id=self.bank_id, limit=1)
                docs_count = int(getattr(docs_resp, "total", 0) or 0)
            except Exception:
                pass

        return MemoryInsightsResponse(
            bank_id=self.bank_id,
            hindsight_connected=True,
            stats=stats_dict,
            memories=memories,
            total_memories=total_memories,
            entities=entities,
            tags=tags,
            documents_count=docs_count,
        )

    async def reflect_on_memories(self, query: str, budget: str = "mid") -> ReflectResponsePayload:
        """Synthesize reasoning over Hindsight incident memories using `areflect`."""
        try:
            resp = await self.client.areflect(
                bank_id=self.bank_id,
                query=query,
                budget=budget,
                include_facts=True,
            )
        except Exception as exc:
            raise HindsightServiceError(f"Hindsight reflect failed: {exc}") from exc

        based_on_items: List[ReflectFactItem] = []
        based_on = getattr(resp, "based_on", None)
        if based_on:
            memories_used = getattr(based_on, "memories", None) or []
            for fact in memories_used:
                based_on_items.append(
                    ReflectFactItem(
                        id=getattr(fact, "id", None),
                        text=getattr(fact, "text", ""),
                        type=getattr(fact, "type", None),
                        context=getattr(fact, "context", None),
                    )
                )

        return ReflectResponsePayload(
            query=query,
            answer=getattr(resp, "text", "") or "",
            based_on=based_on_items,
        )
