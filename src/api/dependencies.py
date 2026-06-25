"""Injeção de dependências FastAPI."""
from functools import lru_cache
from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession
from src.database.database import get_db
from src.rules.engine import RulesEngine
from src.ml.predictor import MLPredictor
from src.services.approval_service import ApprovalService


@lru_cache
def get_rules_engine() -> RulesEngine:
    return RulesEngine()


@lru_cache
def get_ml_predictor() -> MLPredictor:
    return MLPredictor()


async def get_approval_service(
    db: AsyncSession = Depends(get_db),
    rules_engine: RulesEngine = Depends(get_rules_engine),
    predictor: MLPredictor = Depends(get_ml_predictor),
) -> ApprovalService:
    return ApprovalService(db=db, rules_engine=rules_engine, predictor=predictor)
