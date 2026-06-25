from pydantic import BaseModel, Field
from typing import Optional, Dict, Any
from enum import Enum
import uuid
from datetime import datetime


class DecisionEnum(str, Enum):
    approved = "approved"
    rejected = "rejected"
    manual_review = "manual_review"


class RuleDetail(BaseModel):
    rule_name: str
    passed: bool
    reason: str


class RulesEngineResult(BaseModel):
    passed: bool
    details: list[RuleDetail]


class MLResult(BaseModel):
    score: float = Field(..., ge=0.0, le=1.0, description="Probabilidade de aprovação (0-1)")
    approved: bool
    explanation: Dict[str, float] = Field(
        default_factory=dict,
        description="SHAP values por feature (explicabilidade)"
    )


class ApprovalResponse(BaseModel):
    change_id: uuid.UUID
    status: DecisionEnum
    rules_engine: RulesEngineResult
    ml: Optional[MLResult] = None
    rejection_reason: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class ChangeRequestListItem(BaseModel):
    change_id: uuid.UUID
    title: str
    service_name: str
    environment: str
    status: str
    ml_score: Optional[float]
    created_at: datetime

    model_config = {"from_attributes": True}
