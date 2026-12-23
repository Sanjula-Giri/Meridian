"""FastAPI service for the Regional Sales Performance dashboard.

Endpoints
    GET /api/health                 service status and artifact summary
    GET /api/overview               dashboard payload: facts, targets, summary, EDA, Power BI kit
    GET /api/figures/{filename}.png presentation-ready EDA figures
    GET /api/download/{artifact}    cleaned data, report, targets, and Power BI files

If the generated artifacts are missing, the service runs the full pipeline on
startup before serving the first request.
"""

from __future__ import annotations

import json
import re
import threading
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import FileResponse

from paths import (
    CLEANED_SALES,
    FIGURES_DIR,
    OVERVIEW_FILE,
    POWERBI_DIR,
    POWERBI_ZIP,
    QUALITY_FILE,
    RAW_SALES,
    REPORT_FILE,
    TARGETS_FILE,
)

_lock = threading.RLock()
_overview_cache: dict[str, Any] | None = None
_overview_mtime: float | None = None


def _artifacts_ready() -> bool:
    required = [
        OVERVIEW_FILE,
        CLEANED_SALES,
        TARGETS_FILE,
        QUALITY_FILE,
        REPORT_FILE,
        RAW_SALES,
        POWERBI_ZIP,
        POWERBI_DIR / "measures.dax",
        POWERBI_DIR / "theme.json",
        POWERBI_DIR / "PowerBI_Build_Guide.md",
    ]
    if any(not path.exists() for path in required):
        return False
    return bool(list(FIGURES_DIR.glob("*.png")))


def ensure_artifacts() -> None:
    if artifacts_ready():
        return
    import run_pipeline

    run_pipeline.run_all()


def artifacts_ready() -> bool:
    return _artifacts_ready()


def _load_overview() -> dict[str, Any]:
    global _overview_cache, _overview_mtime
    with _lock:
        if not OVERVIEW_FILE.exists():
            raise HTTPException(
                status_code=503,
                detail="Dashboard data is not built yet. Run: python backend/run_pipeline.py",
            )
        mtime = OVERVIEW_FILE.stat().st_mtime
        if _overview_cache is None or _overview_mtime != mtime:
            _overview_cache = json.loads(OVERVIEW_FILE.read_text(encoding="utf-8"))
            _overview_mtime = mtime
        return _overview_cache


@asynccontextmanager
async def lifespan(_: FastAPI):
    ensure_artifacts()
    _load_overview()
    yield


app = FastAPI(
    title="Regional Sales Performance API",
    version="1.0.0",
    description=(
        "Serves the cleaned regional sales dataset, KPI summary, EDA findings, "
        "figures, and Power BI kit metadata to the dashboard."
    ),
    lifespan=lifespan,
)
app.add_middleware(GZipMiddleware, minimum_size=1000)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Allowlist of downloadable files so no request can read outside the artifact set.
DOWNLOADS: dict[str, tuple[Path, str, str]] = {
    "cleaned": (CLEANED_SALES, "regional_sales_cleaned.csv", "text/csv"),
    "raw": (RAW_SALES, "regional_sales_raw.csv", "text/csv"),
    "targets": (TARGETS_FILE, "sales_targets.csv", "text/csv"),
    "report": (REPORT_FILE, "regional_sales_eda_report.md", "text/markdown"),
    "quality": (QUALITY_FILE, "data_quality_report.json", "application/json"),
    "powerbi-kit": (POWERBI_ZIP, "regional_sales_powerbi_kit.zip", "application/zip"),
    "powerbi-guide": (POWERBI_DIR / "PowerBI_Build_Guide.md", "PowerBI_Build_Guide.md", "text/markdown"),
    "measures": (POWERBI_DIR / "measures.dax", "measures.dax", "text/plain"),
    "theme": (POWERBI_DIR / "theme.json", "theme.json", "application/json"),
}


@app.get("/")
def root() -> dict[str, Any]:
    return {
        "name": "Regional Sales Performance API",
        "docs": "/docs",
        "overview": "/api/overview",
        "health": "/api/health",
    }


@app.get("/api/health")
def health() -> dict[str, Any]:
    overview = _load_overview()
    return {
        "status": "ok",
        "rows": overview["meta"]["rows"],
        "orders": overview["meta"]["orders"],
        "period": overview["meta"]["period"],
        "figures": len(overview.get("figures", [])),
        "generated_at": overview["meta"]["generated_at"],
    }


@app.get("/api/overview")
def overview() -> dict[str, Any]:
    return _load_overview()


@app.get("/api/figures/{filename}")
def figure(filename: str) -> FileResponse:
    if Path(filename).name != filename or not filename.endswith(".png"):
        raise HTTPException(status_code=400, detail="Invalid figure name.")
    figure_path = FIGURES_DIR / filename
    if not figure_path.is_file():
        raise HTTPException(status_code=404, detail="Figure not found.")
    return FileResponse(figure_path, media_type="image/png", filename=filename)


@app.get("/api/download/{artifact}")
def download(artifact: str) -> FileResponse:
    entry = DOWNLOADS.get(artifact)
    if entry is None:
        raise HTTPException(status_code=404, detail="Unknown download.")
    path, filename, media_type = entry
    if not path.is_file():
        raise HTTPException(status_code=404, detail="File is not available yet.")
    return FileResponse(path, media_type=media_type, filename=filename)


POWERBI_FILE_NAMES = {
    "fact_sales.csv",
    "fact_targets.csv",
    "dim_date.csv",
    "dim_product.csv",
    "dim_region.csv",
    "dim_channel.csv",
    "dim_segment.csv",
    "dim_sales_rep.csv",
    "measures.dax",
    "theme.json",
    "PowerBI_Build_Guide.md",
}


@app.get("/api/powerbi-files/{filename}")
def powerbi_file(filename: str) -> FileResponse:
    if filename not in POWERBI_FILE_NAMES or not re.fullmatch(r"[A-Za-z0-9_.-]+", filename):
        raise HTTPException(status_code=404, detail="File not found in the Power BI kit.")
    path = POWERBI_DIR / filename
    if not path.is_file():
        raise HTTPException(status_code=404, detail="File is not available yet.")
    if filename.endswith(".csv"):
        media_type = "text/csv"
    elif filename.endswith(".json"):
        media_type = "application/json"
    elif filename.endswith(".md"):
        media_type = "text/markdown"
    else:
        media_type = "text/plain"
    return FileResponse(path, media_type=media_type, filename=filename)
