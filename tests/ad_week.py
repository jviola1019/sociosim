"""A week of ads without the rest of the simulation: people come and go, see ads,
click and buy. Shared by the tests on ad prices, spending and sales."""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from socio_sim.ads.auction import AdSystem
from socio_sim.ads.campaigns import Campaign
from socio_sim.agents.personas import Personas
from socio_sim.agents.state import AgentState
from socio_sim.config import RunConfig
from socio_sim.logs.events import EventLog
from socio_sim.policy.engine import PolicyEngine
from socio_sim.rng import SeedTree


def camp(cid: str, budget: float = 1e6, **inputs) -> Campaign:
    """`bid` is the old pricing input; market prices ignore it."""
    return Campaign(id=cid, advertiser=cid.upper(), bid=0.01, budget=budget, **inputs)


def run_ads(campaigns: list[Campaign], *, seed: int = 1, people: int = 1000,
            ticks: int = 168) -> AdSystem:
    """The finished ad system; its events are in `.log`."""
    cfg = RunConfig.test(root_seed=seed, n_agents=people, n_ticks=ticks, jurisdictions=("US",))
    tree = SeedTree(seed)
    personas = Personas.sample(people, np.ones(people), tree.generator("agents"), cfg.n_topics)
    ads = AdSystem(cfg, campaigns, personas, AgentState.init(people, cfg.n_topics),
                   PolicyEngine(cfg.jurisdictions, ftc_enabled=cfg.ftc_enabled), EventLog(),
                   tree.generator("ads"))
    visits = tree.generator("activity")
    for tick in range(ticks):
        if tick % 24 == 0:
            ads.state.reset_daily_counters()
            for person in range(people):
                ads.simulate_baseline(person, tick)
        for person in np.flatnonzero(personas.active_mask(tick % 24, visits)):
            ad = ads.run_auction(int(person), tick)
            if ad:
                ads.simulate_response(int(person), ad, tick)
    return ads


@dataclass
class Week:
    views: int = 0
    clicks: int = 0
    spend: float = 0.0
    spend_by_day: list[float] = field(default_factory=lambda: [0.0] * 7)


def run_week(campaigns: list[Campaign], seed: int = 1) -> dict[str, Week]:
    log = run_ads(campaigns, seed=seed).log
    weeks = {c.id: Week() for c in campaigns}
    for e in log.by_kind("ad_auction"):
        if "price" in e["data"]:
            w = weeks[e["data"]["campaign_id"]]
            w.views += 1
            w.spend += e["data"]["price"]
            w.spend_by_day[e["tick"] // 24] += e["data"]["price"]
    for e in log.by_kind("ad_click"):
        weeks[e["data"]["campaign_id"]].clicks += 1
    return weeks
