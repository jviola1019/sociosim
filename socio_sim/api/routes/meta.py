"""Health, readiness and the facts the console needs before it can draw itself."""

from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter
from fastapi.responses import JSONResponse

from socio_sim import RESEARCH_USE_NOTICE, __version__, ops
from socio_sim.ads import markets
from socio_sim.api.metadata import asset_registry, commit_sha, seed_protocol_status
from socio_sim.api.run_request import profile_scales
from socio_sim.api.state import State
from socio_sim.config import ADVERSARIES, HARMFUL_CATEGORIES, RunConfig
from socio_sim.llm_bootstrap import DEFAULT_HOST, server_up
from socio_sim.presets import PRESETS

router = APIRouter(prefix="/api")


@router.get("/health")
def health():
    """Liveness: the process is up and serving. Deliberately cheap."""
    return JSONResponse({"status": "ok", "version": __version__, "commit": commit_sha()})


@router.get("/ready")
def ready(state: State):
    """Readiness: can this instance actually accept a run? A low-disk or
    corrupt-database instance is NOT ready."""
    disk = ops.disk_status(Path("out"))
    db = ops.db_health(state.store.path)
    ok = (not disk["low_disk"]) and db["ok"]
    return JSONResponse({"ready": ok, "disk": disk, "database": db}, 200 if ok else 503)


@router.get("/meta")
def meta(state: State):
    return JSONResponse({
        "version": __version__,
        "commit": commit_sha(),
        "notice": RESEARCH_USE_NOTICE,
        "token": state.access_token if state.expose_token else None,
        "token_required": bool(state.access_token),
        "adversaries": list(ADVERSARIES),
        "harmful_categories": list(HARMFUL_CATEGORIES),
        "defaults": RunConfig().category_base_rates,
        # A-01/A-02: these defaults are scenario assumptions, not measured
        # statistics; per-default provenance entries live in
        # socio_sim/data/scenario_assumptions.json.
        "defaults_provenance": "scenario_assumption",
        "presets": PRESETS,
        "assets": asset_registry(),
        "llm_available": server_up(DEFAULT_HOST, timeout=0.4),
        "profiles": profile_scales(),  # A-05: factory-derived
        # Honest multi-seed status for the aggregate profile (drives the
        # profile radio's label and the target-comparison chips).
        "aggregate_profile": seed_protocol_status(),
        # Named content markets + sourced advertiser verticals for the campaign
        # editor (see socio_sim/ads/markets.py for the honesty boundary).
        "markets": markets.meta_payload(),
    })
