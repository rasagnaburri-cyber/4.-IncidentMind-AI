"""Orchestrator implementing the 10-step IncidentMind AI workflow."""

from __future__ import annotations

import logging
import uuid
from datetime import datetime, timezone
from typing import Optional

from app.models.incident import (
    FeedbackCreate,
    FeedbackEntry,
    FeedbackResponse,
    IncidentAnalysisResponse,
    IncidentCreate,
    IncidentDetail,
    IncidentStatus,
)
from app.services.groq_service import GroqService
from app.services.hindsight_service import HindsightService

logger = logging.getLogger(__name__)


class IncidentNotFoundError(LookupError):
    """Raised when an incident cannot be found in Hindsight."""


class IncidentAgent:
    """Coordinates Hindsight recall, Groq analysis, Hindsight retain, and feedback learning."""

    def __init__(self, hindsight: HindsightService, groq: GroqService) -> None:
        self.hindsight = hindsight
        self.groq = groq

    @staticmethod
    def _generate_incident_id() -> str:
        stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
        suffix = uuid.uuid4().hex[:6].upper()
        return f"INC-{stamp}-{suffix}"

    @staticmethod
    def _generate_feedback_id() -> str:
        return f"FB-{uuid.uuid4().hex[:8].upper()}"

    async def process_incident(self, payload: IncidentCreate) -> IncidentAnalysisResponse:
        """Execute steps 1-8 of the IncidentMind AI workflow."""
        # Step 3: Retrieve relevant historical memories from Hindsight BEFORE LLM analysis
        similar_incidents, recall_status = await self.hindsight.recall_similar(payload)
        logger.info(
            "Hindsight recall completed (status=%s, matches=%d)",
            recall_status,
            len(similar_incidents),
        )

        # Steps 4-6: Send current incident + Hindsight context to Groq for analysis
        analysis = await self.groq.analyze_incident(
            incident=payload,
            similar_incidents=similar_incidents,
            recall_status=recall_status,
        )

        incident_id = self._generate_incident_id()
        occurred_at = payload.resolved_timestamp_iso()
        now_iso = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")

        detail = IncidentDetail(
            incident_id=incident_id,
            document_id=f"incident:{incident_id}",
            title=payload.title,
            description=payload.description,
            error_logs=payload.error_logs,
            stack_trace=payload.stack_trace,
            severity=payload.severity,
            service_name=payload.service_name,
            status=IncidentStatus.investigating,
            occurred_at=occurred_at,
            created_at=now_iso,
            updated_at=now_iso,
            ai_analysis=analysis,
            similar_incidents=similar_incidents,
            tags=[
                "record:incident",
                f"incident:{incident_id}",
                f"service:{payload.service_name}",
                f"severity:{payload.severity.value}",
                "status:investigating",
            ],
        )

        # Step 8: Persist incident + analysis in Hindsight (never claim saved unless confirmed)
        persistence = await self.hindsight.retain_incident(detail, replace_existing=False)

        return IncidentAnalysisResponse(
            incident=detail,
            memory_recall_status=recall_status,
            memory_recall_count=len(similar_incidents),
            memory_persistence=persistence,
        )

    async def submit_feedback(
        self,
        incident_id: str,
        payload: FeedbackCreate,
    ) -> FeedbackResponse:
        """Execute steps 9-10: record developer outcome and persist learning in Hindsight."""
        detail: Optional[IncidentDetail] = await self.hindsight.get_incident(incident_id)
        if detail is None:
            raise IncidentNotFoundError(f"Incident '{incident_id}' not found in Hindsight memory.")

        now_iso = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
        feedback_entry = FeedbackEntry(
            feedback_id=self._generate_feedback_id(),
            incident_id=detail.incident_id,
            worked=payload.worked,
            actual_root_cause=payload.actual_root_cause,
            resolution_steps=payload.resolution_steps,
            post_mortem_notes=payload.post_mortem_notes,
            resolved_by=payload.resolved_by,
            submitted_at=now_iso,
        )

        detail.feedback_history.append(feedback_entry)
        detail.updated_at = now_iso
        if payload.worked:
            detail.status = IncidentStatus.resolved
            detail.verified_root_cause = payload.actual_root_cause
            detail.verified_resolution = payload.resolution_steps
        else:
            detail.status = IncidentStatus.investigating

        feedback_persistence = await self.hindsight.retain_feedback(detail, feedback_entry)
        incident_persistence = await self.hindsight.retain_incident(detail, replace_existing=True)

        return FeedbackResponse(
            feedback=feedback_entry,
            incident=detail,
            feedback_memory_persistence=feedback_persistence,
            incident_memory_persistence=incident_persistence,
        )
