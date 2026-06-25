"""Rotas de aprovação de change requests."""
import uuid
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from src.api.schemas.request import ChangeRequestInput
from src.api.schemas.response import ApprovalResponse, ChangeRequestListItem
from src.api.dependencies import get_approval_service
from src.services.approval_service import ApprovalService
from src.repositories.change_repository import ChangeRepository
from src.database.database import get_db
from src.database.models import ChangeStatus
from src.models.request import ChangeRequestDomain
from src.core.exceptions import ChangeRequestNotFound
import structlog

logger = structlog.get_logger(__name__)

router = APIRouter(prefix="/changes", tags=["Change Requests"])


def _map_input_to_domain(payload: ChangeRequestInput) -> ChangeRequestDomain:
    return ChangeRequestDomain(
        title=payload.title,
        description=payload.description or "",
        change_type=payload.change_type.value,
        environment=payload.environment.value,
        requester=payload.requester,
        service_name=payload.service_name,
        has_tests=payload.has_tests,
        has_rollback_plan=payload.has_rollback_plan,
        recent_incidents=payload.recent_incidents,
        deployment_frequency=payload.deployment_frequency,
        last_failure_days=payload.last_failure_days,
        scheduled_at=payload.scheduled_at,
    )


@router.post(
    "/evaluate",
    response_model=ApprovalResponse,
    status_code=200,
    summary="Avaliar Change Request",
    description=(
        "Avalia automaticamente uma change request usando Rules Engine + ML.\n\n"
        "**Fluxo de decisão:**\n"
        "1. Rules Engine — hard rules (bloqueio imediato se falhar)\n"
        "2. ML Predictor — score probabilístico com explicabilidade SHAP\n"
        "3. Decisão final: `approved`, `rejected` ou `manual_review`"
    ),
)
async def evaluate_change(
    payload: ChangeRequestInput,
    service: ApprovalService = Depends(get_approval_service),
) -> ApprovalResponse:
    domain = _map_input_to_domain(payload)
    return await service.evaluate(domain)


@router.get(
    "/",
    response_model=list[ChangeRequestListItem],
    summary="Listar Change Requests",
)
async def list_changes(
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    status: Optional[ChangeStatus] = Query(None),
    db: AsyncSession = Depends(get_db),
) -> list[ChangeRequestListItem]:
    repo = ChangeRepository(db)
    records = await repo.list_all(limit=limit, offset=offset, status=status)
    return [
        ChangeRequestListItem(
            change_id=r.id,
            title=r.title,
            service_name=r.service_name,
            environment=r.environment,
            status=r.status.value,
            ml_score=r.ml_score,
            created_at=r.created_at,
        )
        for r in records
    ]


@router.get(
    "/{change_id}",
    response_model=ApprovalResponse,
    summary="Buscar Change Request por ID",
)
async def get_change(
    change_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
) -> ApprovalResponse:
    from src.api.schemas.response import RulesEngineResult, RuleDetail, MLResult
    repo = ChangeRepository(db)
    record = await repo.get_by_id(change_id)
    if not record:
        raise ChangeRequestNotFound(str(change_id))

    rules_details = [
        RuleDetail(**d) for d in (record.rules_details or [])
    ]
    rules = RulesEngineResult(passed=record.rules_passed or False, details=rules_details)

    ml = None
    if record.ml_score is not None:
        ml = MLResult(
            score=record.ml_score,
            approved=record.ml_approved or False,
            explanation=record.ml_explanation or {},
        )

    return ApprovalResponse(
        change_id=record.id,
        status=record.status.value,
        rules_engine=rules,
        ml=ml,
        rejection_reason=record.rejection_reason,
        created_at=record.created_at,
    )
