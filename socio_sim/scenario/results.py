"""Simulated figures at the size of the real business, in its own currency."""

from __future__ import annotations

from typing import Literal

from socio_sim.ads.campaigns import Campaign
from socio_sim.ads.measure import measure_campaign
from socio_sim.engine import RunResult
from socio_sim.scenario.click_rates import study_rates, typical_click_rate
from socio_sim.scenario.compile import (MAX_WEEKS, CompiledRun, longest_weeks,
                                        market_cpm_minor, total_budget_minor)
from socio_sim.scenario.definition import GUESS_SPREAD, AdCampaign, Scenario, rate_guesses
from socio_sim.scenario.money import CURRENCIES, to_major

RIVALS_NOTE = (
    "Rivals pay the market price of your longest campaign, run for as long, advertise to your "
    f"whole audience, and get a click on {typical_click_rate('other'):.2%} of views. "
    "This is our assumption, not a measurement.")


def real_size_results(result: RunResult, s: Scenario, c: CompiledRun) -> dict:
    """Clicks and sales are chances added up, so they can be fractions."""
    campaigns, reached = [], set()
    for entered, ran in zip(s.campaigns, result.campaigns):     # yours come before rivals
        m = measure_campaign(result.log, ran, result.ads, result.config.n_agents)
        scale = c.people_scale * entered.weeks / min(entered.weeks, MAX_WEEKS)
        product = s.products[entered.product]
        spend = round(m["spend"] * scale * 10 ** CURRENCIES[s.currency])
        ad_sales = m["expected_ad_sales"] * scale
        sales_value = round(ad_sales * product.price_minor)
        views = round(m["impressions"] * scale)
        saw = {e["actor_id"] for e in result.log.by_kind("ad_auction")
               if e["data"]["campaign_id"] == ran.id and "price" in e["data"]}
        reached |= saw
        campaigns.append({
            "product": product.name,
            "views": views,
            # In the weeks that were simulated: more weeks reach the same people again.
            "people_reached": round(len(saw) * c.people_scale),
            "clicks": m["expected_clicks"] * scale,
            "ad_sales": ad_sales,
            "spend_minor": spend,
            "sales_value_minor": sales_value,
            "return_on_spend": sales_value / spend if spend else None,
            "why_no_views": None if views else _why_no_views(result, entered, ran)})
    weeks = longest_weeks(s)
    return {"currency": s.currency, "assumed": assumed_numbers(s), "campaigns": campaigns,
            "people_reached": round(len(reached) * c.people_scale),
            "products": [{"name": p.name, "normal_sales": p.weekly_sales * weeks}
                         for p in s.products]}


def assumed_numbers(s: Scenario) -> list[str]:
    """One plain line for every number the results rest on that nobody entered."""
    lines = [note for c in s.campaigns for _, _, note in assumed_rates(s, c).values()]
    return list(dict.fromkeys(lines + ([RIVALS_NOTE] if s.rivals else [])))


def assumed_rates(s: Scenario, c: AdCampaign
                  ) -> dict[str, tuple[float, Literal["study", "assumption"], str]]:
    """What fills each price and rate this campaign leaves open: value, source, plain line."""
    own = "Use your own rate if you know it."
    found = {}
    if c.market_cpm_minor is None and s.currency == "USD":
        found["market_cpm_minor"] = market_cpm_minor(c), "assumption", (
            f"Ads cost {s.currency} {to_major(market_cpm_minor(c), s.currency)} per thousand views. "
            "This is our assumption, not a measured price. Marketing firms report averages "
            "from about $1 to $18. If you have an ad account, use its price.")
    category = s.products[c.product].category
    guesses = rate_guesses(c, category)

    def open_guesses(name: str) -> dict[str, float]:
        low, _, high = guesses[name]
        return {k: x for k, x in ((f"{name}_low", low), (f"{name}_high", high)) if getattr(c, k) is None}

    low, rate, high = guesses["click_rate"]
    if c.click_rate is None:
        rates = study_rates(category)
        by = {"online_shop": " by online shops", "retail": " by retailers", "other": ""}[category]
        found["click_rate"] = rate, "study", (
            f"{rate:.2%} of views get a click. This is the middle of "
            f"{len(rates)} large US Facebook ad campaigns{by} from 2015, which ranged from "
            f"{rates[0]:.2%} to {rates[-1]:.2%}. {own}")
    if rate:
        how = ("where the middle half of those campaigns starts and ends" if c.click_rate is None
               else "half and one and a half times your rate. That is how far the middle half of "
                    f"{len(study_rates('other'))} large US Facebook ad campaigns from 2015 spread")
        for name, x in open_guesses("click_rate").items():
            found[name] = x, "study", (
                f"Low and high guesses for clicks are {low:.2%} and {high:.2%} of views, {how}.")
    low, rate, high = guesses["purchase_rate"]
    ours = open_guesses("purchase_rate")
    if c.purchase_rate is None:
        line = (f"{rate:.0%} of clicks lead to a sale"
                + (f", with {low:.0%} and {high:.0%} as low and high guesses" if ours else "")
                + f". This is our assumption, not a measured rate. {own}")
        found["purchase_rate"] = rate, "assumption", line
    elif rate:
        a, b = GUESS_SPREAD["purchase_rate"]
        line = (f"Low and high guesses for sales are {low:.0%} and {high:.0%} of clicks, "
                f"{a} and {b} times your rate. This is our assumption, not a measured range.")
    if rate:
        found |= {name: (x, "assumption", line) for name, x in ours.items()}
    return found


NoViews = Literal[
    "no budget", "budget below the price of one view", "highest price below the market",
    "too few simulated people for a budget this small", "no simulated person matches",
    "everyone who matches is kept ad-free", "ads to these people are not allowed", "outbid by other ads"]


def _why_no_views(result: RunResult, entered: AdCampaign, ran: Campaign) -> NoViews:
    budget, cpm = total_budget_minor(entered), market_cpm_minor(entered)
    if budget == 0:
        return "no budget"
    if budget < cpm / 1000:
        return "budget below the price of one view"
    if entered.max_cpm_minor is not None and entered.max_cpm_minor < cpm:
        return "highest price below the market"
    if ran.initial_budget < ran.market_cpm / 1000:
        return "too few simulated people for a budget this small"
    matches = [e for e in result.log.by_kind("ad_opportunity")
               if e["data"]["campaign_id"] == ran.id]
    if not matches:
        return "no simulated person matches"
    chances = [e for e in matches if not e["data"]["holdout"]]
    if not chances:
        return "everyone who matches is kept ad-free"
    blocked = [e for e in result.log.by_kind("ad_auction")
               if e["data"]["campaign_id"] == ran.id and "blocked_rule" in e["data"]]
    if len(blocked) == len(chances):
        return "ads to these people are not allowed"
    return "outbid by other ads"
