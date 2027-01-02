"""FastAPI server wrapping the creator outreach agent modules."""
import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from api import deps
from api.routers import (
    pilot_router,
    tracker_router,
    negotiations_router,
    meetings_router,
    contracts_router,
    simulator_router,
    evals_router,
    deploy_router,
    templates_router,
)

_agent_root = Path(__file__).resolve().parent.parent.parent


@asynccontextmanager
async def lifespan(app: FastAPI):
    # DATABASE_URL takes priority (Supabase Postgres); falls back to DB_PATH (SQLite)
    db_path = os.environ.get("DATABASE_URL") or os.environ.get("DB_PATH", str(_agent_root / "pilot.db"))
    config_raw = os.environ.get("CONFIG_PATH", str(_agent_root / "tests" / "config.json"))
    # Resolve relative paths against the agent root (repo root), not cwd
    config_path = str(_agent_root / config_raw) if not os.path.isabs(config_raw) else config_raw
    deps.init(db_path, config_path)
    yield


app = FastAPI(title="Creator Outreach Dashboard API", lifespan=lifespan)

_frontend_origins = [
    "http://localhost:3000",
    "https://creator-outreach-dashboard.onrender.com",
]
if h := os.environ.get("FRONTEND_URL"):
    _frontend_origins.append(f"https://{h}" if not h.startswith("http") else h)

app.add_middleware(
    CORSMiddleware,
    allow_origins=_frontend_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(pilot_router.router, prefix="/api/pilot", tags=["pilot"])
app.include_router(tracker_router.router, prefix="/api/tracker", tags=["tracker"])
app.include_router(negotiations_router.router, prefix="/api/negotiations", tags=["negotiations"])
app.include_router(meetings_router.router, prefix="/api/meetings", tags=["meetings"])
app.include_router(contracts_router.router, prefix="/api/contracts", tags=["contracts"])
app.include_router(simulator_router.router, prefix="/api/simulator", tags=["simulator"])
app.include_router(evals_router.router, prefix="/api/evals", tags=["evals"])
app.include_router(deploy_router.router, prefix="/api/deploy", tags=["deploy"])
app.include_router(templates_router.router, prefix="/api/templates", tags=["templates"])


@app.get("/api/health")
def health():
    """Verify the active CRM connection without returning customer or connection data."""
    db = deps.get_pilot().db
    query = "SELECT current_database() IS NOT NULL" if db.backend == "postgres" else "SELECT 1"
    try:
        ready = db.execute(query).fetchone()[0]
    except Exception:
        ready = False
    if not ready:
        raise HTTPException(status_code=503, detail="Database unavailable")
    return {"status": "ok", "database": db.backend}
