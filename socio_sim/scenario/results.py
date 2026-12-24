"""Simulated figures at the size of the real business, in its own currency."""

from __future__ import annotations

from socio_sim.ads.campaigns import Campaign
from socio_sim.ads.measure import measure_campaign
from socio_sim.engine import RunResult
from socio_sim.scenario.compile import (MAX_WEEKS, CompiledRun, longest_weeks,
                                        market_cpm_minor, total_budget_minor)
from socio_sim.scenario.definition import AdCampaign, Scenario
from socio_sim.scenario.money import CURRENCIES


def real_size_results(result: RunResult, s: Scenario, c: CompiledRun) -> dict:
    """Clicks and sales are chances added up, so they can be fractions."""
    campaigns = []
    for entered, ran in zip(s.campaigns, result.campaigns):     # yours come before rivals
        m = measure_campaign(result.log, ran, result.ads, result.config.n_agents)
        scale = c.people_scale * entered.weeks / min(entered.weeks, MAX_WEEKS)
        product = s.products[entered.product]
        spend = round(m["spend"] * scale * 10 ** CURRENCIES[s.currency])
        ad_sales = m["expected_ad_sales"] * scale
        sales_value = round(ad_sales * product.price_minor)
        views = round(m["impressions"] * scale)
        campaigns.append({
            "product": product.name,
            "views": views,
            "clicks": m["expected_clicks"] * scale,
            "ad_sales": ad_sales,
            "spend_minor": spend,
            "sales_value_minor": sales_value,
            "return_on_spend": sales_value / spend if spend else None,
            "why_no_views": None if views else _why_no_views(result, entered, ran)})
    weeks = longest_weeks(s)
    return {"currency": s.currency, "campaigns": campaigns,
            "products": [{"name": p.name, "normal_sales": p.weekly_sales * weeks}
                         for p in s.products]}


def _why_no_views(result: RunResult, entered: AdCampaign, ran: Campaign) -> str:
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
