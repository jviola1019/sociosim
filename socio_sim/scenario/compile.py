"""Turns a scenario into engine inputs: a sample of the real audience, seen for at
most four weeks, with every budget cut to the same share."""

from __future__ import annotations

from dataclasses import dataclass

from socio_sim.ads.campaigns import Campaign, campaigns_from_specs
from socio_sim.ads.markets import vertical_base_ctr
from socio_sim.config import (CATEGORIES, HARMFUL_CATEGORIES, RunConfig,
                              _default_base_rates)
from socio_sim.content.generate import TOPICS
from socio_sim.scenario.definition import (DEFAULT_CLICK_RATE, MARKET_CPM_USD_MINOR,
                                           AdCampaign, Audience, Scenario)
from socio_sim.scenario.money import to_major

MAX_WEEKS = 4                   # longer campaigns are simulated for this long, then scaled up
HOURS_PER_WEEK = 168
#: Scenario assumptions, recorded in scenario_assumptions.json.
HARMFUL_LEVEL = {"low": 0.5, "typical": 1.0, "high": 2.0}               # times the usual share
CONNECTION_CHANGE = {"never": 0.0, "slowly": 0.01, "quickly": 0.05}     # chance per person per day
FEED_ORDER = {"personalized": "personalized", "newest": "chronological", "random": "random"}
#: The engine cannot take a classifier that finds nothing; this one all but does.
ALMOST_ZERO = 1e-9


@dataclass(frozen=True)
class CompiledRun:
    config: RunConfig
    campaign_specs: tuple[dict, ...]    # yours first, then rivals; ids "c0", "c1", "r0"
    people_scale: float                 # real people per simulated person

    def campaigns(self, cfg: RunConfig) -> list[Campaign]:
        """Fresh campaigns for each run; pass as `campaigns_fn`."""
        return campaigns_from_specs(list(self.campaign_specs))


def longest_weeks(s: Scenario) -> int:
    return max(c.weeks for c in s.campaigns)


def total_budget_minor(c: AdCampaign) -> int:
    """The whole campaign's budget, at real size."""
    return c.budget_minor * (7 * c.weeks if c.budget_is == "per_day" else 1)


def market_cpm_minor(c: AdCampaign) -> int:
    return MARKET_CPM_USD_MINOR if c.market_cpm_minor is None else c.market_cpm_minor


def _targeting(a: Audience, only_ages: list[str], only_interests: list[str]) -> dict:
    ages = [x for x in a.ages if not only_ages or x in only_ages]
    # No interests chosen means any interest.
    interests = [x for x in TOPICS if (not a.interests or x in a.interests)
                 and (not only_interests or x in only_interests)]
    if not ages or not interests:
        raise ValueError("No one matches both the audience and 'Show only to'")
    targeting = {"age_groups": ages}
    if len(interests) < len(TOPICS):
        targeting["topics"] = [TOPICS.index(x) for x in interests]
    return targeting


def compile_scenario(s: Scenario) -> CompiledRun:
    a, p = s.audience, s.platform
    n = min(s.run.simulated_people, a.people)
    longest = max(s.campaigns, key=lambda c: c.weeks)

    def major(minor: int | None) -> float | None:
        return None if minor is None else float(to_major(minor, s.currency))

    def spec(cid: str, name: str, budget_minor: int, weeks: int, cpm_minor: int,
             max_cpm_minor: int | None, targeting: dict, **rest) -> dict:
        shown = min(weeks, MAX_WEEKS)
        return dict(
            id=cid, advertiser=name, bid=0.0,       # market prices replace the bid
            budget=major(budget_minor) * n / a.people * shown / weeks,
            active_ticks=shown * HOURS_PER_WEEK, market_cpm=major(cpm_minor),
            max_cpm=major(max_cpm_minor), targeting=targeting, **rest)

    specs = []
    for i, c in enumerate(s.campaigns):
        product = s.products[c.product]
        category_rate = vertical_base_ctr(product.category) if product.category else DEFAULT_CLICK_RATE
        specs.append(spec(
            f"c{i}", product.name, total_budget_minor(c), c.weeks, market_cpm_minor(c),
            c.max_cpm_minor, _targeting(a, c.only_ages, c.only_interests),
            base_ctr=category_rate if c.click_rate is None else c.click_rate,
            base_cvr=c.purchase_rate, conversion_value=major(product.price_minor),
            baseline_daily_rate=product.weekly_sales / 7 / a.people))
    for i, r in enumerate(s.rivals):
        # A rival buys the same views at the same market price as your longest campaign,
        # and keeps nobody ad-free: the comparison is about your ads.
        specs.append(spec(
            f"r{i}", r.name, r.budget_minor, longest.weeks, market_cpm_minor(longest),
            r.max_cpm_minor, _targeting(a, [], []),
            base_ctr=DEFAULT_CLICK_RATE, baseline_daily_rate=0.0, holdout_fraction=0.0))

    half = round(a.connections / 2)
    graph_kind, graph_params = (
        ("plc", {"m": half, "p": a.friends_know}) if a.connection_style == "social_network"
        else ("ws", {"k": 2 * half, "p": 1 - a.friends_know}))
    shares = _default_base_rates()
    shares |= {t: shares[t] * HARMFUL_LEVEL[p.harmful_level] for t in HARMFUL_CATEGORIES}
    shares |= p.harmful_shares | {"ai_generated": p.ai_share}
    change = CONNECTION_CHANGE[a.connection_change]

    config = RunConfig(
        n_agents=n, n_ticks=min(MAX_WEEKS, longest.weeks) * HOURS_PER_WEEK,
        root_seed=s.run.random_seed, jurisdictions=tuple(a.places),
        ftc_enabled="US" in a.places, ftc_compliance=s.ads.label_ads,
        feed_strategy=FEED_ORDER[p.feed_order], eu_optout_rate=p.eu_opt_out,
        feed_size=p.posts_per_visit, category_base_rates=shares,
        classifier_targets={cat: {"precision": p.flag_precision,
                                  "recall": max(p.flag_recall, ALMOST_ZERO)} for cat in CATEGORIES},
        ads_enabled=any(x["budget"] > 0 for x in specs),
        holdout_fraction=s.ads.kept_ad_free, ad_frequency_cap_per_day=s.ads.daily_limit,
        graph_kind=graph_kind, graph_params=graph_params, homophily_rewire_fraction=a.similarity,
        follow_rate=change, unfollow_rate=change,
        churn_rate=1 - (1 - a.leaving_monthly) ** (1 / 30),
        human_review_accuracy=p.reviewer_accuracy, human_review_delay_ticks=p.review_delay_hours,
        appeal_grant_fp_rate=p.appeals_reversed).validate()
    return CompiledRun(config, tuple(specs), a.people / n)
