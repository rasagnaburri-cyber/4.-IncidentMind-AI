"""Unit tests for HindsightService using the official hindsight_client contract."""

from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from app.config import Settings
from app.models.incident import (
    AIAnalysis,
    ConfidenceLevel,
    IncidentCreate,
    IncidentDetail,
    IncidentStatus,
    RecommendedStep,
    RootCauseHypothesis,
    SeverityLevel,
)
from app.services.hindsight_service import HindsightService


def _make_settings() -> Settings:
    return Settings(
        groq_api_key="gsk_test_123456",
        hindsight_base_url="http://localhost:8888",
        hindsight_bank_id="test-incidents",
    )


def _make_detail(inc_id: str = "INC-TEST-1") -> IncidentDetail:
    return IncidentDetail(
        incident_id=inc_id,
        document_id=f"incident:{inc_id}",
        title="PostgreSQL connection timeout",
        description="Checkout service failed to acquire DB connection within 1500ms.",
        error_logs="TimeoutError: Pool exhausted",
        stack_trace="asyncpg/pool.py:922",
        severity=SeverityLevel.critical,
        service_name="checkout-service",
        status=IncidentStatus.investigating,
        occurred_at="2026-12-17T10:00:00Z",
        ai_analysis=AIAnalysis(
            model_used="openai/gpt-oss-120b",
            summary="Connection pool exhausted.",
            technical_findings=["max_pool_size=5", "timeout=1500ms"],
            possible_root_causes=[
                RootCauseHypothesis(
                    cause="Incorrect connection pool configuration",
                    likelihood=ConfidenceLevel.high,
                    evidence="active=5, waiting=48",
                )
            ],
            recommended_solutions=[
                RecommendedStep(
                    step_number=1,
                    action="Increase max_pool_size and restart after staging validation",
                    rationale="Relieves pool contention",
                    validation_check="Confirm waiting=0 in pool metrics",
                )
            ],
            historical_comparison="No prior incident matched.",
            confidence=ConfidenceLevel.medium,
            confidence_score=0.72,
            uncertainty_disclaimer="Requires staging verification.",
        ),
    )


@pytest.mark.asyncio
async def test_retain_incident_sends_string_metadata_and_confirms_success():
    mock_client = SimpleNamespace(
        aretain=AsyncMock(
            return_value=SimpleNamespace(
                success=True,
                bank_id="test-incidents",
                items_count=1,
                operation_id="op-123",
            )
        ),
        aclose=AsyncMock(),
    )
    service = HindsightService(_make_settings(), client=mock_client)
    detail = _make_detail()

    status = await service.retain_incident(detail)

    assert status.saved is True
    assert status.document_id == "incident:INC-TEST-1"
    assert status.items_count == 1
    call_kwargs = mock_client.aretain.call_args.kwargs
    assert call_kwargs["bank_id"] == "test-incidents"
    assert call_kwargs["document_id"] == "incident:INC-TEST-1"
    assert all(isinstance(k, str) and isinstance(v, str) for k, v in call_kwargs["metadata"].items())


@pytest.mark.asyncio
async def test_retain_incident_never_claims_saved_on_error():
    mock_client = SimpleNamespace(
        aretain=AsyncMock(side_effect=ConnectionError("Hindsight unreachable")),
        aclose=AsyncMock(),
    )
    service = HindsightService(_make_settings(), client=mock_client)
    status = await service.retain_incident(_make_detail())

    assert status.saved is False
    assert "Hindsight unreachable" in (status.error or "")


@pytest.mark.asyncio
async def test_roundtrip_serialize_and_parse_incident_document():
    detail = _make_detail("INC-ROUNDTRIP-1")
    serialized = HindsightService._serialize_incident_content(detail)
    doc = SimpleNamespace(
        id=detail.document_id,
        original_text=serialized,
        created_at="2026-12-17T10:00:00Z",
        updated_at="2026-12-17T10:01:00Z",
        memory_unit_count=4,
        document_metadata=HindsightService._incident_metadata(detail),
        tags=detail.tags,
    )

    parsed = HindsightService._parse_incident_from_document(doc)
    assert parsed is not None
    assert parsed.incident_id == "INC-ROUNDTRIP-1"
    assert parsed.service_name == "checkout-service"
    assert parsed.memory_unit_count == 4
    assert parsed.ai_analysis is not None
    assert parsed.ai_analysis.possible_root_causes[0].cause == "Incorrect connection pool configuration"


@pytest.mark.asyncio
async def test_recall_similar_enriches_with_parent_incident():
    prior_detail = _make_detail("INC-PRIOR-1")
    prior_detail.verified_root_cause = "Incorrect connection pool configuration"
    prior_detail.verified_resolution = "Increase max_pool_size to 30 and restart after validation."
    prior_doc = SimpleNamespace(
        id=prior_detail.document_id,
        original_text=HindsightService._serialize_incident_content(prior_detail),
        created_at="2026-12-16T09:15:00Z",
        updated_at="2026-12-16T09:40:00Z",
        memory_unit_count=3,
        document_metadata=HindsightService._incident_metadata(prior_detail),
        tags=[],
    )

    recall_result = SimpleNamespace(
        id="mem-1",
        text="checkout-service suffered PostgreSQL connection pool timeout due to max_pool_size=5",
        type="experience",
        document_id="incident:INC-PRIOR-1",
        occurred_start="2026-12-16T09:15:00Z",
        mentioned_at="2026-12-16T09:15:00Z",
        tags=["service:checkout-service"],
        scores=SimpleNamespace(final=0.91, semantic=0.88, keyword=0.82, reranker=0.95),
    )

    mock_client = SimpleNamespace(
        arecall=AsyncMock(return_value=SimpleNamespace(results=[recall_result])),
        documents=SimpleNamespace(get_document=AsyncMock(return_value=prior_doc)),
        aclose=AsyncMock(),
    )
    service = HindsightService(_make_settings(), client=mock_client)
    inc = IncidentCreate(
        title="Database connection timeout",
        description="Pods timing out acquiring DB connection.",
        service_name="checkout-service",
        severity=SeverityLevel.critical,
    )

    matches, recall_status = await service.recall_similar(inc)
    assert recall_status == "recalled"
    assert len(matches) == 1
    assert matches[0].incident_id == "INC-PRIOR-1"
    assert matches[0].similarity_score == pytest.approx(0.91)
    assert matches[0].previous_root_cause == "Incorrect connection pool configuration"
    assert "max_pool_size" in (matches[0].previous_resolution or "")
