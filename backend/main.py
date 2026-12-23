"""FastAPI application serving the 8-agent SSE stream, SQLite Track Record API & React UI."""

import json
import logging
from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles

from backend.orchestrator import (
    get_market_session,
    load_latest_report,
    now_ist,
    run_full_analysis_stream,
)
from backend.services.tracker_db import get_track_record, verify_nifty_calls

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")

app = FastAPI(title="RA-Market NIFTY 50 Options Desk", version="3.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

FRONTEND_DIST = Path(__file__).resolve().parent.parent / "frontend" / "dist"


@app.get("/api/health")
async def health():
    t = now_ist()
    return {
        "status": "ok",
        "time_ist": t.strftime("%d %b %Y, %I:%M:%S %p IST"),
        "market_session": get_market_session(t),
    }


@app.get("/api/latest")
async def get_latest():
    cached = load_latest_report()
    if not cached:
        return JSONResponse({"has_report": False, "report": None, "track_record": get_track_record().model_dump()})
    return JSONResponse({"has_report": True, "report": cached})


@app.get("/api/track-record")
async def track_record_endpoint():
    return JSONResponse(get_track_record().model_dump())


@app.post("/api/track-record/verify")
async def verify_now_endpoint():
    newly_resolved, notes = await verify_nifty_calls()
    summary = get_track_record(newly_resolved_count=newly_resolved, newly_resolved_notes=notes)
    return JSONResponse(summary.model_dump())


@app.get("/api/run/stream")
async def stream_analysis():
    async def event_generator():
        async for evt in run_full_analysis_stream():
            event_name = evt["event"]
            payload = json.dumps(evt["data"], default=str)
            yield f"event: {event_name}\ndata: {payload}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


if FRONTEND_DIST.exists():
    assets_dir = FRONTEND_DIST / "assets"
    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=assets_dir), name="assets")

    @app.get("/{full_path:path}")
    async def serve_spa(full_path: str):
        candidate = FRONTEND_DIST / full_path
        if full_path and candidate.exists() and candidate.is_file():
            return FileResponse(candidate)
        return FileResponse(FRONTEND_DIST / "index.html")
