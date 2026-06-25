"""Preditor ML com carregamento automático e explicabilidade SHAP."""
import os
import joblib
import shap
import numpy as np
import structlog
from typing import Optional
from src.ml.feature_engineering import FeatureEngineer, FEATURE_COLUMNS
from src.models.request import ChangeRequestDomain
from src.core.config import get_settings
from src.core.exceptions import ModelNotLoadedError

logger = structlog.get_logger(__name__)

# Threshold de aprovação automática
APPROVAL_THRESHOLD = 0.70


class PredictionResult:
    def __init__(self, score: float, approved: bool, explanation: dict[str, float]):
        self.score = score
        self.approved = approved
        self.explanation = explanation  # {feature_name: shap_value}


class MLPredictor:
    """
    Carrega o modelo automaticamente na primeira chamada (lazy loading).
    Usa SHAP para gerar explicações por feature.
    Preparado para substituição futura por LLM.
    """

    def __init__(self):
        self._model = None
        self._explainer = None
        self._feature_engineer = FeatureEngineer()
        self._settings = get_settings()

    def _load_model(self) -> None:
        model_path = self._settings.model_path
        if not os.path.exists(model_path):
            logger.warning("model_file_not_found", path=model_path)
            raise ModelNotLoadedError(f"Model not found at {model_path}")

        self._model = joblib.load(model_path)
        self._explainer = shap.TreeExplainer(self._model)
        logger.info("model_loaded", path=model_path)

    @property
    def model(self):
        if self._model is None:
            self._load_model()
        return self._model

    def reload(self) -> None:
        """Recarrega o modelo do disco (útil após re-treino)."""
        self._model = None
        self._explainer = None
        _ = self.model  # force load

    def predict(self, change: ChangeRequestDomain) -> PredictionResult:
        _ = self.model  # ensure loaded

        df = self._feature_engineer.to_dataframe(change)
        proba = self._model.predict_proba(df)[0][1]
        approved = proba >= APPROVAL_THRESHOLD

        # SHAP explanation
        shap_values = self._explainer.shap_values(df)
        # Para classificação binária, shap_values pode ser lista [class0, class1]
        if isinstance(shap_values, list):
            values = shap_values[1][0]
        else:
            values = shap_values[0]

        explanation = {
            feature: round(float(values[i]), 4)
            for i, feature in enumerate(FEATURE_COLUMNS)
        }

        logger.info(
            "prediction_result",
            score=round(float(proba), 4),
            approved=approved,
            environment=change.environment,
            service=change.service_name,
        )

        return PredictionResult(
            score=round(float(proba), 4),
            approved=approved,
            explanation=explanation,
        )
