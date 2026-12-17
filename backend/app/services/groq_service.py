"""Groq LLM integration for structured DevOps incident analysis."""

from __future__ import annotations

import json
import logging
import re
from typing import Any, List, Optional

from groq import AsyncGroq

from app.config import RECOMMENDED_GROQ_MODELS, Settings
from app.models.incident import (
    AIAnalysis,
    ConfidenceLevel,
    IncidentCreate,
    RecommendedStep,
    RootCauseHypothesis,
    SimilarIncidentMatch,
)

logger = logging.getLogger(__name__)


class GroqConfigError(RuntimeError):
    """Raised when GROQ_API_KEY is missing or unconfigured."""


class GroqAnalysisError(RuntimeError):
    """Raised when Groq fails to produce a valid incident analysis."""


SYSTEM_PROMPT = """You are IncidentMind AI, a senior Site Reliability Engineer and AI Incident Response Specialist.

Your job is to analyze software incidents using:
1. The current incident's title, description, severity, service name, error logs, and stack trace.
2. Historical incident memories retrieved from Hindsight persistent memory (including past root causes, resolutions, and whether past fixes worked or failed).

Strict engineering integrity rules:
- Base your analysis strictly on the provided incident telemetry and retrieved historical memories.
- If retrieved historical memories match the current symptoms, explicitly explain the similarities, reference the previous root cause and resolution, and note whether the prior resolution was verified as working or failed.
- If NO relevant historical memories were found, state that honestly and analyze from technical evidence alone.
- NEVER claim any solution is guaranteed to work. Express uncertainty and confidence honestly.
- NEVER instruct or imply automated execution of production changes; frame every recommendation as a safe, engineer-verified troubleshooting and validation step.
- Respond ONLY with a valid JSON object matching the exact schema requested. Do not wrap in markdown or include extra commentary."""


class GroqService:
    """Client wrapper for Groq LLM structured incident analysis."""

    def __init__(self, settings: Settings, client: Optional[AsyncGroq] = None) -> None:
        self.settings = settings
        self._client = client

    def _get_client(self) -> AsyncGroq:
        if self._client is not None:
            return self._client
        if not self.settings.is_groq_configured:
            raise GroqConfigError(
                "GROQ_API_KEY is not configured. Set a valid Groq API key in .env to enable AI incident analysis."
            )
        self._client = AsyncGroq(
            api_key=self.settings.groq_api_key,
            timeout=self.settings.groq_timeout_seconds,
        )
        return self._client

    @staticmethod
    def _format_memory_context(similar_incidents: List[SimilarIncidentMatch], recall_status: str) -> str:
        if not similar_incidents:
            return f"HINDSIGHT MEMORY RETRIEVAL STATUS: {recall_status}\nNo relevant historical incidents were found in Hindsight memory."

        lines = [f"HINDSIGHT MEMORY RETRIEVAL STATUS: {recall_status} ({len(similar_incidents)} memory matches found)"]
        for idx, match in enumerate(similar_incidents, start=1):
            score_str = f"{match.similarity_score:.3f}" if match.similarity_score is not None else "N/A"
            lines.append(
                f"\n[Historical Match #{idx}]\n"
                f"- Incident ID: {match.incident_id or 'Memory Unit'}\n"
                f"- Title: {match.title or 'N/A'}\n"
                f"- Service: {match.service_name or 'N/A'} | Severity: {match.severity or 'N/A'} | Status: {match.status or 'N/A'}\n"
                f"- Similarity Score: {score_str} | Memory Type: {match.memory_type or 'N/A'}\n"
                f"- Verified Outcome: {match.verified_outcome or 'unverified'}\n"
                f"- Previous Root Cause: {match.previous_root_cause or 'Not recorded'}\n"
                f"- Previous Resolution: {match.previous_resolution or 'Not recorded'}\n"
                f"- Recalled Memory Fact: {match.memory_text}"
            )
        return "\n".join(lines)

    def _build_user_prompt(
        self,
        incident: IncidentCreate,
        similar_incidents: List[SimilarIncidentMatch],
        recall_status: str,
    ) -> str:
        memory_context = self._format_memory_context(similar_incidents, recall_status)
        return f"""Analyze the following incident and return a single JSON object.

CURRENT INCIDENT:
- Title: {incident.title}
- Service Name: {incident.service_name}
- Severity: {incident.severity.value}
- Timestamp: {incident.resolved_timestamp_iso()}
- Description:
{incident.description}

- Error Logs:
{incident.error_logs or 'None provided'}

- Stack Trace:
{incident.stack_trace or 'None provided'}

{memory_context}

REQUIRED JSON SCHEMA:
{{
  "summary": "Clear, plain-English explanation of what is failing and the blast radius.",
  "technical_findings": ["Key signal, error code, failing module, or bottleneck extracted from logs/traces"],
  "possible_root_causes": [
    {{
      "cause": "Specific technical root cause hypothesis",
      "likelihood": "high | medium | low",
      "evidence": "Specific evidence from logs, stack trace, or historical memory",
      "uncertainty_note": "What still needs verification to confirm this cause"
    }}
  ],
  "recommended_solutions": [
    {{
      "step_number": 1,
      "action": "Actionable troubleshooting or remediation step for engineers",
      "rationale": "Why this step helps, referencing historical resolution if relevant",
      "validation_check": "How to verify safely before/after applying (e.g. staging validation, metrics check)",
      "risk_level": "safe_diagnostic | staged_config_change | service_restart_after_validation"
    }}
  ],
  "historical_comparison": "Honest comparison with Hindsight historical matches, or explicit statement if no prior matches applied.",
  "confidence": "high | medium | low",
  "confidence_score": 0.0,
  "uncertainty_disclaimer": "Honest statement of assumptions, gaps, and why recommendations are not guaranteed."
}}"""

    @staticmethod
    def _parse_json_response(raw_text: str) -> Dict[str, Any]:
        cleaned = raw_text.strip()
        # Strip reasoning blocks (e.g., Qwen3 <think>...</think>) if emitted
        cleaned = re.sub(r"<think>.*?</think>", "", cleaned, flags=re.DOTALL).strip()
        # Strip markdown fences if present
        if cleaned.startswith("```"):
            cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
            cleaned = re.sub(r"\s*```$", "", cleaned)
        try:
            return json.loads(cleaned)
        except json.JSONDecodeError:
            match = re.search(r"\{.*\}", cleaned, flags=re.DOTALL)
            if not match:
                raise
            return json.loads(match.group(0))

    @staticmethod
    def _coerce_analysis(payload: Dict[str, Any], model_used: str) -> AIAnalysis:
        confidence_raw = str(payload.get("confidence", "medium")).lower()
        confidence = (
            ConfidenceLevel(confidence_raw)
            if confidence_raw in ConfidenceLevel._value2member_map_
            else ConfidenceLevel.medium
        )
        try:
            score = float(payload.get("confidence_score", 0.6))
        except (TypeError, ValueError):
            score = 0.6
        score = max(0.0, min(1.0, score))

        root_causes: List[RootCauseHypothesis] = []
        for rc in payload.get("possible_root_causes") or []:
            if not isinstance(rc, dict):
                continue
            lik_raw = str(rc.get("likelihood", "medium")).lower()
            lik = (
                ConfidenceLevel(lik_raw)
                if lik_raw in ConfidenceLevel._value2member_map_
                else ConfidenceLevel.medium
            )
            root_causes.append(
                RootCauseHypothesis(
                    cause=str(rc.get("cause", "Unspecified root cause")),
                    likelihood=lik,
                    evidence=str(rc.get("evidence", "Observed in incident report")),
                    uncertainty_note=str(rc.get("uncertainty_note", "")),
                )
            )

        steps: List[RecommendedStep] = []
        for idx, step in enumerate(payload.get("recommended_solutions") or [], start=1):
            if not isinstance(step, dict):
                continue
            steps.append(
                RecommendedStep(
                    step_number=int(step.get("step_number") or idx),
                    action=str(step.get("action", "")),
                    rationale=str(step.get("rationale", "")),
                    validation_check=str(step.get("validation_check", "Verify metrics and error rate after change.")),
                    risk_level=str(step.get("risk_level", "safe_manual_check")),
                    requires_human_approval=True,
                )
            )

        findings = [str(item) for item in (payload.get("technical_findings") or []) if item]

        return AIAnalysis(
            model_used=model_used,
            summary=str(payload.get("summary", "Analysis completed.")),
            technical_findings=findings,
            possible_root_causes=root_causes,
            recommended_solutions=steps,
            historical_comparison=str(
                payload.get(
                    "historical_comparison",
                    "No prior matching incidents were confirmed in Hindsight memory.",
                )
            ),
            confidence=confidence,
            confidence_score=score,
            uncertainty_disclaimer=str(
                payload.get(
                    "uncertainty_disclaimer",
                    "Past resolutions and AI hypotheses are advisory only and require engineer verification before production rollout.",
                )
            ),
        )

    async def analyze_incident(
        self,
        incident: IncidentCreate,
        similar_incidents: List[SimilarIncidentMatch],
        recall_status: str,
    ) -> AIAnalysis:
        """Call Groq API to analyze the incident with Hindsight historical context."""
        client = self._get_client()
        requested_model = (incident.model or self.settings.groq_model).strip()
        candidate_models = [requested_model]
        if (
            self.settings.groq_fallback_model
            and self.settings.groq_fallback_model not in candidate_models
        ):
            candidate_models.append(self.settings.groq_fallback_model)
        for rec in RECOMMENDED_GROQ_MODELS:
            if rec not in candidate_models:
                candidate_models.append(rec)

        user_prompt = self._build_user_prompt(incident, similar_incidents, recall_status)
        last_error: Optional[Exception] = None

        for model_name in candidate_models[:2]:
            try:
                completion = await client.chat.completions.create(
                    model=model_name,
                    messages=[
                        {"role": "system", "content": SYSTEM_PROMPT},
                        {"role": "user", "content": user_prompt},
                    ],
                    temperature=0.2,
                    max_tokens=2048,
                    response_format={"type": "json_object"},
                )
                content = completion.choices[0].message.content or ""
                parsed = self._parse_json_response(content)
                return self._coerce_analysis(parsed, model_used=model_name)
            except Exception as exc:
                logger.warning("Groq analysis failed with model '%s': %s", model_name, exc)
                last_error = exc

        raise GroqAnalysisError(f"Groq LLM analysis failed: {last_error}") from last_error
