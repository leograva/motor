"""
Treinamento do modelo de aprovação automática.
Executa standalone: python -m src.ml.trainer
"""
import os
import numpy as np
import pandas as pd
import joblib
import structlog
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report, roc_auc_score
from lightgbm import LGBMClassifier

from src.ml.feature_engineering import FEATURE_COLUMNS
from src.core.config import get_settings
from src.core.logging import configure_logging

configure_logging()
logger = structlog.get_logger(__name__)


def generate_synthetic_data(n_samples: int = 2000) -> pd.DataFrame:
    """
    Gera dados sintéticos para treino inicial.
    Em produção, substitua por dados históricos reais do banco.
    """
    rng = np.random.default_rng(42)

    df = pd.DataFrame({
        "is_production": rng.integers(0, 2, n_samples),
        "is_deploy": rng.integers(0, 2, n_samples),
        "is_rollback": rng.integers(0, 2, n_samples),
        "is_hotfix": rng.integers(0, 2, n_samples),
        "is_config": rng.integers(0, 2, n_samples),
        "is_infra": rng.integers(0, 2, n_samples),
        "has_tests": rng.integers(0, 2, n_samples),
        "has_rollback_plan": rng.integers(0, 2, n_samples),
        "recent_incidents": rng.integers(0, 10, n_samples),
        "deployment_frequency": rng.uniform(0, 20, n_samples),
        "last_failure_days_capped": rng.integers(0, 365, n_samples),
        "is_business_hours": rng.integers(0, 2, n_samples),
        "is_weekend": rng.integers(0, 2, n_samples),
        "hour_of_day": rng.integers(0, 24, n_samples),
        "day_of_week": rng.integers(0, 7, n_samples),
    })

    # Lógica de aprovação baseada em heurísticas
    score = (
        0.3 * df["has_tests"]
        + 0.25 * df["has_rollback_plan"]
        + 0.2 * df["is_business_hours"]
        - 0.15 * (df["recent_incidents"] / 10)
        - 0.15 * df["is_weekend"]
        + 0.1 * (df["last_failure_days_capped"] / 365)
        + rng.normal(0, 0.1, n_samples)
    )

    df["approved"] = (score > 0.3).astype(int)
    return df


def train() -> None:
    settings = get_settings()
    logger.info("training_started")

    df = generate_synthetic_data()
    X = df[FEATURE_COLUMNS]
    y = df["approved"]

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    model = LGBMClassifier(
        n_estimators=200,
        learning_rate=0.05,
        max_depth=6,
        num_leaves=31,
        random_state=42,
        class_weight="balanced",
        verbose=-1,
    )

    model.fit(X_train, y_train)

    y_pred = model.predict(X_test)
    y_proba = model.predict_proba(X_test)[:, 1]

    logger.info(
        "training_metrics",
        roc_auc=round(roc_auc_score(y_test, y_proba), 4),
    )
    print(classification_report(y_test, y_pred, target_names=["rejected", "approved"]))

    os.makedirs(os.path.dirname(settings.model_path), exist_ok=True)
    joblib.dump(model, settings.model_path)
    logger.info("model_saved", path=settings.model_path)


if __name__ == "__main__":
    train()
