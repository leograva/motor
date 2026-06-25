# Motor de Aprovação de Mudanças

Sistema de avaliação automática de Change Requests usando Rules Engine plugável + ML (LightGBM) com explicabilidade SHAP.

## Stack

| Camada | Tecnologia |
|---|---|
| API | FastAPI + Pydantic v2 |
| ORM | SQLAlchemy 2 (async) |
| Migrations | Alembic |
| Banco | PostgreSQL 16 |
| ML | LightGBM + Scikit-Learn |
| Explicabilidade | SHAP |
| Logs | structlog (JSON) |
| Testes | Pytest + pytest-asyncio |
| Container | Docker + Docker Compose |

## Arquitetura

```
src/
├── api/
│   ├── routes/          # Endpoints FastAPI
│   ├── schemas/         # Pydantic v2 (request/response)
│   └── dependencies.py  # Injeção de dependências
├── core/
│   ├── config.py        # Settings (pydantic-settings)
│   ├── exceptions.py    # Exception handlers
│   └── logging.py       # structlog JSON
├── database/
│   ├── database.py      # Engine + Session async
│   └── models.py        # ORM models
├── ml/
│   ├── feature_engineering.py  # Feature Engineering
│   ├── predictor.py     # Inferência + SHAP
│   └── trainer.py       # Treinamento LightGBM
├── models/
│   └── request.py       # Domain model (dataclass)
├── repositories/
│   └── change_repository.py  # Acesso a dados
├── rules/
│   ├── base.py          # Contrato BaseRule (plugável)
│   ├── engine.py        # Orquestrador
│   ├── production_rule.py
│   ├── testing_rule.py
│   ├── rollback_rule.py
│   └── window_rule.py
└── services/
    └── approval_service.py  # Orquestra Rules + ML
```

## Fluxo de Decisão

```
POST /api/v1/changes/evaluate
        │
        ▼
  Rules Engine (hard rules)
  ├── ProductionRule   — incidentes recentes
  ├── TestingRule      — testes obrigatórios
  ├── RollbackRule     — plano de rollback
  └── WindowRule       — janela de manutenção
        │
  FALHA → status: rejected
  PASSA ↓
        ▼
  ML Predictor (LightGBM)
  ├── Feature Engineering (15 features)
  ├── Score probabilístico (0.0 – 1.0)
  └── Explicabilidade SHAP por feature
        │
  score ≥ 0.70 → approved
  score ≥ 0.40 → manual_review
  score < 0.40 → manual_review
```

## Subindo o projeto

```bash
# 1. Subir banco + API
docker compose up --build

# 2. Aplicar migrations
docker compose exec api alembic upgrade head

# 3. Treinar o modelo inicial
docker compose exec api python -m src.ml.trainer
```

## Rodar localmente (sem Docker)

```bash
pip install -r requirements.txt

# Variáveis de ambiente
cp .env .env.local  # edite as URLs do banco

# Migrations
alembic upgrade head

# Treinar modelo
python -m src.ml.trainer

# API
uvicorn src.main:app --reload
```

## Testes

```bash
pytest
```

## Endpoints

| Método | Rota | Descrição |
|---|---|---|
| GET | `/health` | Health check |
| POST | `/api/v1/changes/evaluate` | Avaliar change request |
| GET | `/api/v1/changes/` | Listar changes |
| GET | `/api/v1/changes/{id}` | Buscar por ID |
| POST | `/api/v1/model/reload` | Recarregar modelo ML |

Swagger disponível em: http://localhost:8000/docs

## Adicionando novas regras

1. Crie `src/rules/minha_regra.py` herdando de `BaseRule`
2. Implemente o método `evaluate(change: ChangeRequestDomain) -> RuleResult`
3. Registre em `src/rules/engine.py` → `_default_rules()`

Pronto — zero alteração no restante do código.
