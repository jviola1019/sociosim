"""Start simulations, follow their progress, and read, export or delete runs."""

from __future__ import annotations

import json
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import JSONResponse, Response

from socio_sim.api.run_request import build_config, normalize_campaign_specs
from socio_sim.api.state import ServerState, State

router = APIRouter(prefix="/api")


async def _json_body(request: Request) -> Any:
    raw = await request.body()
    try:
        return json.loads(raw or b"{}")
    except (ValueError, RecursionError):
        raise HTTPException(400, "invalid JSON") from None


Body = Annotated[Any, Depends(_json_body)]


def _start(state: ServerState, kind, body) -> JSONResponse:
    try:
        build_config(body)  # validates the baseline arm
        normalize_campaign_specs(body)  # validates custom campaign rows
    except Exception as exc:
        raise HTTPException(400, f"{type(exc).__name__}: {exc}") from exc
    return JSONResponse({"job_id": state.jobs.start(kind, body)})


@router.post("/run")
def start_run(state: State, body: Body):
    return _start(state, "run", body)


@router.post("/compare")
def start_compare(state: State, body: Body):
    return _start(state, "compare", body)


@router.get("/job/{job_id}")
def job(state: State, job_id: str):
    snapshot = state.jobs.snapshot(job_id)
    if snapshot is None:
        raise HTTPException(404, "unknown job")
    return JSONResponse(snapshot)


@router.get("/runs")
def list_runs(state: State):
    return JSONResponse({"runs": state.store.list(), "count": state.store.count()})


def _payload(state: ServerState, run_id: str) -> dict:
    payload = state.store.payload(run_id)
    if payload is None:
        raise HTTPException(404, "unknown run")
    return payload


@router.get("/runs/{run_id}")
def get_run(state: State, run_id: str):
    return JSONResponse({"result": _payload(state, run_id), "meta": state.store.meta(run_id)})


@router.delete("/runs/{run_id}")
def delete_run(state: State, run_id: str):
    deleted = state.store.delete(run_id)
    return JSONResponse({"deleted": deleted}, 200 if deleted else 404)


@router.get("/runs/{run_id}/export")
def export_run(state: State, run_id: str, fmt: str = "json"):
    payload = _payload(state, run_id)
    if fmt == "report":
        body, ctype, name = payload.get("report_md", ""), "text/markdown", "report.md"
    else:
        part, name = ((payload.get("transparency") or {}, "transparency.json")
                      if fmt == "transparency" else (payload, "result.json"))
        body, ctype = json.dumps(part, indent=2, allow_nan=False), "application/json"
    return Response(body, headers={
        "Content-Type": ctype,
        "Content-Disposition": f'attachment; filename="sociosim-{run_id}-{name}"'})
