"""What the studio's routes take and answer. scripts/build_types.py turns these
into the TypeScript types the pages use."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, Field

from socio_sim.pictures.album import Tries as Tries             # answers of their own, sent as they are
from socio_sim.pictures.parts import PartsState as PartsState
from socio_sim.scenario.definition import Problem, Text
from socio_sim.scenario.feed import Card
from socio_sim.scenario.launches import Against as Against
from socio_sim.scenario.launches import WhatIf as WhatIf
from socio_sim.scenario.money import CURRENCIES
from socio_sim.scenario.report import Headline, Input, Report


# -- controls

class Choice(BaseModel):
    value: str
    name: str


class ControlInfo(BaseModel):
    """One field of a plan, and all a form needs to draw it."""
    path: str                       # such as "campaigns[].budget_minor"
    label: str
    step: int
    advanced: bool
    unit: str
    when: str
    help: str
    #: "many" takes several choices, "each" a percent for each choice.
    kind: Literal["text", "number", "money", "percent", "switch", "one", "many", "each"]
    choices: list[Choice]
    low: float | None               # money in minor units, a percent as a share of 1
    high: float | None
    multiple_of: int | None
    max_length: int | None
    required: bool
    looks: bool                     # only how an ad looks; never changes a result
    default: bool | int | float | str | list[str] | dict[str, float] | None


class Currency(BaseModel):
    code: str
    decimals: int


class RunSizeInfo(BaseModel):
    people: int
    name: str
    help: str


class Starter(BaseModel):
    id: str
    name: str
    help: str
    file: dict


class SamplePerson(BaseModel):
    age: int                        # place in the choices of audience.ages
    interest: int                   # place in the choices of audience.interests


class Controls(BaseModel):
    controls: list[ControlInfo]
    currencies: list[Currency]
    run_sizes: list[RunSizeInfo]
    starters: list[Starter]
    sample_people: list[SamplePerson]


# -- plans

class Check(BaseModel):
    problems: list[Problem]
    minutes: float                  # a guide; a field with a problem counts as our starting value
    gigabytes: float
    size_minutes: list[float]       # the same for each of the offered run sizes
    can_repeat: bool                # large runs are not run twice
    assumed: list[Input]            # what we fill in where nothing is entered
    cards: list[Card]               # the ads as people will see them
    updated_at: float


class NewPlan(BaseModel):
    file: dict


class SavePlan(BaseModel):
    file: dict
    seen: float                     # `updated_at` of the version this was typed on


class Plan(BaseModel):
    id: str
    file: dict
    check: Check


class PlanRow(BaseModel):
    id: str
    name: str
    updated_at: float


class Plans(BaseModel):
    plans: list[PlanRow]


# -- runs

class Job(BaseModel):
    id: str
    name: str
    plan_id: str | None
    status: Literal["running", "done", "stopped", "error"]
    phase: Literal["running", "repeating", "saving"]
    progress: float
    day: int
    days: int
    elapsed_s: float
    expected_s: float
    run_id: str | None
    error: str | None


class RunRefused(BaseModel):
    error: str
    problems: list[Problem] = []
    job: Job | None = None          # the one already going


class RunRow(BaseModel):
    id: str
    name: str
    created_at: float
    elapsed_s: float | None
    headline: Headline | None       # None: saved before SocioSim kept plans


class Runs(BaseModel):
    saved: list[RunRow]
    running: Job | None


class RunDetail(RunRow):
    report: Report | None
    plan: dict | None
    same_plan: list[RunRow]         # other runs of this plan
    text: str | None                # what is left of a run without a report


class Rename(BaseModel):
    name: Text


# -- pictures

class Show(BaseModel):
    show: str | None                # None: the name set large


class OwnPhoto(BaseModel):
    image: str                      # a data: address


class Scene(BaseModel):
    photo: str
    where: Annotated[str, Field(max_length=200)]


class PictureData(BaseModel):
    image: str                      # a data: address


class PicturesSaved(BaseModel):
    count: int
    bytes: int


# -- preferences

def _above_zero(value: str) -> str:
    if not Decimal(value):
        raise ValueError("Enter a rate above 0")
    return value


CurrencyCode = Literal[tuple(CURRENCIES)]


class Rate(BaseModel):
    """How much of the second currency one of the first buys."""
    value: Annotated[str, Field(pattern=r"^\d{1,12}(\.\d{1,12})?$"), AfterValidator(_above_zero)]
    as_of: date | None = None
    source: Literal["typed", "ECB"] = "typed"


class RateWanted(BaseModel):
    base: CurrencyCode
    quote: CurrencyCode


class Preferences(BaseModel):
    """None of these changes a result."""
    new_currency: CurrencyCode = "USD"              # of a new plan
    also_show: CurrencyCode | None = None           # beside the plan's own
    rates: dict[Annotated[str, Field(pattern="^[A-Z]{3}/[A-Z]{3}$")], Rate] = {}    # by "USD/EUR"
    theme: Literal["system", "light", "dark"] = "system"
    motion: Literal["system", "reduced"] = "system"


class Settings(BaseModel):
    preferences: Preferences
    folder: str                     # where the data is


class Clear(BaseModel):
    confirm: str


class Cleared(BaseModel):
    still_there: list[str]          # older copies of the data, which are not touched
