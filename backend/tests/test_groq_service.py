"""Unit tests for GroqService prompt construction, JSON parsing, and error handling."""

import json
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from app.config import Settings
from app.models.incident import IncidentCreate, SeverityLevel, SimilarIncidentMatch
from app.services.groq_service import GroqAnalysisError, GroqConfigError, GroqService


@pytest.mark.asyncio
async def test_missing_groq_key_raises_config_error():
    settings = Settings(groq_api_key="gsk_your_groq_api_key_here")
    service = GroqService(settings)
    inc = IncidentCreate(
        title="DB timeout",
        description="Database connection timeout during checkout.",
        service_name="checkout-service",
    )
    with pytest.raises(GroqConfigError):
        await service.analyze_incident(inc, [], "no_prior_memories")


@pytest.mark.asyncio
async def test_qwen_think_tags_and_fences_are_cleaned_before_json_parse():
    payload = {
        "summary": "Connection pool saturated on checkout-service.",
        "technical_findings": ["TimeoutError at 1500ms"],
        "possible_root_causes": [
            {
                "cause": "Pool size too small",
                "likelihood": "high",
                "evidence": "Matches INC-1",
                "uncertainty_note": "Verify current Helm config values",
            }
        ],
        "recommended_solutions": [
            {
                "step_number": 1,
                "action": "Inspect DB_POOL_MAX_SIZE and validate in staging",
                "rationale": "Resolved INC-1 previously",
                "validation_check": "Check pool waiting count == 0",
                "risk_level": "staged_config_change",
            }
        ],
        "historical_comparison": "Highly similar to INC-1.",
        "confidence": "high",
        "confidence_score": 0.86,
        "uncertainty_disclaimer": "Not guaranteed without verifying live config.",
    }
    raw_content = f"<think>Reasoning about pool size...</think>\n```json\n{json.dumps(payload)}\n```"

    mock_groq = SimpleNamespace(
        chat=SimpleNamespace(
            completions=SimpleNamespace(
                create=AsyncMock(
                    return_value=SimpleNamespace(
                        choices=[SimpleNamespace(message=SimpleNamespace(content=raw_content))]
                    )
                )
            )
        )
    )
    settings = Settings(groq_api_key="gsk_real_test", groq_model="qwen/qwen3-32b")
    service = GroqService(settings, client=mock_groq)

    inc = IncidentCreate(
        title="DB connection timeout",
        description="Timeout acquiring connection from pool.",
        service_name="checkout-service",
        severity=SeverityLevel.critical,
    )
    match = SimilarIncidentMatch(
        memory_id="mem-1",
        incident_id="INC-1",
        title="PostgreSQL connection pool timeout",
        service_name="checkout-service",
        memory_text="Pool exhausted due to max_pool_size=5.",
        similarity_score=0.92,
        previous_root_cause="Incorrect connection pool configuration",
        previous_resolution="Increase max_pool_size and restart after validation",
        verified_outcome="worked",
    )

    result = await service.analyze_incident(inc, [match], "recalled")
    assert result.model_used == "qwen/qwen3-32b"
    assert result.confidence.value == "high"
    assert result.recommended_solutions[0].requires_human_approval is True
    sent_prompt = mock_groq.chat.completions.create.call_args.kwargs["messages"][1]["content"]
    assert "Incorrect connection pool configuration" in sent_prompt


@pytest.mark.asyncio
async def test_groq_invalid_json_raises_analysis_error():
    mock_groq = SimpleNamespace(
        chat=SimpleNamespace(
            completions=SimpleNamespace(
                create=AsyncMock(
                    return_value=SimpleNamespace(
                        choices=[SimpleNamespace(message=SimpleNamespace(content="not json at all"))]
                    )
                )
            )
        )
    )
    settings = Settings(groq_api_key="gsk_real_test")
    service = GroqService(settings, client=mock_groq)
    inc = IncidentCreate(
        title="DB timeout",
        description="Connection pool timeout on checkout.",
        service_name="checkout-service",
    )
    with pytest.raises(GroqAnalysisError):
        await service.analyze_incident(inc, [], "no_prior_memories")
