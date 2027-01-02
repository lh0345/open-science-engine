import os
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy import Engine
from sqlalchemy.orm import sessionmaker
from starlette.exceptions import HTTPException as StarletteHTTPException

from open_science_api.crossref import CrossrefClient
from open_science_api.database import build_engine
from open_science_api.routers.health import router as health_router
from open_science_api.routers.investigations import router as investigations_router


def _write_access_from_environment() -> bool:
    return os.getenv("ALLOW_UNAUTHENTICATED_WRITES", "false").strip().lower() == "true"


def create_app(
    *,
    engine: Engine | None = None,
    database_url: str | None = None,
    allow_unauthenticated_writes: bool | None = None,
    crossref_client: Any | None = None,
) -> FastAPI:
    resolved_url = database_url or os.getenv(
        "DATABASE_URL", "sqlite:///./open_science.db"
    )
    resolved_engine = engine or build_engine(resolved_url)
    session_factory = sessionmaker(
        bind=resolved_engine,
        autoflush=False,
        expire_on_commit=False,
    )

    application = FastAPI(
        title="Open Science Engine API",
        version="0.1.0",
        description=(
            "Evidence-first scientific investigations. Source metadata is not "
            "an evidence assessment, and an unassessed claim is never presented "
            "as supported or contradicted."
        ),
    )
    application.state.engine = resolved_engine
    application.state.session_factory = session_factory
    application.state.allow_unauthenticated_writes = (
        _write_access_from_environment()
        if allow_unauthenticated_writes is None
        else allow_unauthenticated_writes
    )
    application.state.crossref_client = crossref_client or CrossrefClient()

    @application.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        errors = [
            {
                "field": ".".join(str(part) for part in error["loc"]),
                "message": error["msg"],
            }
            for error in exc.errors()
        ]
        return JSONResponse(
            status_code=422,
            media_type="application/problem+json",
            content={
                "type": "about:blank",
                "title": "Request validation failed",
                "status": 422,
                "detail": "One or more request fields are invalid.",
                "instance": request.url.path,
                "errors": errors,
            },
        )

    @application.exception_handler(StarletteHTTPException)
    async def http_exception_handler(
        request: Request, exc: StarletteHTTPException
    ) -> JSONResponse:
        title = {
            400: "Bad request",
            404: "Resource not found",
            405: "Method not allowed",
            422: "Request validation failed",
            502: "Upstream provider error",
            503: "Service unavailable",
        }.get(exc.status_code, "Request failed")
        detail = (
            exc.detail
            if isinstance(exc.detail, str)
            else "The request could not be completed."
        )
        return JSONResponse(
            status_code=exc.status_code,
            media_type="application/problem+json",
            content={
                "type": "about:blank",
                "title": title,
                "status": exc.status_code,
                "detail": detail,
                "instance": request.url.path,
            },
            headers=exc.headers,
        )

    application.include_router(health_router, prefix="/api/v1")
    application.include_router(investigations_router, prefix="/api/v1")

    return application


app = create_app()
