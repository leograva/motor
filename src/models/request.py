"""Domain model (dataclass) — independente de ORM e Pydantic."""
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


@dataclass
class ChangeRequestDomain:
    """Representa uma change request no domínio da aplicação."""

    title: str
    change_type: str          # deploy | rollback | config | infra | hotfix
    environment: str          # production | staging | development
    requester: str
    service_name: str
    description: str = ""

    # Contexto técnico
    has_tests: bool = False
    has_rollback_plan: bool = False
    recent_incidents: int = 0
    deployment_frequency: float = 0.0   # deploys por semana
    last_failure_days: int = 999        # dias desde último failure

    # Janela de tempo
    scheduled_at: Optional[datetime] = None
    change_id: Optional[str] = None

    # Feature-engineered (preenchidos pelo FeatureEngineer)
    features: dict = field(default_factory=dict)
