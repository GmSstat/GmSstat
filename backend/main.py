import sys
import os
from pathlib import Path

os.environ.setdefault("MPLBACKEND", "Agg")

# Allow backend modules to be imported by their existing package paths.
BACKEND_DIR = Path(__file__).parent
sys.path.insert(0, str(BACKEND_DIR))

from fastapi import FastAPI, HTTPException
from fastapi.responses import Response
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from api.routes_analysis import router as analyze_router
from api.routes_power import router as power_router
from api.routes_sample_size import router as sample_size_router
from api.routes_interpret import router as interpret_router
from api.routes_extra import router as extra_router
from api.routes_literature import router as literature_router
from api.routes_buddy import router as buddy_router

from charts.temp_store import resolve_chart, ChartStorageError


MAX_REQUEST_BYTES = 25 * 1024 * 1024


class RequestSizeLimitMiddleware:
    """Limit incoming HTTP request bodies to 25 MB."""

    def __init__(self, app):
        self.app = app

    async def reject(self, send):
        body = b"Request too large. Maximum allowed request size is 25 MB."
        await send({
            "type": "http.response.start",
            "status": 413,
            "headers": [
                (b"content-type", b"text/plain; charset=utf-8"),
                (b"content-length", str(len(body)).encode()),
                (b"cache-control", b"no-store"),
            ],
        })
        await send({
            "type": "http.response.body",
            "body": body,
        })

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        headers = dict(scope.get("headers", []))
        content_length = headers.get(b"content-length")

        if content_length:
            try:
                if int(content_length) > MAX_REQUEST_BYTES:
                    await self.reject(send)
                    return
            except ValueError:
                await self.reject(send)
                return

        total_size = 0
        too_large = False

        async def limited_receive():
            nonlocal total_size, too_large

            message = await receive()

            if message["type"] == "http.request":
                total_size += len(message.get("body", b""))

                if total_size > MAX_REQUEST_BYTES:
                    too_large = True
                    return {"type": "http.disconnect"}

            return message

        async def limited_send(message):
            if not too_large:
                await send(message)

        try:
            await self.app(scope, limited_receive, limited_send)
        except Exception:
            if not too_large:
                raise

        if too_large:
            await self.reject(send)


app = FastAPI(title="GmS Stat Cloud API", version="1.0.0")
app.add_middleware(RequestSizeLimitMiddleware)

# Same-origin frontend and API: no permissive cross-origin access is needed.
app.include_router(analyze_router)
app.include_router(power_router)
app.include_router(sample_size_router)
app.include_router(interpret_router)
app.include_router(extra_router)
app.include_router(literature_router)
app.include_router(buddy_router)

FRONTEND_DIR = BACKEND_DIR.parent / "frontend"

app.mount(
    "/vendor",
    StaticFiles(directory=str(FRONTEND_DIR / "vendor")),
    name="vendor",
)


@app.get("/")
def serve_frontend():
    return FileResponse(FRONTEND_DIR / "index.html")


@app.get("/temporary-charts/{token}")
def get_temporary_chart(token: str):
    try:
        result = resolve_chart(token)

        if result is None:
            raise HTTPException(
                status_code=404,
                detail="This chart link has expired or is unavailable."
            )

        chart_bytes, media_type = result

        return Response(
            content=chart_bytes,
            media_type=media_type,
            headers={
                "Cache-Control": "private, no-store, max-age=0",
                "Pragma": "no-cache",
                "X-Content-Type-Options": "nosniff",
            },
        )

    except ChartStorageError:
        raise HTTPException(
            status_code=503,
            detail="Temporary chart storage is currently unavailable."
        )


@app.get("/health")
def health():
    return {"status": "ok", "service": "GmS Stat Cloud"}
