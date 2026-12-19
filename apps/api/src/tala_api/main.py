from __future__ import annotations

import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse

from .api_tokens import router as api_tokens_router
from .config import get_settings
from .errors import ApplicationError
from .home_assistant import router as home_assistant_router
from .mcp import router as mcp_router
from .routes import router as api_router
from .static import SECURITY_HEADERS, SpaStaticFiles
from .version import APP_VERSION

logger = logging.getLogger("tala.error")
settings = get_settings()

# The public OpenAPI document (first-party well-known standard): exact path,
# GET/HEAD only, no authentication, like /health. FastAPI's own /docs, /redoc
# and /openapi.json routes are disabled.
OPENAPI_PATH = "/.well-known/openapi.json"
OPENAPI_CACHE_CONTROL = "public, max-age=300"

app = FastAPI(
    title="Tala API",
    version=APP_VERSION,
    docs_url=None,
    redoc_url=None,
    openapi_url=None,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization"],
)


def problem_detail(status_code: int, detail: str, code: str) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={
            "type": "about:blank",
            "title": code.replace("_", " ").title(),
            "status": status_code,
            "detail": detail,
            "code": code,
        },
        headers={"WWW-Authenticate": "Bearer"} if status_code == 401 else None,
    )


@app.exception_handler(ApplicationError)
async def application_error_handler(_request: Request, error: ApplicationError) -> JSONResponse:
    return problem_detail(error.status_code, error.detail, error.code)


@app.exception_handler(RequestValidationError)
async def validation_error_handler(
    _request: Request, error: RequestValidationError
) -> JSONResponse:
    problems = [
        f"{'.'.join(str(part) for part in item['loc'])}: {item['msg']}" for item in error.errors()
    ]
    detail = "; ".join(problems) or "The request payload is invalid"
    return problem_detail(400, detail, "validation_error")


@app.exception_handler(Exception)
async def unhandled_error_handler(_request: Request, error: Exception) -> JSONResponse:
    logger.exception("Unhandled application error", exc_info=error)
    return problem_detail(500, "An unexpected error occurred", "internal_error")


@app.api_route(OPENAPI_PATH, methods=["GET", "HEAD"], include_in_schema=False)
def openapi_document() -> JSONResponse:
    return JSONResponse(app.openapi(), headers={"Cache-Control": OPENAPI_CACHE_CONTROL})


@app.get("/health", tags=["system"], operation_id="get_health")
def health() -> dict[str, str]:
    return {"status": "ok"}


app.include_router(api_router)
app.include_router(home_assistant_router)
app.include_router(api_tokens_router)
app.include_router(mcp_router)

app.add_middleware(GZipMiddleware, minimum_size=1024)


@app.middleware("http")
async def security_headers_middleware(request: Request, call_next):  # type: ignore[no-untyped-def]
    response = await call_next(request)
    for name, value in SECURITY_HEADERS.items():
        response.headers.setdefault(name, value)
    return response

if settings.static_dir:
    app.mount("/", SpaStaticFiles(directory=settings.static_dir, html=True), name="spa")
