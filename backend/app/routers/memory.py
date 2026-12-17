"""Hindsight memory bank inspection and reflection endpoints."""

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.dependencies import get_hindsight_service
from app.models.incident import (
    MemoryInsightsResponse,
    ReflectRequestPayload,
    ReflectResponsePayload,
)
from app.services.hindsight_service import HindsightService, HindsightServiceError

router = APIRouter(prefix="/api/memory", tags=["Hindsight Memory"])


@router.get("/insights", response_model=MemoryInsightsResponse)
async def get_memory_insights(
    limit: int = Query(default=50, ge=1, le=200),
    hindsight: HindsightService = Depends(get_hindsight_service),
) -> MemoryInsightsResponse:
    """Return Hindsight bank statistics, extracted memories, entities, and tags."""
    return await hindsight.get_memory_insights(limit=limit)


@router.post("/reflect", response_model=ReflectResponsePayload)
async def reflect_memories(
    payload: ReflectRequestPayload,
    hindsight: HindsightService = Depends(get_hindsight_service),
) -> ReflectResponsePayload:
    """Run Hindsight's `reflect` operation to synthesize insights over stored incidents."""
    try:
        return await hindsight.reflect_on_memories(query=payload.query, budget=payload.budget)
    except HindsightServiceError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
