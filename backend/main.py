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

from charts.temp_store import resolve_chart, ChartStorageError

app = FastAPI(title="GmS Stat Cloud API", version="1.0.0")

# Same-origin frontend and API: no permissive cross-origin access is needed.
app.include_router(analyze_router)
app.include_router(power_router)
app.include_router(sample_size_router)
app.include_router(interpret_router)
app.include_router(extra_router)
app.include_router(literature_router)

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
