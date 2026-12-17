"""FastAPI dependency providers."""

from fastapi import Request

from app.config import Settings
from app.services.groq_service import GroqService
from app.services.hindsight_service import HindsightService
from app.services.incident_agent import IncidentAgent


def get_app_settings(request: Request) -> Settings:
    return request.app.state.settings


def get_hindsight_service(request: Request) -> HindsightService:
    return request.app.state.hindsight_service


def get_groq_service(request: Request) -> GroqService:
    return request.app.state.groq_service


def get_incident_agent(request: Request) -> IncidentAgent:
    return request.app.state.incident_agent
