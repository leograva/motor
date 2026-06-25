"""
Motor de Aprovação Automática de Mudanças
FastAPI + SQLAlchemy + Rules Engine + LightGBM + SHAP
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from src.core.config import get_settings
from src.core.logging import configure_logging
from src.core.exceptions import (
    ChangeRequestNotFound,
    ModelNotLoadedError,
    change_not_found_handler,
    model_not_loaded_handler,
    generic_exception_handler,
)
from src.api.routes.health import router as health_router
from src.api.routes.approve import router as approve_router
from src.api.routes.model import router as model_router

configure_logging()
settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup e shutdown da aplicação."""
    import structlog
    logger = structlog.get_logger(__name__)
    logger.info("app_started", app=settings.app_name, env=settings.app_env)
    yield
    logger.info("app_stopped")


app = FastAPI(
    title="Motor de Aprovação de Mudanças",
    description=(
        "API para avaliação automática de Change Requests usando "
        "Rules Engine plugável + ML (LightGBM) com explicabilidade SHAP.\n\n"
        "**Decisão em 3 camadas:**\n"
        "1. **Rules Engine** — hard rules configuráveis\n"
        "2. **ML Predictor** — score probabilístico\n"
        "3. **Decisão final** — `approved` / `rejected` / `manual_review`"
    ),
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Exception handlers
app.add_exception_handler(ChangeRequestNotFound, change_not_found_handler)
app.add_exception_handler(ModelNotLoadedError, model_not_loaded_handler)
app.add_exception_handler(Exception, generic_exception_handler)

# Routers
app.include_router(health_router)
app.include_router(approve_router, prefix="/api/v1")
app.include_router(model_router, prefix="/api/v1")
