"""Health and configuration readiness endpoints."""

from fastapi import APIRouter, Depends

from app.config import RECOMMENDED_GROQ_MODELS, Settings
from app.dependencies import get_app_settings, get_hindsight_service
from app.models.incident import HealthStatusResponse
from app.services.hindsight_service import HindsightService

router = APIRouter(prefix="/api", tags=["Health"])


@router.get("/health", response_model=HealthStatusResponse)
async def health_check(
    settings: Settings = Depends(get_app_settings),
    hindsight: HindsightService = Depends(get_hindsight_service),
) -> HealthStatusResponse:
    """Verify real connectivity to Hindsight and configuration readiness for Groq."""
    hindsight_ok, version, hindsight_err = await hindsight.check_health()
    groq_ok = settings.is_groq_configured

    missing: list[str] = []
    if not groq_ok:
        missing.append("GROQ_API_KEY is missing or still set to placeholder value in .env")
    if not hindsight_ok:
        missing.append(
            f"Hindsight server is unreachable at {settings.hindsight_base_url} ({hindsight_err or 'connection failed'})"
        )

    status = "healthy" if (hindsight_ok and groq_ok) else "degraded"
    models = list(dict.fromkeys([settings.groq_model, settings.groq_fallback_model, *RECOMMENDED_GROQ_MODELS]))

    return HealthStatusResponse(
        status=status,
        app_env=settings.app_env,
        hindsight_connected=hindsight_ok,
        hindsight_base_url=settings.hindsight_base_url,
        hindsight_bank_id=settings.hindsight_bank_id,
        hindsight_version=version,
        hindsight_error=hindsight_err,
        groq_configured=groq_ok,
        groq_model=settings.groq_model,
        groq_fallback_model=settings.groq_fallback_model,
        available_models=models,
        missing_configuration=missing,
    )
