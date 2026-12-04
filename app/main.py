from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from re import fullmatch
import time
from uuid import UUID, uuid4

from fastapi import Depends, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, PlainTextResponse
import structlog

from app.db.database import Base, Engine, engine
from app.db.models import AlertRow
from app.auth import get_current_user
from app.config import CORS_ORIGINS
from app.logging_config import configure_logging
from app.routes.alerts import router as alerts_router
from app.routes.analytics import router as analytics_router
from app.routes.devices import router as devices_router
from app.routes.health import router as health_router
from app.routes.auth import router as auth_router
from app.services.device_service import DeviceAlreadyExistsError, DeviceNotFoundError

logger = structlog.get_logger(__name__)


def _safe_device_id(request: Request, error: Exception) -> str | None:
    device_id = getattr(error, "device_id", None)
    if device_id is None:
        device_id = request.path_params.get("device_id")
    if device_id is None:
        return None

    try:
        return str(UUID(str(device_id)))
    except (TypeError, ValueError):
        return None


def create_app(database_engine: Engine = engine) -> FastAPI:
    @asynccontextmanager
    async def app_lifespan(_: FastAPI) -> AsyncIterator[None]:
        configure_logging()
        Base.metadata.create_all(bind=database_engine)
        for index in AlertRow.__table__.indexes:
            index.create(bind=database_engine, checkfirst=True)
        yield

    app = FastAPI(title="Device API", version="1.0.0", lifespan=app_lifespan)
    app.add_middleware(
        CORSMiddleware, allow_origins=CORS_ORIGINS,
        allow_methods=["GET", "POST", "PATCH"],
        allow_headers=["Authorization", "Content-Type", "X-Request-ID"],
    )

    @app.middleware("http")
    async def request_id_middleware(request: Request, call_next):
        structlog.contextvars.clear_contextvars()
        started_at = time.perf_counter()
        requested_id = request.headers.get("X-Request-ID", "")
        request_id = (
            requested_id
            if fullmatch(r"[A-Za-z0-9_-]{1,64}", requested_id)
            else uuid4().hex
        )
        structlog.contextvars.bind_contextvars(request_id=request_id)
        request.state.request_id = request_id
        status_code = 500
        try:
            response = await call_next(request)
            status_code = response.status_code
            response.headers["X-Request-ID"] = request_id
            response.headers["X-Content-Type-Options"] = "nosniff"
            response.headers["X-Frame-Options"] = "DENY"
            response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
            return response
        except Exception as error:
            logger.exception(
                "request_unexpected_exception",
                error_type=type(error).__name__,
            )
            raise
        finally:
            try:
                route = request.scope.get("route")
                path = getattr(route, "path", request.scope.get("path", "/"))
                logger.info(
                    "request_completed",
                    request_id=request_id,
                    method=request.method,
                    path=path,
                    status_code=status_code,
                    duration_ms=round((time.perf_counter() - started_at) * 1000, 3),
                )
            finally:
                structlog.contextvars.clear_contextvars()

    @app.exception_handler(DeviceAlreadyExistsError)
    async def device_already_exists_handler(
        request: Request, error: DeviceAlreadyExistsError
    ) -> JSONResponse:
        log_fields = {"error_type": type(error).__name__}
        device_id = _safe_device_id(request, error)
        if device_id is not None:
            log_fields["device_id"] = device_id
        logger.warning("device_already_exists", **log_fields)
        return JSONResponse(
            status_code=409,
            content={"detail": str(error) or "Device already exists."},
        )

    @app.exception_handler(DeviceNotFoundError)
    async def device_not_found_handler(
        request: Request, error: DeviceNotFoundError
    ) -> JSONResponse:
        log_fields = {"error_type": type(error).__name__}
        device_id = _safe_device_id(request, error)
        if device_id is not None:
            log_fields["device_id"] = device_id
        logger.warning("device_not_found", **log_fields)
        return JSONResponse(
            status_code=404,
            content={"detail": str(error) or "Device not found."},
        )

    @app.exception_handler(Exception)
    async def unexpected_error_handler(
        request: Request, _error: Exception
    ) -> PlainTextResponse:
        return PlainTextResponse(
            "Internal Server Error",
            status_code=500,
            headers={
                "X-Request-ID": request.state.request_id,
                "X-Content-Type-Options": "nosniff",
                "X-Frame-Options": "DENY",
                "Referrer-Policy": "strict-origin-when-cross-origin",
            },
        )

    @app.exception_handler(RequestValidationError)
    async def validation_error_handler(request: Request, error: RequestValidationError) -> JSONResponse:
        return JSONResponse(status_code=422, content={"detail": [
            {"type": item["type"], "loc": list(item["loc"]), "msg": item["msg"]}
            for item in error.errors()
        ]})

    app.include_router(auth_router)
    app.include_router(devices_router, dependencies=[Depends(get_current_user)])
    app.include_router(analytics_router, dependencies=[Depends(get_current_user)])
    app.include_router(alerts_router, dependencies=[Depends(get_current_user)])
    app.include_router(health_router)
    return app


app = create_app()
