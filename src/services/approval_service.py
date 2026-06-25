"""
Serviço de aprovação — orquestra Rules Engine + ML Predictor.
Implementa a lógica de decisão em três camadas:
  1. Rules Engine (hard rules — bloqueio imediato se falhar)
  2. ML Predictor (score probabilístico com explicabilidade)
  3. Decisão final consolidada
"""
import uuid
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from src.models.request import ChangeRequestDomain
from src.rules.engine import RulesEngine
from src.ml.predictor import MLPredictor
from src.repositories.change_repository import ChangeRepository
from src.database.models import ChangeStatus, ChangeType
from src.api.schemas.response import (
    ApprovalResponse,
    DecisionEnum,
    RuleDetail,
    RulesEngineResult,
    MLResult,
)
from src.core.exceptions import ModelNotLoadedError
import structlog

logger = structlog.get_logger(__name__)

# Se o score de ML estiver abaixo desse valor, vai para revisão manual
MANUAL_REVIEW_THRESHOLD = 0.40


class ApprovalService:
    def __init__(
        self,
        db: AsyncSession,
        rules_engine: RulesEngine | None = None,
        predictor: MLPredictor | None = None,
    ):
        self._db = db
        self._rules_engine = rules_engine or RulesEngine()
        self._predictor = predictor or MLPredictor()
        self._repo = ChangeRepository(db)

    async def evaluate(self, change: ChangeRequestDomain) -> ApprovalResponse:
        logger.info(
            "evaluation_started",
            service=change.service_name,
            environment=change.environment,
            change_type=change.change_type,
        )

        # --- 1. Rules Engine ---
        engine_result = self._rules_engine.evaluate(change)
        rules_details = [
            RuleDetail(rule_name=r.rule_name, passed=r.passed, reason=r.reason)
            for r in engine_result.details
        ]
        rules_response = RulesEngineResult(passed=engine_result.passed, details=rules_details)

        # Falha em regra hard = rejeição imediata
        if not engine_result.passed:
            failed = next(r for r in engine_result.details if not r.passed)
            rejection = f"[{failed.rule_name}] {failed.reason}"

            record = await self._repo.create(
                self._build_record(change, ChangeStatus.rejected, rules_response, None, rejection)
            )
            logger.warning("change_rejected_by_rules", reason=rejection)
            return ApprovalResponse(
                change_id=record.id,
                status=DecisionEnum.rejected,
                rules_engine=rules_response,
                ml=None,
                rejection_reason=rejection,
                created_at=record.created_at,
            )

        # --- 2. ML Predictor ---
        ml_response: MLResult | None = None
        final_status = DecisionEnum.approved

        try:
            prediction = self._predictor.predict(change)
            ml_response = MLResult(
                score=prediction.score,
                approved=prediction.approved,
                explanation=prediction.explanation,
            )

            if prediction.score < MANUAL_REVIEW_THRESHOLD:
                final_status = DecisionEnum.manual_review
            elif prediction.approved:
                final_status = DecisionEnum.approved
            else:
                final_status = DecisionEnum.manual_review

        except ModelNotLoadedError:
            # Modelo não disponível → aprovação manual
            logger.warning("ml_model_unavailable_fallback_manual_review")
            final_status = DecisionEnum.manual_review

        # --- 3. Persistência ---
        db_status = ChangeStatus[final_status.value]
        record = await self._repo.create(
            self._build_record(change, db_status, rules_response, ml_response, None)
        )

        logger.info("evaluation_completed", change_id=str(record.id), status=final_status)

        return ApprovalResponse(
            change_id=record.id,
            status=final_status,
            rules_engine=rules_response,
            ml=ml_response,
            rejection_reason=None,
            created_at=record.created_at,
        )

    def _build_record(
        self,
        change: ChangeRequestDomain,
        status: ChangeStatus,
        rules: RulesEngineResult,
        ml: MLResult | None,
        rejection_reason: str | None,
    ) -> dict:
        return {
            "title": change.title,
            "description": change.description,
            "change_type": ChangeType[change.change_type],
            "environment": change.environment,
            "requester": change.requester,
            "service_name": change.service_name,
            "rules_passed": rules.passed,
            "rules_details": [r.model_dump() for r in rules.details],
            "ml_score": ml.score if ml else None,
            "ml_approved": ml.approved if ml else None,
            "ml_explanation": ml.explanation if ml else None,
            "status": status,
            "rejection_reason": rejection_reason,
        }
