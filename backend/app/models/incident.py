"""Pydantic models for incidents, AI analysis, Hindsight memories, and feedback."""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field, field_validator


class SeverityLevel(str, Enum):
    critical = "critical"
    high = "high"
    medium = "medium"
    low = "low"


class IncidentStatus(str, Enum):
    open = "open"
    investigating = "investigating"
    mitigated = "mitigated"
    resolved = "resolved"


class ConfidenceLevel(str, Enum):
    high = "high"
    medium = "medium"
    low = "low"


class IncidentCreate(BaseModel):
    """Validated payload for submitting a new software incident."""

    title: str = Field(..., min_length=3, max_length=240)
    description: str = Field(..., min_length=10, max_length=10000)
    error_logs: str = Field(default="", max_length=50000)
    stack_trace: str = Field(default="", max_length=50000)
    severity: SeverityLevel = Field(default=SeverityLevel.high)
    service_name: str = Field(..., min_length=1, max_length=120)
    timestamp: Optional[datetime] = Field(
        default=None,
        description="ISO-8601 incident timestamp; defaults to current UTC time if omitted.",
    )
    model: Optional[str] = Field(
        default=None,
        description="Optional Groq model override (e.g., openai/gpt-oss-120b or qwen/qwen3-32b).",
    )

    @field_validator("title", "description", "service_name")
    @classmethod
    def strip_required_text(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field cannot be empty or whitespace only.")
        return cleaned

    @field_validator("error_logs", "stack_trace", mode="before")
    @classmethod
    def normalize_optional_text(cls, value: Optional[str]) -> str:
        return (value or "").strip()

    def resolved_timestamp_iso(self) -> str:
        ts = self.timestamp or datetime.now(timezone.utc)
        if ts.tzinfo is None:
            ts = ts.replace(tzinfo=timezone.utc)
        return ts.isoformat().replace("+00:00", "Z")


class RootCauseHypothesis(BaseModel):
    cause: str
    likelihood: ConfidenceLevel = ConfidenceLevel.medium
    evidence: str
    uncertainty_note: str = ""


class RecommendedStep(BaseModel):
    step_number: int = Field(..., ge=1)
    action: str
    rationale: str
    validation_check: str
    risk_level: str = "safe_manual_check"
    requires_human_approval: bool = True


class AIAnalysis(BaseModel):
    """Structured analysis produced by Groq using current incident + Hindsight context."""

    model_used: str
    summary: str
    technical_findings: List[str] = Field(default_factory=list)
    possible_root_causes: List[RootCauseHypothesis] = Field(default_factory=list)
    recommended_solutions: List[RecommendedStep] = Field(default_factory=list)
    historical_comparison: str
    confidence: ConfidenceLevel
    confidence_score: float = Field(..., ge=0.0, le=1.0)
    uncertainty_disclaimer: str
    safety_notice: str = (
        "Recommendations require engineering validation. Never execute automated production fixes without verification."
    )


class SimilarIncidentMatch(BaseModel):
    """Historical incident or memory unit retrieved from Hindsight."""

    memory_id: str
    document_id: Optional[str] = None
    incident_id: Optional[str] = None
    title: Optional[str] = None
    service_name: Optional[str] = None
    severity: Optional[str] = None
    status: Optional[str] = None
    memory_type: Optional[str] = None
    memory_text: str
    similarity_score: Optional[float] = None
    semantic_score: Optional[float] = None
    keyword_score: Optional[float] = None
    reranker_score: Optional[float] = None
    occurred_at: Optional[str] = None
    previous_root_cause: Optional[str] = None
    previous_resolution: Optional[str] = None
    verified_outcome: Optional[str] = None
    tags: List[str] = Field(default_factory=list)


class FeedbackCreate(BaseModel):
    """Developer feedback on whether a suggested solution resolved the incident."""

    worked: bool
    actual_root_cause: str = Field(..., min_length=3, max_length=4000)
    resolution_steps: str = Field(..., min_length=3, max_length=8000)
    post_mortem_notes: str = Field(default="", max_length=8000)
    resolved_by: str = Field(default="engineer", min_length=1, max_length=120)

    @field_validator("actual_root_cause", "resolution_steps", "resolved_by")
    @classmethod
    def strip_text(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field cannot be empty.")
        return cleaned


class FeedbackEntry(BaseModel):
    feedback_id: str
    incident_id: str
    worked: bool
    actual_root_cause: str
    resolution_steps: str
    post_mortem_notes: str = ""
    resolved_by: str = "engineer"
    submitted_at: str


class MemoryPersistenceStatus(BaseModel):
    """Explicit confirmation of whether Hindsight persisted the memory."""

    saved: bool
    bank_id: str
    document_id: Optional[str] = None
    items_count: int = 0
    operation_id: Optional[str] = None
    error: Optional[str] = None


class IncidentSummary(BaseModel):
    incident_id: str
    document_id: str
    title: str
    service_name: str
    severity: SeverityLevel
    status: IncidentStatus
    occurred_at: str
    created_at: str = ""
    updated_at: str = ""
    memory_unit_count: int = 0
    verified_worked: Optional[bool] = None
    summary_preview: str = ""
    tags: List[str] = Field(default_factory=list)


class IncidentDetail(BaseModel):
    incident_id: str
    document_id: str
    title: str
    description: str
    error_logs: str = ""
    stack_trace: str = ""
    severity: SeverityLevel
    service_name: str
    status: IncidentStatus
    occurred_at: str
    created_at: str = ""
    updated_at: str = ""
    memory_unit_count: int = 0
    ai_analysis: Optional[AIAnalysis] = None
    similar_incidents: List[SimilarIncidentMatch] = Field(default_factory=list)
    feedback_history: List[FeedbackEntry] = Field(default_factory=list)
    verified_root_cause: Optional[str] = None
    verified_resolution: Optional[str] = None
    tags: List[str] = Field(default_factory=list)


class IncidentAnalysisResponse(BaseModel):
    """Full response returned after submitting and analyzing a new incident."""

    incident: IncidentDetail
    memory_recall_status: str
    memory_recall_count: int
    memory_persistence: MemoryPersistenceStatus


class FeedbackResponse(BaseModel):
    feedback: FeedbackEntry
    incident: IncidentDetail
    feedback_memory_persistence: MemoryPersistenceStatus
    incident_memory_persistence: MemoryPersistenceStatus


class MemoryUnitSummary(BaseModel):
    id: str
    text: str
    type: Optional[str] = None
    context: Optional[str] = None
    document_id: Optional[str] = None
    occurred_start: Optional[str] = None
    mentioned_at: Optional[str] = None
    tags: List[str] = Field(default_factory=list)
    entities: List[str] = Field(default_factory=list)


class EntitySummary(BaseModel):
    id: Optional[str] = None
    name: str
    type: Optional[str] = None
    mention_count: Optional[int] = None
    raw: Dict[str, Any] = Field(default_factory=dict)


class MemoryInsightsResponse(BaseModel):
    bank_id: str
    hindsight_connected: bool
    hindsight_error: Optional[str] = None
    stats: Dict[str, Any] = Field(default_factory=dict)
    memories: List[MemoryUnitSummary] = Field(default_factory=list)
    total_memories: int = 0
    entities: List[EntitySummary] = Field(default_factory=list)
    tags: List[str] = Field(default_factory=list)
    documents_count: int = 0


class ReflectRequestPayload(BaseModel):
    query: str = Field(..., min_length=3, max_length=2000)
    budget: str = Field(default="mid", pattern="^(low|mid|high)$")


class ReflectFactItem(BaseModel):
    id: Optional[str] = None
    text: str
    type: Optional[str] = None
    context: Optional[str] = None


class ReflectResponsePayload(BaseModel):
    query: str
    answer: str
    based_on: List[ReflectFactItem] = Field(default_factory=list)


class HealthStatusResponse(BaseModel):
    status: str
    app_env: str
    hindsight_connected: bool
    hindsight_base_url: str
    hindsight_bank_id: str
    hindsight_version: Optional[str] = None
    hindsight_error: Optional[str] = None
    groq_configured: bool
    groq_model: str
    groq_fallback_model: str
    available_models: List[str]
    missing_configuration: List[str] = Field(default_factory=list)
