"""No dead controls: moving any control from low to high must move, in the
expected direction and for every seed, a result the user can see: in the
scenario's results, in the run report, or on the posts and ads themselves.

A failing case means the control, or what is believed about it, is wrong. Find
out which. Do not flip a direction or drop a case to get a pass.
"""

import json
import operator
import os
import re
from concurrent.futures import ProcessPoolExecutor
from copy import deepcopy
from dataclasses import dataclass, field

import pytest

from socio_sim.analytics.metrics import summarize_run
from socio_sim.config import HARMFUL_CATEGORIES, _default_base_rates
from socio_sim.engine import Simulation
from socio_sim.scenario import Scenario, iter_controls
from socio_sim.scenario.compile import compile_scenario
from socio_sim.scenario.feed import cards_of
from socio_sim.scenario.judge import judge_plan, lead_figure
from socio_sim.scenario.results import real_size_results

SEEDS = (1, 2, 3)
DIRECTIONS = {"up": operator.lt, "down": operator.gt, "changes": operator.ne}
AMPLE = 10**8       # more than the ads can use, in cents
TIGHT = 4_000       # runs out within the week

#: One campaign and one equal rival for a week, both with money to spare.
BASE = {
    "name": "Base", "currency": "USD", "products": [{"name": "Shoe", "price_minor": 5_000}],
    "audience": {"people": 10_000}, "platform": {}, "ads": {},
    "campaigns": [{"budget_minor": AMPLE, "weeks": 1, "market_cpm_minor": 800}],
    "rivals": [{"name": "Rival", "budget_minor": AMPLE}],
    "run": {"simulated_people": 400}}

EU = {"audience.places": ["EU"]}
#: Ad results need few people: every one of them sees ads.
FEW = {"run.simulated_people": 100}
NO_HARM = dict.fromkeys(HARMFUL_CATEGORIES, 0)


@dataclass(frozen=True)
class Case:
    path: str
    low: object
    high: object
    watch: str
    direction: str
    given: dict = field(default_factory=dict)
    note: str = ""

    @property
    def id(self) -> str:
        return self.path + self.note

    def moved(self, a, b) -> bool:
        return DIRECTIONS[self.direction](a, b)

    def scenarios(self, value) -> list[str]:
        """This case with the control at `value`: one scenario file per seed."""
        return [_file({"run.random_seed": seed} | self.given | {self.path: value})
                for seed in SEEDS]


def _file(settings: dict) -> str:
    doc = deepcopy(BASE)
    for path, value in settings.items():
        *parts, last = re.sub(r"\[\]", ".0", path).split(".")
        at = doc
        for p in parts:
            at = at[int(p)] if p.isdigit() else at[p]
        at[last] = value
    return json.dumps(doc, sort_keys=True)


def ads(path, low, high, watch, direction, **more) -> Case:
    return Case(path, low, high, watch, direction, FEW | more.pop("given", {}), **more)


CASES = [
    # Audience
    Case("audience.places", ["US"], ["EU"], "harmful views", "down"),
    ads("audience.people", 10_000, 100_000, "ad views", "up"),
    ads("audience.ages", ["18-24", "25-34", "35-49", "50-64", "65+"], ["25-34"], "ad views", "down"),
    ads("audience.interests", [], ["sports"], "ad views", "down"),
    Case("audience.connection_style", "social_network", "communities", "median connections", "changes"),
    Case("audience.connections", 4, 24, "median connections", "up"),
    Case("audience.friends_know", 0, 1, "clustering", "up"),
    Case("audience.connection_change", "never", "quickly", "ties", "changes"),
    Case("audience.leaving_monthly", 0, 0.8, "post views", "down"),
    # Platform
    Case("platform.harmful_level", "low", "high", "harmful views", "up"),
    # The other types stay at zero: with them, one widely shared post of another
    # type can hide the change.
    *(Case("platform.harmful_shares", NO_HARM, NO_HARM | {t: 4 * _default_base_rates()[t]},
           "harmful views", "up", note=f" {t}") for t in HARMFUL_CATEGORIES),
    Case("platform.ai_share", 0, 0.5, "posts marked AI-made", "up"),
    Case("platform.flag_precision", 0.6, 0.99, "moderation precision", "up", EU),
    Case("platform.flag_recall", 0.5, 0.99, "harmful views", "down", EU),
    Case("platform.reviewer_accuracy", 0.5, 1, "harmful views", "down", EU),
    Case("platform.review_delay_hours", 0, 48, "harmful views", "up", EU),
    # Only wrong removals are at stake, so there must be enough of them.
    Case("platform.appeals_reversed", 0, 1, "appeals granted", "up",
         EU | {"platform.harmful_level": "high", "platform.flag_precision": 0.3}),
    Case("platform.feed_order", "personalized", "random", "engagements", "changes"),
    Case("platform.eu_opt_out", 0, 0.9, "engagements", "changes", EU),
    Case("platform.posts_per_visit", 5, 50, "post views", "up"),
    # Ad rules
    ads("ads.label_ads", False, True, "disclosure", "changes"),
    ads("ads.kept_ad_free", 0.05, 0.5, "ad views", "down"),
    ads("ads.daily_limit", 1, 12, "ad views", "up"),
    # Products and campaigns
    ads("products[].category", "retail", "online_shop", "ad clicks", "up"),
    ads("products[].price_minor", 5_000, 20_000, "return on spend", "up"),
    ads("products[].weekly_sales", 0, 5_000, "normal sales", "up"),
    ads("campaigns[].product", 0, 1, "return on spend", "up", given={"products": [
        {"name": "Cheap", "price_minor": 5_000}, {"name": "Dear", "price_minor": 20_000}]}),
    ads("campaigns[].budget_minor", TIGHT, 4 * TIGHT, "ad views", "up"),
    ads("campaigns[].budget_is", "total", "per_day", "spend", "up",
        given={"campaigns[].budget_minor": TIGHT}),
    ads("campaigns[].weeks", 1, 2, "normal sales", "up", given={"products[].weekly_sales": 5_000}),
    ads("campaigns[].market_cpm_minor", 800, 3_200, "ad views", "down",
        given={"campaigns[].budget_minor": TIGHT}),
    ads("campaigns[].max_cpm_minor", 400, 1_600, "ad views", "up"),
    ads("campaigns[].click_rate", 0.01, 0.04, "return on spend", "up"),
    ads("campaigns[].purchase_rate", 0.05, 0.2, "return on spend", "up"),
    # The verdict
    ads("goal", "sales", "known", "lead figure", "changes"),
    # About $30 left from each of 10 sales, against $250 of ads: enough, but not at the low guesses.
    ads("worth_it_if", "pays", "target", "verdict", "changes",
        given={"products[].unit_cost_minor": 2_000, "target_cost_minor": 100_000}),
    ads("target_cost_minor", 100, 100_000, "verdict", "changes", given={"worth_it_if": "target"}),
    ads("products[].unit_cost_minor", 1_000, 4_000, "left after ads", "down"),
    ads("campaigns[].click_rate_low", 0.001, 0.005, "low sales", "up"),
    ads("campaigns[].click_rate_high", 0.01, 0.05, "high sales", "up"),
    ads("campaigns[].purchase_rate_low", 0.01, 0.04, "low sales", "up"),
    ads("campaigns[].purchase_rate_high", 0.06, 0.2, "high sales", "up"),
    ads("campaigns[].only_ages", [], ["25-34"], "ad views", "down"),
    ads("campaigns[].only_interests", [], ["sports"], "ad views", "down"),
    # Rivals
    ads("rivals[].budget_minor", 0, AMPLE, "ad views", "down"),
    ads("rivals[].max_cpm_minor", 400, 3_200, "ad views", "down",
        given={"campaigns[].max_cpm_minor": 1_600}),
    # How the ads look
    ads("business", "Hill & Co", "Stone & Co", "ads as shown", "changes"),
    ads("products[].kind", "ship", "service", "ads as shown", "changes"),
    ads("products[].looks", "a red shoe", "a blue shoe", "ads as shown", "changes"),
    ads("products[].words", "Hill", "Stone", "ads as shown", "changes"),
    ads("campaigns[].headline", "Old", "New", "ads as shown", "changes"),
    ads("campaigns[].text", "Old", "New", "ads as shown", "changes"),
    ads("campaigns[].button", "shop", "learn", "ads as shown", "changes"),
    ads("rivals[].sells", "shoes", "boots", "ads as shown", "changes"),
    # The run
    Case("run.simulated_people", 100, 400, "posts", "up"),
    Case("run.random_seed", 1, 2, "event fingerprint", "changes"),
]


def _outcome(scenario_file: str) -> dict:
    """Every watched result of one run."""
    s = Scenario.model_validate_json(scenario_file)
    c = compile_scenario(s)
    result = Simulation(c.config, campaigns=c.campaigns(c.config)).run(write=False)
    seen = summarize_run(result)
    real = real_size_results(result, s, c)
    verdict = judge_plan(s, real)
    yours, measured = real["campaigns"][0], seen["ads"]["c0"]
    return {
        "harmful views": seen["harmful_exposure"]["rate"],
        "moderation precision": seen["moderation"]["precision"],
        "appeals granted": seen["appeals"]["granted_rate"],
        "post views": seen["n_impressions"] - seen["brand_safety"]["ad_views"],
        "posts": seen["n_posts"],
        "posts marked AI-made": sum(e["data"]["ai_generated"] for e in result.log.by_kind("post")),
        "engagements": seen["n_engagements"],
        "median connections": seen["graph"]["degree_median"],
        "clustering": seen["graph"]["clustering"],
        "ties": seen["graph"]["m"],
        "ad views": yours["views"],
        "ad clicks": yours["clicks"],
        "spend": yours["spend_minor"],
        "return on spend": yours["return_on_spend"],
        "lead figure": lead_figure(s, real),
        "verdict": verdict.text,
        "left after ads": verdict.expected.kept_minor,
        "low sales": verdict.low.sales,
        "high sales": verdict.high.sales,
        # What the simulation sells, not the entered number repeated.
        "normal sales": sum(e["data"]["campaign_id"] == "c0"
                            for e in result.log.by_kind("organic_conversion")),
        "disclosure": [measured["disclosure_present"], measured["ftc_disclosure_inserted"]],
        "ads as shown": [c.model_dump() for c in cards_of(s)],
        "event fingerprint": result.log.stream_hash()}


@pytest.fixture(scope="module")
def results(request) -> dict:
    """Case id -> (low values, high values), one value per seed. Runs the
    selected cases side by side, and equal scenarios once."""
    cases = [i.callspec.params["case"] for i in request.session.items
             if "case" in getattr(getattr(i, "callspec", None), "params", {})]
    files = sorted({f for c in cases for v in (c.low, c.high) for f in c.scenarios(v)})
    with ProcessPoolExecutor(min(8, max(1, os.cpu_count() - 1))) as pool:
        outcome = dict(zip(files, pool.map(_outcome, files)))
    return {c.id: tuple([outcome[f][c.watch] for f in c.scenarios(v)] for v in (c.low, c.high))
            for c in cases}


def test_every_control_has_a_case():
    # Names only appear beside results; test_scenario_run.py covers currency. The repeat
    # check is not part of the simulation; test_studio_jobs.py covers it.
    exempt = {"name", "currency", "products[].name", "rivals[].name", "run.repeat_check"}
    assert {p for p, _ in iter_controls()} - exempt == {c.path for c in CASES}


def test_how_an_ad_looks_never_changes_the_run():
    controls = dict(iter_controls())
    looks = [c for c in CASES if controls[c.path].looks]
    assert len(looks) == 8
    for case in looks:
        a, b = (compile_scenario(Scenario.model_validate_json(case.scenarios(v)[0])) for v in (case.low, case.high))
        assert a == b, case.path


@pytest.mark.parametrize("case", CASES, ids=lambda c: c.id)
def test_moving_the_control_changes_what_the_user_sees(case, results):
    low, high = results[case.id]
    assert all(case.moved(a, b) for a, b in zip(low, high)), (case.watch, low, high)
