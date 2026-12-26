"""Follow a run, and list, read, rename or delete saved ones.

The routes `/run`, `/compare` and `/export`, and the keys `runs`, `count`, `result`
and `meta`, are for the old page until it goes.
"""

from __future__ import annotations

import json
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import JSONResponse, Response

from socio_sim.api.jobs import Busy
from socio_sim.api.models import Against, Job, Rename, RunDetail, RunRow, Runs, WhatIf
from socio_sim.api.run_request import build_config, normalize_campaign_specs
from socio_sim.api.state import ServerState, State
from socio_sim.scenario import launches
from socio_sim.scenario.definition import Minor, Price, Scenario, Share
from socio_sim.scenario.report import Report, figures_of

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
    try:
        return JSONResponse({"job_id": state.jobs.start(kind, body)})
    except Busy as busy:
        raise HTTPException(409, str(busy)) from None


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


@router.post("/job/{job_id}/stop")
def stop_job(state: State, job_id: str) -> dict[str, bool]:
    if state.jobs.snapshot(job_id) is None:
        raise HTTPException(404, "unknown job")
    return {"stopping": state.jobs.stop(job_id)}    # False: it is over, or being saved


@router.get("/runs")
def list_runs(state: State):
    state.store.purge()
    going = state.jobs.current()
    runs = Runs(saved=[RunRow.model_validate(r) for r in state.store.runs()],
                running=going and Job.model_validate(going))
    return JSONResponse(runs.model_dump(mode="json")
                        | {"runs": state.store.list(), "count": state.store.count()})


def _found(state: ServerState, run_id: str) -> dict:
    run = state.store.run(run_id)
    if run is None:
        raise HTTPException(404, "unknown run")
    return run


@router.get("/runs/{run_id}")
def get_run(state: State, run_id: str):
    run = _found(state, run_id)
    old = run.get("payload")
    others = [r for r in state.store.same_plan(run["plan_hash"]) if r["id"] != run_id]
    found = RunDetail.model_validate(run | {
        "report": run.get("report"), "plan": run["scenario"], "same_plan": others,
        "text": old and old.get("report_md", "")})
    return JSONResponse(found.model_dump(mode="json")
                        | ({"result": old, "meta": state.store.meta(run_id)} if old else {}))


@router.put("/runs/{run_id}")
def rename_run(state: State, run_id: str, body: Rename) -> dict[str, bool]:
    if not state.store.rename_run(run_id, body.name):
        raise HTTPException(404, "unknown run")
    return {"renamed": True}


@router.delete("/runs/{run_id}")
def delete_run(state: State, run_id: str):
    deleted = state.store.delete_run(run_id)
    return JSONResponse({"deleted": deleted}, 200 if deleted else 404)


@router.post("/runs/{run_id}/restore")
def restore_run(state: State, run_id: str) -> dict[str, bool]:
    if not state.store.restore_run(run_id):
        raise HTTPException(404, "unknown run")
    return {"restored": True}


def _finished(state: ServerState, run_id: str) -> tuple[Scenario, dict]:
    run = _found(state, run_id)
    if "report" not in run:
        raise HTTPException(
            404, "This run was saved before SocioSim kept plans, so it can only be read.")
    report = Report.model_validate(run["report"])
    return report.scenario, figures_of(report)


@router.get("/runs/{run_id}/what-if")
def what_if(state: State, run_id: str, campaign: Annotated[int | None, Query(ge=0)] = None,
            click: Share | None = None, buy: Share | None = None, price: Price | None = None,
            cost: Minor | None = None) -> WhatIf:
    """The verdict and 50 possible launches with other rates, price or product cost, worked
    out from the saved run. Without `campaign`: the whole plan as it ran."""
    scenario, figures = _finished(state, run_id)
    if campaign is None and any(x is not None for x in (click, buy, price, cost)):
        raise HTTPException(422, "Choose the campaign to change.")
    if campaign is not None and campaign >= len(figures["campaigns"]):
        raise HTTPException(404, "unknown campaign")
    return launches.what_if(scenario, figures, campaign, click_rate=click, purchase_rate=buy,
                            price_minor=price, unit_cost_minor=cost)


@router.get("/runs/{run_id}/against/{other_id}")
def against(state: State, run_id: str, other_id: str) -> Against | None:
    """Two runs under the same 50 possible launches. None: no ads ran in one of them."""
    return launches.against(_finished(state, run_id), _finished(state, other_id))


@router.get("/runs/{run_id}/export")
def export_run(state: State, run_id: str, fmt: str = "json"):
    run = _found(state, run_id)
    payload = run.get("payload") or run["report"]
    if fmt == "report":
        body, ctype, name = payload.get("report_md", ""), "text/markdown", "report.md"
    else:
        part, name = ((payload.get("transparency") or {}, "transparency.json")
                      if fmt == "transparency" else (payload, "result.json"))
        body, ctype = json.dumps(part, indent=2, allow_nan=False), "application/json"
    return Response(body, headers={
        "Content-Type": ctype,
        "Content-Disposition": f'attachment; filename="sociosim-{run_id}-{name}"'})
