from pydantic import BaseModel, Field, field_validator
from datetime import datetime
from typing import Optional
from enum import Enum


class ChangeTypeEnum(str, Enum):
    deploy = "deploy"
    rollback = "rollback"
    config = "config"
    infra = "infra"
    hotfix = "hotfix"


class EnvironmentEnum(str, Enum):
    production = "production"
    staging = "staging"
    development = "development"


class ChangeRequestInput(BaseModel):
    """Payload de entrada para avaliação de uma change request."""

    title: str = Field(..., min_length=3, max_length=255, examples=["Deploy v2.3.1 - Serviço de Pagamentos"])
    description: Optional[str] = Field(None, max_length=2000)
    change_type: ChangeTypeEnum = Field(..., examples=["deploy"])
    environment: EnvironmentEnum = Field(..., examples=["production"])
    requester: str = Field(..., min_length=2, max_length=100, examples=["joao.silva"])
    service_name: str = Field(..., min_length=2, max_length=100, examples=["payment-service"])

    # Contexto técnico (features para o modelo)
    has_tests: bool = Field(False, description="Mudança possui testes automatizados?")
    has_rollback_plan: bool = Field(False, description="Existe plano de rollback documentado?")
    recent_incidents: int = Field(0, ge=0, le=100, description="Incidentes recentes do serviço (últimos 30 dias)")
    deployment_frequency: float = Field(0.0, ge=0.0, description="Frequência de deploys por semana")
    last_failure_days: int = Field(999, ge=0, description="Dias desde o último failure em produção")
    scheduled_at: Optional[datetime] = Field(None, description="Data/hora agendada para a mudança")

    @field_validator("scheduled_at", mode="before")
    @classmethod
    def validate_scheduled_at(cls, v):
        if v is not None and isinstance(v, str):
            return datetime.fromisoformat(v)
        return v
