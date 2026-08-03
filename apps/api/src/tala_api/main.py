from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse

from .api_tokens import router as api_tokens_router
from .config import get_settings
from .errors import ApplicationError
from .home_assistant import router as home_assistant_router
from .mcp import router as mcp_router
from .routes import router as api_router
from .static import SpaStaticFiles

settings = get_settings()
app = FastAPI(
    title="Tala API",
    version="1.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization"],
)


@app.exception_handler(ApplicationError)
async def application_error_handler(_request: Request, error: ApplicationError) -> JSONResponse:
    return JSONResponse(
        status_code=error.status_code,
        content={
            "type": "about:blank",
            "title": error.code.replace("_", " ").title(),
            "status": error.status_code,
            "detail": error.detail,
            "code": error.code,
        },
        headers={"WWW-Authenticate": "Bearer"} if error.status_code == 401 else None,
    )


@app.get("/health", tags=["system"], operation_id="get_health")
def health() -> dict[str, str]:
    return {"status": "ok"}


app.include_router(api_router)
app.include_router(home_assistant_router)
app.include_router(api_tokens_router)
app.include_router(mcp_router)

app.add_middleware(GZipMiddleware, minimum_size=1024)

if settings.static_dir:
    app.mount("/", SpaStaticFiles(directory=settings.static_dir, html=True), name="spa")
