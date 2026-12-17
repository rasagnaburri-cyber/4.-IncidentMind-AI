"""Incident submission, analysis, history, and feedback endpoints."""

from __future__ import annotations

import json
import logging
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.config import Settings
from app.dependencies import get_app_settings, get_hindsight_service, get_incident_agent
from app.models.incident import (
    FeedbackCreate,
    FeedbackResponse,
    IncidentAnalysisResponse,
    IncidentCreate,
    IncidentDetail,
    IncidentStatus,
    IncidentSummary,
    SeverityLevel,
)
from app.services.groq_service import GroqAnalysisError, GroqConfigError
from app.services.hindsight_service import HindsightService, HindsightServiceError
from app.services.incident_agent import IncidentAgent, IncidentNotFoundError

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/incidents", tags=["Incidents"])


@router.get("/samples")
async def get_sample_incidents(
    settings: Settings = Depends(get_app_settings),
) -> Dict[str, List[Dict[str, Any]]]:
    """Return realistic sample incidents for testing and live demonstrations."""
    path = settings.sample_data_path
    if not path.exists():
        return {"samples": []}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return {"samples": data if isinstance(data, list) else []}
    except Exception as exc:
        logger.error("Failed reading sample incidents from %s: %s", path, exc)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to load sample incident dataset.",
        ) from exc


@router.post("", response_model=IncidentAnalysisResponse, status_code=status.HTTP_201_CREATED)
async def submit_incident(
    payload: IncidentCreate,
    agent: IncidentAgent = Depends(get_incident_agent),
) -> IncidentAnalysisResponse:
    """Submit a new incident, recall historical Hindsight context, analyze via Groq, and persist."""
    try:
        return await agent.process_incident(payload)
    except GroqConfigError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
    except GroqAnalysisError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(exc),
        ) from exc


@router.get("", response_model=List[IncidentSummary])
async def list_incidents(
    service_name: Optional[str] = Query(default=None),
    severity: Optional[SeverityLevel] = Query(default=None),
    incident_status: Optional[IncidentStatus] = Query(default=None, alias="status"),
    limit: int = Query(default=100, ge=1, le=200),
    hindsight: HindsightService = Depends(get_hindsight_service),
) -> List[IncidentSummary]:
    """List submitted incidents persisted in Hindsight memory."""
    try:
        return await hindsight.list_incidents(
            service_name=service_name,
            severity=severity,
            status=incident_status,
            limit=limit,
        )
    except HindsightServiceError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc


@router.get("/{incident_id}", response_model=IncidentDetail)
async def get_incident_detail(
    incident_id: str,
    hindsight: HindsightService = Depends(get_hindsight_service),
) -> IncidentDetail:
    """Retrieve full details for a single incident from Hindsight."""
    try:
        detail = await hindsight.get_incident(incident_id)
    except HindsightServiceError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc

    if detail is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Incident '{incident_id}' not found in Hindsight memory.",
        )
    return detail


@router.post("/{incident_id}/feedback", response_model=FeedbackResponse)
async def submit_incident_feedback(
    incident_id: str,
    payload: FeedbackCreate,
    agent: IncidentAgent = Depends(get_incident_agent),
) -> FeedbackResponse:
    """Submit developer resolution feedback and persist learning into Hindsight."""
    try:
        return await agent.submit_feedback(incident_id, payload)
    except IncidentNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    except HindsightServiceError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
