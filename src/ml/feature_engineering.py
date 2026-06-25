"""Feature Engineering — transforma o domínio em features para o modelo ML."""
import pandas as pd
from datetime import datetime
from src.models.request import ChangeRequestDomain


FEATURE_COLUMNS = [
    "is_production",
    "is_deploy",
    "is_rollback",
    "is_hotfix",
    "is_config",
    "is_infra",
    "has_tests",
    "has_rollback_plan",
    "recent_incidents",
    "deployment_frequency",
    "last_failure_days_capped",
    "is_business_hours",
    "is_weekend",
    "hour_of_day",
    "day_of_week",
]


class FeatureEngineer:
    """
    Transforma um ChangeRequestDomain num vetor de features numérico.
    Centraliza toda a lógica de feature engineering para consistência
    entre treinamento e inferência.
    """

    def transform(self, change: ChangeRequestDomain) -> dict:
        scheduled = change.scheduled_at or datetime.utcnow()
        hour = scheduled.hour
        day_of_week = scheduled.weekday()

        features = {
            # Tipo de ambiente
            "is_production": int(change.environment == "production"),

            # Tipo de mudança (one-hot)
            "is_deploy": int(change.change_type == "deploy"),
            "is_rollback": int(change.change_type == "rollback"),
            "is_hotfix": int(change.change_type == "hotfix"),
            "is_config": int(change.change_type == "config"),
            "is_infra": int(change.change_type == "infra"),

            # Qualidade da mudança
            "has_tests": int(change.has_tests),
            "has_rollback_plan": int(change.has_rollback_plan),

            # Histórico do serviço
            "recent_incidents": min(change.recent_incidents, 20),       # cap para evitar outliers
            "deployment_frequency": change.deployment_frequency,
            "last_failure_days_capped": min(change.last_failure_days, 365),

            # Contexto temporal
            "is_business_hours": int(8 <= hour < 18),
            "is_weekend": int(day_of_week >= 5),
            "hour_of_day": hour,
            "day_of_week": day_of_week,
        }

        # Salva no objeto de domínio para rastreabilidade
        change.features = features
        return features

    def to_dataframe(self, change: ChangeRequestDomain) -> pd.DataFrame:
        features = self.transform(change)
        return pd.DataFrame([features])[FEATURE_COLUMNS]
