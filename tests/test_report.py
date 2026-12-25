"""The one document behind every result page."""

import json
import re
from collections import Counter
from pathlib import Path

import pytest

from socio_sim.pipeline import run_and_analyze
from socio_sim.scenario import Scenario
from socio_sim.scenario.compile import compile_scenario
from socio_sim.scenario.definition import read_scenario
from socio_sim.scenario.report import Report, build_report, plan_hash
from socio_sim.scenario.results import real_size_results

ROOT = Path(__file__).parents[1]
EXAMPLE = (ROOT / "examples" / "scenario_trail_shoe.json").read_text(encoding="utf-8")


def report(s, **options):
    c = compile_scenario(s)
    a = run_and_analyze(c.config, write=False, campaigns_fn=c.campaigns, **options)
    return build_report(s, c, a, real_size_results(a.result, s, c))


def small(**changes):
    """100 people for one week, which takes about two seconds."""
    return Scenario.model_validate({
        "name": "Small", "currency": "USD", "products": [{"name": "Shoe", "price_minor": 5000}],
        "audience": {"people": 10_000},
        "campaigns": [{"budget_minor": 25_000, "weeks": 1}], "run": {"simulated_people": 100}} | changes)


@pytest.fixture(scope="module")
def trail():
    return report(read_scenario(EXAMPLE), verify_replay=False)


@pytest.fixture(scope="module")
def two():
    """Two campaigns, one for each half of the ages, and a rival."""
    return report(small(
        products=[{"name": "Shoe", "price_minor": 5000, "unit_cost_minor": 2000},
                  {"name": "Sock", "price_minor": 900, "unit_cost_minor": 300}],
        campaigns=[{"budget_minor": 25_000, "weeks": 1, "only_ages": ["18-24", "25-34"]},
                   {"product": 1, "budget_minor": 25_000, "weeks": 1,
                    "only_ages": ["35-49", "50-64", "65+"]}],
        rivals=[{"name": "Rival", "budget_minor": 25_000}]))


# The approved mockup shows this very run

def test_trail_shoe_matches_the_mockup(trail):
    c, e = trail.campaigns[0], trail.evidence
    assert (c.kept_ad_free, c.never_came_across, c.most_seen, c.median_seen) == (44, 17, 112, 8)
    assert round(c.saw / trail.people_each) == 228 and round(c.top_fifth_share, 2) == .63
    assert sum(b.people for b in c.often) == 245 and round(c.beside_harmful.share, 3) == .073
    assert (c.views, c.spend_minor, c.price_per_thousand_minor) == (620_000, 499_923, 806)
    assert (c.in_audience, c.match, c.could_see, c.saw) == (50_000, 48_167, 40_833, 38_000)
    assert e.events == 147_078 and not c.ad_free.can_tell
    m = e.moderation
    assert (m.harmful, m.flagged, m.removed_at_once, m.removed_in_all, m.removed_by_mistake) == (
        226, 178, 61, 70, 5)
    assert [a.harmful for a in e.by_age] == [5, 42, 82, 52, 39, 6]
    assert [a.missed and round(a.missed, 2) for a in e.by_age] == [None, .67, .71, .77, .59, None]


def test_trail_shoe_visits_are_the_mockups(trail):
    middle, bought, most = trail.visits
    assert (bought.person, bought.hour, bought.why) == (97, 119, "bought")
    assert (middle.why, most.why, most.ads_seen_in_run) == ("middle", "most", 112)
    assert most.person == min(p.id for p in trail.crowd if p.seen == 112)
    for v in trail.visits:
        assert 0 < len(v.items) <= 9 and v.shown >= len(v.items)
        assert any(i.kind == "ad" for i in v.items)
        assert v.ads_seen_in_run == trail.crowd[v.person].seen
    # The mockup's own copy of the buyer's visit.
    text = (ROOT / "docs/superpowers/specs/mockups/2026-12-24-studio/data.js").read_text(encoding="utf-8")
    copied = json.loads(re.search(r"window\.RUN=(.*);", text)[1])["visits"][0]
    assert copied["person"] == 97 and copied["shown"] == bought.shown
    assert [i.get("id") for i in copied["items"]] == [
        None if i.kind == "ad" else i.id for i in bought.items]
    for old, new in zip(copied["items"], bought.items, strict=True):
        if new.kind == "post":
            assert (old["by"], old["topic"], old["media"], old["likes"], old["views"], old["ago"]) == (
                new.by, new.topic, new.media, new.likes, new.views, new.hours_ago)


def test_the_crowd_agrees_with_the_counts(trail):
    c = trail.campaigns[0]
    assert [p.id for p in trail.crowd] == list(range(300))
    assert sum(p.kept_ad_free for p in trail.crowd) == c.kept_ad_free
    assert sum(p.seen > 0 for p in trail.crowd) == 228
    assert sum(p.seen for p in trail.crowd) * trail.people_each == pytest.approx(c.views)
    assert not any(p.seen for p in trail.crowd if p.kept_ad_free or not p.matches)
    assert sum(b.views_share for b in c.often) == pytest.approx(1)


# What the document itself promises

def test_report_survives_json(trail):
    assert Report.model_validate_json(trail.model_dump_json()) == trail


def test_the_plan_inside_still_knows_what_was_entered(trail):
    again = Report.model_validate_json(trail.model_dump_json()).scenario
    assert again == read_scenario(EXAMPLE)
    assert again.model_dump(exclude_unset=True) == json.loads(EXAMPLE)


def test_report_is_small(trail):
    assert len(trail.model_dump_json()) < 200_000


def test_every_number_nobody_entered_is_marked_as_ours_or_the_studys(trail):
    source = {i.path: i.source for i in trail.inputs}
    entered = {path for path, where in source.items() if where == "entered"}
    assert entered == {"products.0.name", "products.0.price_minor", "products.0.weekly_sales",
                       "audience.places", "audience.people", "campaigns.0.product",
                       "campaigns.0.budget_minor", "campaigns.0.budget_is", "campaigns.0.weeks",
                       "currency"}
    assert {path for path, where in source.items() if where == "study"} == {
        "campaigns.0.click_rate", "campaigns.0.click_rate_low", "campaigns.0.click_rate_high"}
    value = {i.path: i.value for i in trail.inputs}
    assert (value["campaigns.0.market_cpm_minor"], value["campaigns.0.purchase_rate"]) == (800, .05)
    assert value["platform.flag_recall"] == .85 and source["platform.flag_recall"] == "assumption"
    assert "products.0.unit_cost_minor" not in value          # not known, so nothing to show
    assert all(i.label and i.value is not None for i in trail.inputs)
    notes = {i.path: i.note for i in trail.inputs}
    assert "15 large US Facebook ad campaigns" in notes["campaigns.0.click_rate"]
    assert notes["campaigns.0.purchase_rate"].startswith("5% of clicks lead to a sale")


def test_rates_entered_by_the_user_are_theirs():
    s = small(campaigns=[{"budget_minor": 25_000, "weeks": 1, "market_cpm_minor": 900,
                          "click_rate": .01, "click_rate_low": .005, "click_rate_high": .02,
                          "purchase_rate": .03, "purchase_rate_low": .01}])
    source = {i.path.rsplit(".")[-1]: i.source for i in report(s, verify_replay=False).inputs}
    assert [source[k] for k in ("market_cpm_minor", "click_rate", "click_rate_low", "click_rate_high",
                                "purchase_rate", "purchase_rate_low")] == ["entered"] * 6
    assert source["purchase_rate_high"] == "assumption"


def test_plan_hash_ignores_name_seed_and_size_but_not_budget():
    s = small()
    same = small(name="Other", run={"simulated_people": 300, "random_seed": 7})
    written_out = Scenario.model_validate(s.model_dump())       # every default spelled out
    assert plan_hash(s) == plan_hash(same) == plan_hash(written_out)
    assert plan_hash(s) != plan_hash(small(campaigns=[{"budget_minor": 25_001, "weeks": 1}]))


# Other plans

def test_two_campaigns_are_counted_apart(two):
    first, second = two.campaigns
    assert (first.product, second.product) == ("Shoe", "Sock")
    assert first.match + second.match <= first.in_audience == 10_000
    assert first.saw > 0 and second.saw > 0
    seen = Counter()
    for p in two.crowd:
        seen["young" if p.age in (1, 2) else "older"] += p.seen
    assert seen["young"] * two.people_each == pytest.approx(first.views)
    assert seen["older"] * two.people_each == pytest.approx(second.views)
    assert two.plan.expected.sales_value_minor == sum(
        c.verdict.expected.sales_value_minor for c in two.campaigns)


def test_rival_ads_are_shown_as_rivals_and_never_counted_as_yours(two):
    kinds = Counter(i.kind for v in two.visits for i in v.items)
    assert set(kinds) <= {"post", "ad", "rival"}
    assert any(i.path == "" and i.label == "Rivals" and i.source == "assumption" for i in two.inputs)


def test_plan_without_ads_still_builds_a_report():
    r = report(small(campaigns=[{"budget_minor": 0, "weeks": 1}]), verify_replay=False)
    c = r.campaigns[0]
    assert (c.views, c.saw, c.most_seen, c.median_seen, c.top_fifth_share) == (0, 0, 0, 0, None)
    assert c.why_no_views == "no budget" and r.visits == []
    assert c.price_per_thousand_minor is None and c.beside_harmful is None
    assert sum(b.people for b in c.often) == c.never_came_across
    assert r.plan.tone == "unknown" and r.shares.ads == 0
    assert Report.model_validate_json(r.model_dump_json()) == r


def test_crowd_of_400_is_300_people_and_its_counts_cover_all():
    r = report(small(run={"simulated_people": 400}), verify_replay=False)
    ids = [p.id for p in r.crowd]
    assert len(ids) == 300 and ids[0] == 0 and ids[-1] > 395 and ids == sorted(set(ids))
    c = r.campaigns[0]
    assert r.simulated_people == 400
    assert c.kept_ad_free + sum(b.people for b in c.often) == round(c.match / r.people_each) > 300


def test_repeat_check_is_reported(two, trail):
    assert two.evidence.repeat.checked and two.evidence.repeat.same
    assert two.evidence.repeat.why_not is None
    assert not trail.evidence.repeat.checked and trail.evidence.repeat.same is None


def test_event_sample_has_up_to_three_of_each_kind_in_order(trail):
    sample = trail.evidence.sample
    kinds = Counter(e.kind for e in sample)
    assert max(kinds.values()) == 3 and {"post", "ad_auction", "ad_click", "moderation"} <= set(kinds)
    assert [e.hour for e in sample] == sorted(e.hour for e in sample)
    assert all(e.person is None or 0 <= e.person < 300 for e in sample)
