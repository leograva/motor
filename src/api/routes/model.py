"""Rotas de gerenciamento do modelo ML."""
from fastapi import APIRouter, Depends
from pydantic import BaseModel
from src.api.dependencies import get_ml_predictor
from src.ml.predictor import MLPredictor
import structlog

logger = structlog.get_logger(__name__)

router = APIRouter(prefix="/model", tags=["ML Model"])


class ReloadResponse(BaseModel):
    status: str
    message: str


@router.post(
    "/reload",
    response_model=ReloadResponse,
    summary="Recarregar Modelo ML",
    description="Recarrega o modelo do disco sem reiniciar a API. Útil após re-treinamento.",
)
async def reload_model(predictor: MLPredictor = Depends(get_ml_predictor)) -> ReloadResponse:
    predictor.reload()
    logger.info("model_reloaded_via_api")
    return ReloadResponse(status="ok", message="Modelo recarregado com sucesso")
