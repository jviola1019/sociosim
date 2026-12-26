"""Do the ads pay? Turns one run's figures into a verdict, with a low and a high guess.

Halving the click rate halves a run's clicks, and sales are a share of clicks, so
one run answers for every rate. AUDIT_LOG.md has the runs that checked it.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Literal

from pydantic import BaseModel

from socio_sim.scenario.definition import AdCampaign, Scenario, rate_guesses


class Outcome(BaseModel):
    """What the ads bring in if these two rates turn out to be the real ones."""
    click_rate: float
    purchase_rate: float
    clicks: float
    sales: float
    sales_value_minor: int
    return_on_spend: float | None       # None: nothing was spent
    kept_minor: int | None              # after product and ads; None: product cost not entered
    cost_per_sale_minor: int | None     # None: nothing was sold


class Verdict(BaseModel):
    text: str
    tone: Literal["good", "mixed", "bad", "unknown"]
    low: Outcome
    expected: Outcome
    high: Outcome
    #: Sales for each 1 spent that cover the product and the ads.
    needed_return: float | None
    #: At the expected click rate. For one campaign only; can be above 1.
    break_even_purchase_rate: float | None


def guesses(s: Scenario, c: AdCampaign) -> list[tuple[float, float]]:
    """(click rate, purchase rate) at the low, expected and high guess."""
    rates = rate_guesses(c, s.products[c.product].category)
    return list(zip(rates["click_rate"], rates["purchase_rate"], strict=True))


def judge(s: Scenario, figures: dict, campaign: int, *, click_rate: float | None = None,
          purchase_rate: float | None = None) -> Verdict:
    """One campaign. `figures` is what `real_size_results` returns. Other rates
    replace the expected ones, and the low and high guesses move with them."""
    entered, ran = s.campaigns[campaign], figures["campaigns"][campaign]
    product = s.products[entered.product]
    spend, rates = ran["spend_minor"], guesses(s, entered)
    ran_at, bought_at = rates[1]
    clicks_per_rate = ran["clicks"] / ran_at if ran_at else 0.0

    def moved(rate: float, old: float, new: float | None) -> float:
        return rate if new is None or not old else min(rate * (new / old), 1.0)

    def outcome(click: float, buy: float) -> Outcome:
        click, buy = moved(click, ran_at, click_rate), moved(buy, bought_at, purchase_rate)
        clicks = clicks_per_rate * click
        sales = clicks * buy
        value = round(sales * product.price_minor)
        cost = None if product.unit_cost_minor is None else round(sales * product.unit_cost_minor)
        return _outcome(click, buy, clicks, sales, value, cost, spend)

    low, expected, high = (outcome(*pair) for pair in rates)
    needed = break_even = None
    if product.unit_cost_minor is not None and product.unit_cost_minor < product.price_minor:
        margin = product.price_minor - product.unit_cost_minor
        needed = product.price_minor / margin
        if expected.clicks:
            break_even = spend / (margin * expected.clicks)
    return _verdict(s, ran["views"], spend, low, expected, high, needed, break_even)


def judge_plan(s: Scenario, figures: dict) -> Verdict:
    """Every campaign added up."""
    each = [judge(s, figures, i) for i in range(len(s.campaigns))]
    if len(each) == 1:
        return each[0]
    views = [c["views"] for c in figures["campaigns"]]
    spend = sum(c["spend_minor"] for c in figures["campaigns"])

    def total(pick: Callable[[Verdict], Outcome]) -> Outcome:
        parts = [pick(v) for v in each]
        clicks, sales = sum(o.clicks for o in parts), sum(o.sales for o in parts)
        value = sum(o.sales_value_minor for o in parts)
        known = all(o.kept_minor is not None for o in parts)
        cost = value - spend - sum(o.kept_minor for o in parts) if known else None
        seen = sum(views)
        return _outcome(sum(o.click_rate * v for o, v in zip(parts, views)) / seen if seen else 0.0,
                        sales / clicks if clicks else 0.0, clicks, sales, value, cost, spend)

    low, expected, high = (total(lambda v, k=k: getattr(v, k)) for k in ("low", "expected", "high"))
    kept_from_sales = None if expected.kept_minor is None else expected.kept_minor + spend
    needed = expected.sales_value_minor / kept_from_sales if (kept_from_sales or 0) > 0 else None
    return _verdict(s, sum(views), spend, low, expected, high, needed, None)


def lead_figure(s: Scenario, figures: dict) -> tuple[str, int]:
    """The figure the goal is about: what it is called, and how much."""
    if s.goal == "known":
        return "People who would see the ads", figures["people_reached"]
    name = "Sign-ups from ads" if s.goal == "sign_ups" else "Sales from ads"
    return name, round(sum(c["ad_sales"] for c in figures["campaigns"]))


def _outcome(click_rate: float, purchase_rate: float, clicks: float, sales: float,
             value: int, product_cost: int | None, spend: int) -> Outcome:
    return Outcome(
        click_rate=click_rate, purchase_rate=purchase_rate, clicks=clicks, sales=sales,
        sales_value_minor=value, return_on_spend=value / spend if spend else None,
        kept_minor=None if product_cost is None else value - product_cost - spend,
        cost_per_sale_minor=round(spend / sales) if sales else None)


def _verdict(s: Scenario, views: int, spend: int, low: Outcome, expected: Outcome, high: Outcome,
             needed: float | None, break_even: float | None) -> Verdict:
    target = s.target_cost_minor if s.worth_it_if == "target" else None

    def holds(o: Outcome) -> bool:
        return o.kept_minor >= 0 if target is None else spend < target * o.sales

    if not views:
        text, tone = "The ads did not run", "unknown"
    elif target is None and expected.kept_minor is None:
        text, tone = "Enter what one sale costs you to see if the ads pay", "unknown"
    else:
        yes, no = (("The ads pay for themselves", "The ads lose money") if target is None else
                   ("Each sale costs less than your target", "Each sale costs more than your target"))
        if holds(low):
            text, tone = f"{yes}, even at your low guesses", "good"
        elif holds(expected):
            text, tone = f"{yes} at the rates you expect, but not at your low guesses", "mixed"
        elif holds(high):
            text, tone = f"{no} at the rates you expect", "bad"
        else:
            text, tone = f"{no}, even at your high guesses", "bad"
    if s.goal == "sign_ups":
        text = text.replace("sale", "sign-up")
    return Verdict(text=text, tone=tone, low=low, expected=expected, high=high,
                   needed_return=needed, break_even_purchase_rate=break_even)
