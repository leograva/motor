"""Health check endpoints."""
import os
from fastapi import APIRouter
from pydantic import BaseModel
from src.core.config import get_settings

router = APIRouter(tags=["Health"])
settings = get_settings()


class HealthResponse(BaseModel):
    status: str
    app: str
    environment: str
    model_available: bool


@router.get("/health", response_model=HealthResponse, summary="Health Check")
async def health_check() -> HealthResponse:
    """Verifica se a API está operacional e se o modelo ML está disponível."""
    return HealthResponse(
        status="ok",
        app=settings.app_name,
        environment=settings.app_env,
        model_available=os.path.exists(settings.model_path),
    )
