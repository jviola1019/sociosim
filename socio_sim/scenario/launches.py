"""50 possible launches: how a plan could turn out if the real rates differ from the guesses.

One run answers for every rate (judge.py), so this is arithmetic on a finished run, not more
runs, and the same plan always gives the same 50. How the guesses are read is our assumption:
docs/superpowers/specs/evidence/2026-12-25-launches shows what other readings would change.
"""

from __future__ import annotations

from functools import cache
from statistics import NormalDist
from typing import Literal, NamedTuple

import numpy as np
from pydantic import BaseModel
from scipy.optimize import linear_sum_assignment

from socio_sim.scenario.definition import Scenario
from socio_sim.scenario.judge import Outcome, Verdict, judge, judge_plan

DRAWS, SHOWN = 5_000, 50
GUESSES_HOLD = 0.5          # how often a real rate lands between the low and the high guess
SEED_SPREAD = 0.08          # largest gap seen between eight runs of one plan with other seeds

Measure = Literal["kept", "sales", "cost_per_sale"]


class Launch(BaseModel):
    click_rate: float
    purchase_rate: float
    sales: int
    value: int | None       # the measure; None: nothing was sold, so there is no cost per sale


class Launches(BaseModel):
    measure: Measure
    shown: list[Launch]     # 50 equally likely ones, lowest value first, None last
    low: int | None         # 8 in 10 land between these two; None: nothing sold there
    high: int | None
    failing: int | None     # how many of the 50 lose money or miss the target; None for sales
    text: str               # "10 of 50 possible launches lose money"; "" for sales


class Move(BaseModel):
    lever: Literal["click", "buy", "price", "cost"]
    lower: int              # the measure at the expected rates if this alone is a fifth lower
    higher: int             # or a fifth higher


class WhatIf(BaseModel):
    verdict: Verdict
    launches: Launches | None       # None: the ads did not run
    moves: list[Move]               # largest first; empty for the whole plan


class Against(BaseModel):
    measure: Literal["kept", "sales"]
    same: bool              # no further apart than runs of one plan with other seeds
    a: Launches
    b: Launches             # b.shown[i] is the same launch as a.shown[i]
    a_better: int           # of the 50 shown; ties count for neither
    b_better: int
    a_loss: int | None      # what a launch that loses money loses on average
    b_loss: int | None
    seed_spread: float = SEED_SPREAD


class _Drawn(NamedTuple):
    """Every launch of the 5,000, campaigns added up."""
    spend: int
    click: np.ndarray
    buy: np.ndarray
    sales: np.ndarray
    kept: np.ndarray | None     # None: what one sale costs is not known


@cache
def _luck() -> np.ndarray:
    """A row for clicks, one for purchases, one for sales: normal, spread evenly, not random."""
    steps = np.array([[0.8191725134], [0.6710436067], [0.5497004779]])      # the R3 sequence
    return np.vectorize(NormalDist().inv_cdf)((0.5 + np.arange(1, DRAWS + 1) * steps) % 1)


def draw_rate(row: int, low: float, expected: float, high: float) -> np.ndarray:
    """A rate for every launch. Each guess is missed equally often; beyond it the rate keeps
    shrinking or growing by the same factor. No factor leads to or from 0, so there it takes
    equal steps."""
    z = _luck()[row]
    distance = abs(z) / NormalDist().inv_cdf(0.5 + GUESSES_HOLD / 2)

    def side(guess: float) -> np.ndarray:
        if expected and guess:
            return expected * (guess / expected) ** distance
        return np.maximum(expected + (guess - expected) * distance, 0)

    return np.minimum(np.where(z < 0, side(low), side(high)), 1)


def _draw(s: Scenario, figures: dict, campaign: int | None, click_rate: float | None = None,
          purchase_rate: float | None = None) -> _Drawn | None:
    """None: no ads ran. Campaigns share a launch's luck: a bad guess is bad for all of them."""
    which = range(len(s.campaigns)) if campaign is None else [campaign]
    ran = {i: figures["campaigns"][i] for i in which}
    spend, views = (sum(c[k] for c in ran.values()) for k in ("spend_minor", "views"))
    if not views:
        return None
    click, clicks, bought, sales, margin = np.zeros((5, DRAWS))
    costs_known = True
    for i, c in ran.items():
        v = judge(s, figures, i, click_rate=click_rate, purchase_rate=purchase_rate)
        three = (v.low, v.expected, v.high)
        rate = draw_rate(0, *(o.click_rate for o in three))
        clicked = rate * (v.expected.clicks / v.expected.click_rate if v.expected.click_rate else 0)
        mean = clicked * draw_rate(1, *(o.purchase_rate for o in three))
        sold = np.maximum(np.rint(mean + _luck()[2] * np.sqrt(mean)), 0)
        product = s.products[s.campaigns[i].product]
        if product.unit_cost_minor is None:
            costs_known = False
        else:
            margin += sold * (product.price_minor - product.unit_cost_minor)
        click += rate * (c["views"] / views)
        clicks, bought, sales = clicks + clicked, bought + mean, sales + sold
    return _Drawn(spend, click, bought / np.where(clicks, clicks, 1), sales,
                  margin - spend if costs_known else None)


def _tell(s: Scenario, d: _Drawn, measure: Measure, these: np.ndarray | None = None) -> Launches:
    """`these` are the 50 launches to show; if None, one from the middle of every fiftieth, worst first."""
    if measure == "cost_per_sale":
        value = np.divide(d.spend, d.sales, out=np.full(DRAWS, np.inf), where=d.sales > 0)
        fails = d.spend >= s.target_cost_minor * d.sales
        one, many = (f"{verb} more than your target for each sale" for verb in ("costs", "cost"))
    else:
        value = d.sales if measure == "sales" else d.kept
        fails = value < 0
        one, many = "loses money", "lose money"

    def whole(x: float) -> int | None:
        return round(float(x)) if np.isfinite(x) else None

    ranked = np.argsort(value, kind="stable")
    each = DRAWS // SHOWN
    middle = ranked[each // 2::each]
    failing = None if measure == "sales" else int(fails[middle].sum())
    if failing is None:
        text = ""
    elif failing == 1:
        text = f"1 of {SHOWN} possible launches {one}"
    elif failing:
        text = f"{f'All {SHOWN}' if failing == SHOWN else f'{failing} of {SHOWN}'} possible launches {many}"
    elif fails.any():
        text = f"Fewer than 1 in {SHOWN} possible launches {many}"
    else:
        text = f"None of the possible launches {one}"
    if s.goal == "sign_ups":
        text = text.replace("sale", "sign-up")
    tenth = DRAWS // 10
    return Launches(
        measure=measure, failing=failing, text=text,
        low=whole(value[ranked[tenth]]), high=whole(value[ranked[-tenth - 1]]),
        shown=[Launch(click_rate=float(d.click[i]), purchase_rate=float(d.buy[i]),
                      sales=int(d.sales[i]), value=whole(value[i])) for i in (middle if these is None else these)])


def launches(s: Scenario, figures: dict, campaign: int | None = None, *, click_rate: float | None = None,
             purchase_rate: float | None = None, measure: Measure | None = None) -> Launches | None:
    """One campaign, or the whole plan. None: the ads did not run, or the cost of one sale
    is needed for this measure and not known. The rates are for one campaign, as in `judge`."""
    d = _draw(s, figures, campaign, click_rate, purchase_rate)
    if measure is None and d:
        measure = "cost_per_sale" if s.worth_it_if == "target" else "sales" if d.kept is None else "kept"
    if d is None or (measure == "kept" and d.kept is None):
        return None
    return _tell(s, d, measure)


def _with_product(s: Scenario, campaign: int, **changes) -> Scenario:
    """A copy in which this campaign's product has another price or cost."""
    at = s.campaigns[campaign].product
    products = [p.model_copy(update=changes) if i == at else p for i, p in enumerate(s.products)]
    return s.model_copy(update={"products": products})


def what_if(s: Scenario, figures: dict, campaign: int | None = None, *, click_rate: float | None = None,
            purchase_rate: float | None = None, price_minor: int | None = None,
            unit_cost_minor: int | None = None) -> WhatIf:
    """The answer with other rates, price or cost. All four need `campaign`."""
    if campaign is None:
        return WhatIf(verdict=judge_plan(s, figures), launches=launches(s, figures), moves=[])
    changes = {"price_minor": price_minor, "unit_cost_minor": unit_cost_minor}
    s = _with_product(s, campaign, **{k: v for k, v in changes.items() if v is not None})
    rates = {"click_rate": click_rate, "purchase_rate": purchase_rate}
    verdict, found = judge(s, figures, campaign, **rates), launches(s, figures, campaign, **rates)
    moves = _moves(s, figures, campaign, verdict.expected, rates, found.measure) if found else []
    return WhatIf(verdict=verdict, launches=found, moves=moves)


def _moves(s: Scenario, figures: dict, campaign: int, now: Outcome, rates: dict,
           measure: Measure) -> list[Move]:
    """What each number does alone, a fifth lower and a fifth higher."""
    product = s.products[s.campaigns[campaign].product]

    def money(name: str, times: float) -> dict:
        # A price of 0 is not a price.
        return {name: max(round(getattr(product, name) * times), name == "price_minor")}

    def after(lever: str, times: float) -> int | None:
        plan, other = s, dict(rates)
        if lever == "click":
            other["click_rate"] = min(now.click_rate * times, 1)
        elif lever == "buy":
            other["purchase_rate"] = min(now.purchase_rate * times, 1)
        else:
            plan = _with_product(s, campaign, **money(
                "price_minor" if lever == "price" else "unit_cost_minor", times))
        o = judge(plan, figures, campaign, **other).expected
        return {"kept": o.kept_minor, "sales": round(o.sales), "cost_per_sale": o.cost_per_sale_minor}[measure]

    if not now.sales:
        return []
    levers = ("click", "buy", "price", "cost") if measure == "kept" else ("click", "buy")
    found = [Move(lever=x, lower=after(x, 0.8), higher=after(x, 1.2)) for x in levers]
    return sorted((m for m in found if m.lower != m.higher), key=lambda m: -abs(m.higher - m.lower))


def _for_both(va: np.ndarray, vb: np.ndarray) -> np.ndarray:
    """50 launches that stand for two plans at once: one from every fiftieth of each, as near to
    its middle as it can be and, like the middle, a gain or a loss. Lowest first in `va`.
    Every fiftieth of one plan meets 100 launches of the other, so such a choice always exists."""
    each = DRAWS // SHOWN
    part, away = [], np.zeros(DRAWS)
    for v in (va, vb):
        ranked = np.argsort(v, kind="stable")
        rank = np.empty(DRAWS, int)
        rank[ranked] = np.arange(DRAWS)
        part.append(rank // each)
        lost = v[ranked[each // 2::each]] < 0
        away += abs(rank % each - each // 2) / each + SHOWN * ((v < 0) != lost[part[-1]])
    last = np.argsort(-away, kind="stable")                         # of several for one cell the nearest stays
    cells, cost, best = (part[0][last], part[1][last]), np.full((SHOWN, SHOWN), 1e6), np.zeros((SHOWN, SHOWN), int)
    cost[cells], best[cells] = away[last], last
    return best[linear_sum_assignment(cost)]


def against(a: tuple[Scenario, dict], b: tuple[Scenario, dict]) -> Against | None:
    """Two plans under the same 50 launches: what a guess gets wrong, it gets wrong for both.
    None: no ads ran in one of them."""
    drawn = [_draw(*x, None) for x in (a, b)]
    if not all(drawn):
        return None
    one_currency = a[0].currency == b[0].currency
    measure = "kept" if one_currency and all(d.kept is not None for d in drawn) else "sales"
    va, vb = (getattr(d, measure) for d in drawn)
    these = _for_both(va, vb)

    def close(x: float, y: float) -> bool:
        return x == y or abs(x - y) < SEED_SPREAD * min(abs(x), abs(y))

    def income(x: tuple[Scenario, dict], d: _Drawn) -> float:
        e = judge_plan(*x).expected
        return e.sales if measure == "sales" else e.kept_minor + d.spend

    def loss(value: np.ndarray) -> int | None:
        return round(float(-value[value < 0].mean())) if measure == "kept" and (value < 0).any() else None

    return Against(
        measure=measure,
        same=one_currency and close(drawn[0].spend, drawn[1].spend)
        and close(income(a, drawn[0]), income(b, drawn[1])),
        a=_tell(a[0], drawn[0], measure, these), b=_tell(b[0], drawn[1], measure, these),
        a_better=int((va > vb)[these].sum()), b_better=int((vb > va)[these].sum()),
        a_loss=loss(va), b_loss=loss(vb))
