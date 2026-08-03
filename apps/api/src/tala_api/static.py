from __future__ import annotations

from starlette.exceptions import HTTPException
from starlette.responses import JSONResponse, Response
from starlette.staticfiles import StaticFiles
from starlette.types import Scope

RESERVED_PREFIXES = {"api", "mcp", "health"}
SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "X-Frame-Options": "DENY",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
}


class SpaStaticFiles(StaticFiles):
    """Serve the built web bundle with an index.html fallback for SPA routes."""

    async def get_response(self, path: str, scope: Scope) -> Response:
        try:
            response = await super().get_response(path, scope)
            is_index = path in ("", ".", "index.html")
        except HTTPException as error:
            if error.status_code != 404:
                raise
            # Unknown paths under the API prefixes must stay JSON 404s.
            if path.split("/", 1)[0] in RESERVED_PREFIXES:
                return JSONResponse({"detail": "Not Found"}, status_code=404)
            response = await super().get_response("index.html", scope)
            is_index = True
        response.headers.update(SECURITY_HEADERS)
        if is_index:
            response.headers["Cache-Control"] = "no-store"
        elif path.startswith("assets/"):
            response.headers["Cache-Control"] = "public, max-age=31536000, immutable"
        return response
