"""Testes de integração da API de aprovação."""
import pytest
from unittest.mock import MagicMock, patch


BASE_PAYLOAD = {
    "title": "Deploy v2.3.1 payment-service",
    "description": "Atualiza lógica de cobrança",
    "change_type": "deploy",
    "environment": "staging",
    "requester": "joao.silva",
    "service_name": "payment-service",
    "has_tests": True,
    "has_rollback_plan": True,
    "recent_incidents": 0,
    "deployment_frequency": 5.0,
    "last_failure_days": 60,
    "scheduled_at": "2026-06-24T10:00:00",
}


@pytest.mark.asyncio
async def test_evaluate_staging_approved(client):
    """Staging com testes/rollback deve ser aprovado (rules passam, ML em mock)."""
    with patch("src.ml.predictor.MLPredictor.predict") as mock_pred:
        pred = MagicMock()
        pred.score = 0.85
        pred.approved = True
        pred.explanation = {"has_tests": 0.3}
        mock_pred.return_value = pred

        response = await client.post("/api/v1/changes/evaluate", json=BASE_PAYLOAD)

    assert response.status_code == 200
    data = response.json()
    assert data["status"] in ("approved", "manual_review")
    assert data["rules_engine"]["passed"] is True


@pytest.mark.asyncio
async def test_evaluate_production_rejected_no_tests(client):
    """Deploy em produção sem testes deve ser rejeitado pelo TestingRule."""
    payload = {**BASE_PAYLOAD, "environment": "production", "has_tests": False}

    response = await client.post("/api/v1/changes/evaluate", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "rejected"
    assert data["rules_engine"]["passed"] is False
    assert data["rejection_reason"] is not None


@pytest.mark.asyncio
async def test_evaluate_production_rejected_too_many_incidents(client):
    """Produção com muitos incidentes deve ser rejeitado pelo ProductionRule."""
    payload = {
        **BASE_PAYLOAD,
        "environment": "production",
        "has_tests": True,
        "has_rollback_plan": True,
        "recent_incidents": 10,
    }
    response = await client.post("/api/v1/changes/evaluate", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "rejected"


@pytest.mark.asyncio
async def test_evaluate_returns_change_id(client):
    """Resposta deve conter um UUID de change_id."""
    with patch("src.ml.predictor.MLPredictor.predict") as mock_pred:
        pred = MagicMock()
        pred.score = 0.75
        pred.approved = True
        pred.explanation = {}
        mock_pred.return_value = pred

        response = await client.post("/api/v1/changes/evaluate", json=BASE_PAYLOAD)

    data = response.json()
    assert "change_id" in data
    assert len(data["change_id"]) == 36  # UUID format


@pytest.mark.asyncio
async def test_list_changes_empty(client):
    """Lista de changes vazia no banco de teste."""
    response = await client.get("/api/v1/changes/")
    assert response.status_code == 200
    assert response.json() == []


@pytest.mark.asyncio
async def test_get_change_not_found(client):
    """UUID inexistente deve retornar 404."""
    response = await client.get("/api/v1/changes/00000000-0000-0000-0000-000000000000")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_invalid_payload_returns_422(client):
    """Payload inválido deve retornar 422."""
    response = await client.post("/api/v1/changes/evaluate", json={"title": "x"})
    assert response.status_code == 422
