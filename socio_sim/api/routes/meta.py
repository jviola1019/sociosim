"""Health, readiness and what the studio needs before its first question."""

from __future__ import annotations

from fastapi import APIRouter
from fastapi.responses import JSONResponse

from socio_sim import __version__, ops
from socio_sim.api.metadata import commit_sha
from socio_sim.api.state import State

router = APIRouter(prefix="/api")


@router.get("/health")
def health():
    """Liveness: the process is up and serving. Deliberately cheap."""
    return JSONResponse({"status": "ok", "version": __version__, "commit": commit_sha()})


@router.get("/ready")
def ready(state: State):
    """Readiness: can this instance actually accept a run? A low-disk or
    corrupt-database instance is NOT ready."""
    disk = ops.disk_status(state.store.path.parent)
    db = ops.db_health(state.store.path)
    ok = (not disk["low_disk"]) and db["ok"]
    return JSONResponse({"ready": ok, "disk": disk, "database": db}, 200 if ok else 503)


@router.get("/meta")
def meta(state: State):
    return JSONResponse({
        "version": __version__,
        "commit": commit_sha(),
        "token": state.access_token if state.expose_token else None,
        "token_required": bool(state.access_token),
    })
