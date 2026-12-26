"""The controls of a plan, and plans that have not been run yet."""

from __future__ import annotations

import json
from collections.abc import Iterator
from dataclasses import replace
from functools import cache
from pathlib import Path
from secrets import token_hex

import numpy as np
from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse

import socio_sim
from socio_sim.agents.personas import AGE_GROUPS, Personas
from socio_sim.api.jobs import Busy
from socio_sim.api.models import (Check, Choice, ControlInfo, Controls, Currency, Job, NewPlan,
                                  Plan, PlanRow, Plans, RunRefused, RunSizeInfo, SamplePerson,
                                  SavePlan, Starter)
from socio_sim.api.state import ServerState, State
from socio_sim.config import RunConfig
from socio_sim.scenario import Control, Scenario, iter_controls
from socio_sim.scenario.compile import compile_scenario
from socio_sim.scenario.definition import Problem, check_file
from socio_sim.scenario.feed import cards_of
from socio_sim.scenario.money import CURRENCIES
from socio_sim.scenario.report import inputs
from socio_sim.scenario.run_size import expected_load, is_repeated
from socio_sim.storage import Conflict

router = APIRouter(prefix="/api")

SAMPLE_PEOPLE = 300             # people drawn while a plan is being set up
_RUN_SIZES = (
    (300, "Quick look", "300 people. Good for trying ideas."),
    (1000, "Standard", "1,000 people. Good for most plans."),
    (3000, "Thorough", "3,000 people. For small groups and final checks. Not run twice."))
STARTERS = tuple(
    Starter(id=name, name=title, help=text, file=json.loads(
        (Path(socio_sim.__file__).parent / "data" / "starters" / f"{name}.json").read_text("utf-8")))
    for name, title, text in (
        ("trail_shoe", "Trail shoe", "Physical product, $129"),
        ("veg_box", "Weekly veg box", "Subscription, $32 a month"),
        ("bike_repair", "Bike repair", "Service, $65")))


# -- controls

@router.get("/controls")
@cache
def controls() -> Controls:
    schema, known = Scenario.model_json_schema(), dict(iter_controls())
    people = Personas.sample(SAMPLE_PEOPLE, np.zeros(SAMPLE_PEOPLE),
                             np.random.default_rng(RunConfig.root_seed))
    ages = AGE_GROUPS.tolist()
    return Controls(
        controls=[_info(path, known[path], field, required)
                  for path, field, required in _fields(schema, schema["$defs"]) if path in known],
        currencies=[Currency(code=c, decimals=d) for c, d in CURRENCIES.items()],
        run_sizes=[RunSizeInfo(people=n, name=name, help=text) for n, name, text in _RUN_SIZES],
        starters=list(STARTERS),
        sample_people=[SamplePerson(age=ages.index(age), interest=interest) for age, interest in zip(
            people.age_group.tolist(), people.interests.argmax(axis=1).tolist())])


def _fields(part: dict, parts: dict, at: str = "") -> Iterator[tuple[str, dict, bool]]:
    """(place as `iter_controls` writes it, its JSON schema, is it required)"""
    for name, field in part["properties"].items():
        inner = field.get("items", field)
        if "$ref" in inner:
            yield from _fields(parts[inner["$ref"].rsplit("/", 1)[1]], parts,
                               f"{at}{name}{'[]' if 'items' in field else ''}.")
        else:
            yield at + name, field, name in part.get("required", ())


def _info(path: str, c: Control, field: dict, required: bool) -> ControlInfo:
    default = field.get("default")
    field = field.get("anyOf", [field])[0]              # the other one is "or nothing"
    each = field.get("additionalProperties") or None    # a dictionary: one share for each choice
    limits = each or field
    values = (field.get("items") or field.get("propertyNames") or field).get("enum", [])
    kind = ("each" if each else "many" if "items" in field else "one" if values
            else "money" if c.unit == "money" else "percent" if c.unit.startswith("%")
            else {"string": "text", "boolean": "switch"}.get(field["type"], "number"))
    above = limits.get("exclusiveMinimum")              # used for whole numbers only
    return ControlInfo(
        path=path, label=c.label, step=c.step, advanced=c.advanced, unit=c.unit, when=c.when,
        help=c.help, kind=kind, required=required, looks=c.looks, default=default,
        choices=[Choice(value=v, name=n) for v, n in zip(values, c.names or values, strict=True)],
        low=limits.get("minimum") if above is None else above + 1, high=limits.get("maximum"),
        multiple_of=limits.get("multipleOf"), max_length=field.get("maxLength"))


# -- plans

def _read(file: dict) -> tuple[list[Problem], Scenario]:
    try:
        json.dumps(file, allow_nan=False)
    except ValueError:
        raise HTTPException(422, "This is not a plan SocioSim can open.") from None
    try:
        return check_file(file)
    except ValueError as why:
        raise HTTPException(422, str(why)) from None


def _check(read: tuple[list[Problem], Scenario], updated_at: float) -> Check:
    problems, plan = read
    config, repeat = compile_scenario(plan).config, plan.run.repeat_check
    minutes, gigabytes = expected_load(config, repeat)
    return Check(problems=problems, minutes=minutes, gigabytes=gigabytes, updated_at=updated_at,
                 size_minutes=[expected_load(replace(config, n_agents=n), repeat)[0]
                               for n, _, _ in _RUN_SIZES],
                 can_repeat=is_repeated(config),
                 assumed=[i for i in inputs(plan) if i.source != "entered"],
                 cards=cards_of(plan, {p.path for p in problems}))


def _found(state: ServerState, plan_id: str) -> dict:
    plan = state.store.plan(plan_id)
    if plan is None:
        raise HTTPException(404, "unknown plan")
    return plan


def _answer(plan: dict) -> Plan:
    return Plan(id=plan["id"], file=plan["file"],
                check=_check(_read(plan["file"]), plan["updated_at"]))


@router.get("/plans")
def list_plans(state: State) -> Plans:
    state.store.purge()
    return Plans(plans=[PlanRow.model_validate(p) for p in state.store.plans()])


@router.post("/plans", status_code=201)
def new_plan(state: State, body: NewPlan) -> Plan:
    _read(body.file)                # refused before it is saved
    for part in (*body.file["products"], *body.file.get("rivals", ())):
        part["picture"] = part.get("picture") or token_hex(8)
    return _answer(state.store.save_plan(body.file))


@router.get("/plans/{plan_id}")
def get_plan(state: State, plan_id: str) -> Plan:
    return _answer(_found(state, plan_id))


@router.put("/plans/{plan_id}")
def save_plan(state: State, plan_id: str, body: SavePlan) -> Check:
    read = _read(body.file)
    try:
        saved = state.store.save_plan(body.file, plan_id=plan_id, seen=body.seen)
    except LookupError:
        raise HTTPException(404, "unknown plan") from None
    except Conflict:
        raise HTTPException(409, "This plan was changed in another window.") from None
    return _check(read, saved["updated_at"])


@router.delete("/plans/{plan_id}")
def delete_plan(state: State, plan_id: str) -> dict[str, bool]:
    if not state.store.delete_plan(plan_id):
        raise HTTPException(404, "unknown plan")
    return {"deleted": True}


@router.post("/plans/{plan_id}/restore")
def restore_plan(state: State, plan_id: str) -> dict[str, bool]:
    if not state.store.restore_plan(plan_id):
        raise HTTPException(404, "unknown plan")
    return {"restored": True}


@router.post("/plans/{plan_id}/run", status_code=202,
             responses={409: {"model": RunRefused}, 422: {"model": RunRefused}})
def run_plan(state: State, plan_id: str) -> Job:
    problems, plan = _read(_found(state, plan_id)["file"])
    if problems:
        things = "1 thing" if len(problems) == 1 else f"{len(problems)} things"
        return _refused(422, RunRefused(error=f"Fix {things} before you run this plan.",
                                        problems=problems))
    try:
        job_id = state.jobs.start_plan(plan, plan_id)
    except Busy as busy:
        going = state.jobs.current()        # None: it was started on the old page
        return _refused(409, RunRefused(error=str(busy), job=going and Job.model_validate(going)))
    return Job.model_validate(state.jobs.snapshot(job_id))


def _refused(status: int, why: RunRefused) -> JSONResponse:
    return JSONResponse(why.model_dump(mode="json"), status)
