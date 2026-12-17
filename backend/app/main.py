"""FastAPI application entrypoint for IncidentMind AI."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import Settings, get_settings
from app.routers import health, incidents, memory
from app.services.groq_service import GroqService
from app.services.hindsight_service import HindsightService
from app.services.incident_agent import IncidentAgent


def configure_logging(level_name: str) -> None:
    level = getattr(logging, level_name.upper(), logging.INFO)
    logging.basicConfig(
        level=level,
        format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    )


def create_app(
    custom_settings: Settings | None = None,
    hindsight_client=None,
    groq_client=None,
) -> FastAPI:
    settings = custom_settings or get_settings()
    configure_logging(settings.log_level)
    logger = logging.getLogger("incidentmind")

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        hindsight_service = HindsightService(settings, client=hindsight_client)
        groq_service = GroqService(settings, client=groq_client)
        incident_agent = IncidentAgent(hindsight_service, groq_service)

        app.state.settings = settings
        app.state.hindsight_service = hindsight_service
        app.state.groq_service = groq_service
        app.state.incident_agent = incident_agent

        bank_ready = await hindsight_service.ensure_bank()
        if bank_ready:
            logger.info(
                "Connected to Hindsight at %s (bank_id=%s)",
                settings.hindsight_base_url,
                settings.hindsight_bank_id,
            )
        else:
            logger.warning(
                "Hindsight is not reachable at %s yet; check HINDSIGHT_BASE_URL / HINDSIGHT_API_KEY.",
                settings.hindsight_base_url,
            )

        if not settings.is_groq_configured:
            logger.warning("GROQ_API_KEY is missing or placeholder; configure .env before analyzing incidents.")

        try:
            yield
        finally:
            await hindsight_service.close()

    app = FastAPI(
        title="IncidentMind AI",
        description="AI-Powered Incident Response Agent using Hindsight persistent memory and Groq LLM.",
        version="1.0.0",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list or ["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(health.router)
    app.include_router(incidents.router)
    app.include_router(memory.router)

    @app.get("/", tags=["Root"])
    async def root():
        return {
            "name": "IncidentMind AI",
            "status": "running",
            "docs": "/docs",
            "health": "/api/health",
        }

    return app


app = create_app()
