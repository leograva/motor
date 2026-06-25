from fastapi import Request
from fastapi.responses import JSONResponse
import structlog

logger = structlog.get_logger(__name__)


class ChangeRequestNotFound(Exception):
    def __init__(self, change_id: str):
        self.change_id = change_id
        super().__init__(f"ChangeRequest not found: {change_id}")


class ModelNotLoadedError(Exception):
    """Raised when the ML model is not available."""


class RuleViolationError(Exception):
    def __init__(self, rule_name: str, reason: str):
        self.rule_name = rule_name
        self.reason = reason
        super().__init__(f"Rule '{rule_name}' violated: {reason}")


async def change_not_found_handler(
    request: Request, exc: ChangeRequestNotFound
) -> JSONResponse:
    logger.warning("change_request_not_found", change_id=exc.change_id)
    return JSONResponse(status_code=404, content={"detail": str(exc)})


async def model_not_loaded_handler(
    request: Request, exc: ModelNotLoadedError
) -> JSONResponse:
    logger.error("model_not_loaded")
    return JSONResponse(
        status_code=503,
        content={"detail": "ML model is not available. Please train the model first."},
    )


async def generic_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    logger.error("unhandled_exception", error=str(exc), path=request.url.path)
    return JSONResponse(status_code=500, content={"detail": "Internal server error."})
