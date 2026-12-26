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
from tests.studio import TRAIL_REPORT, trail_report

ROOT = Path(__file__).parents[1]
EXAMPLE = (ROOT / "examples" / "scenario_trail_shoe.json").read_text(encoding="utf-8")
STARTER = json.loads((ROOT / "socio_sim" / "data" / "starters" / "trail_shoe.json").read_text(encoding="utf-8"))


def simulated(s, **options):
    c = compile_scenario(s)
    return c, run_and_analyze(c.config, write=False, campaigns_fn=c.campaigns, **options)


def told(s, run):
    c, a = run
    return build_report(s, c, a, real_size_results(a.result, s, c))


def report(s, **options):
    return told(s, simulated(s, **options))


def stored(run):
    """The starter with 300 people: the same run as the example, which has no product cost."""
    s = Scenario.model_validate(STARTER | {"run": {"simulated_people": 300}})
    assert compile_scenario(s).config == run[0].config
    return told(s, run)


def small(**changes):
    """100 people for one week, which takes about two seconds."""
    return Scenario.model_validate({
        "name": "Small", "currency": "USD", "products": [{"name": "Shoe", "price_minor": 5000}],
        "audience": {"people": 10_000},
        "campaigns": [{"budget_minor": 25_000, "weeks": 1}], "run": {"simulated_people": 100}} | changes)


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
    seen = trail.campaigns[0].exposure.seen
    assert most.person == seen.index(112)
    for v in trail.visits:
        assert v.shown > 0 and v.ads_seen_in_run == seen[v.person]
    # The mockup's own copy of the buyer's visit.
    text = (ROOT / "docs/superpowers/specs/mockups/2026-12-24-studio/data.js").read_text(encoding="utf-8")
    copied = json.loads(re.search(r"window\.RUN=(.*);", text)[1])["visits"][0]
    assert copied["person"] == 97 and copied["shown"] == bought.shown
    items = trail.feed.visits[trail.visits.index(bought)][:9]
    assert [i.get("id") for i in copied["items"]] == [i.post for i in items]
    for old, new in zip(copied["items"], items, strict=True):
        if new.post:
            p = trail.feed.posts[new.post]
            assert (old["by"], old["topic"], old["likes"], old["ago"]) == (p.by, p.topic, p.likes, bought.hour - p.hour)
            assert p.of is not None or old["media"] == p.media      # someone else's post is shown as it was


# Every person and every day

def test_the_people_agree_with_the_counts(trail):
    c, x = trail.campaigns[0], trail.campaigns[0].exposure
    assert {len(n) for n in (trail.people.age, trail.people.interest, x.group, x.seen, x.clicked, x.bought)} == {300}
    groups = Counter(x.group)
    assert (groups["free"], groups["none"], groups["saw"]) == (c.kept_ad_free, c.never_came_across, 228) == (44, 17, 228)
    assert max(x.seen) == c.most_seen == 112
    assert sum(x.seen) * trail.people_each == pytest.approx(c.views)
    for group, seen, clicked, bought in zip(x.group, x.seen, x.clicked, x.bought, strict=True):
        assert (seen > 0) == (group == "saw") and bought <= clicked <= seen
    assert sum(x.bought) > 0
    could = Counter(a for a, g in zip(trail.people.age, x.group) if g in ("none", "saw"))
    assert x.could_by_age == [could[a] for a in range(6)] and sum(x.could_by_age) == 245
    assert sum(b.views_share for b in c.often) == pytest.approx(1)


def test_days_add_up_to_the_campaign(trail):
    c, x = trail.campaigns[0], trail.campaigns[0].exposure
    assert {len(n) for n in (x.views, x.first, x.spend_minor, x.saw_by_age, x.views_by_age)} == {28}
    assert (sum(x.views), sum(x.first), sum(x.spend_minor)) == (c.views, c.saw, c.spend_minor) == (
        620_000, 38_000, 499_923)
    assert min(x.views + x.first + x.spend_minor) >= 0


def test_the_last_day_by_age_is_the_whole_run(trail):
    x = trail.campaigns[0].exposure
    saw, views = Counter(), Counter()
    for age, n in zip(trail.people.age, x.seen, strict=True):
        saw[age] += n > 0
        views[age] += n
    assert x.saw_by_age[-1] == [saw[a] for a in range(6)]
    assert x.views_by_age[-1] == [views[a] for a in range(6)]
    for days in (x.saw_by_age, x.views_by_age):
        assert all(a <= b for day, after in zip(days, days[1:]) for a, b in zip(day, after))


def test_most_by_day_and_repeats_agree_with_a_plain_count(trail, trail_run):
    x = trail.campaigns[0].exposure
    hours = {}
    for e in trail_run[1].result.log.by_kind("ad_auction"):
        if e["data"]["campaign_id"] == "c0" and "price" in e["data"]:
            hours.setdefault(e["actor_id"], []).append(e["tick"])
    firsts = sorted(min(h) for h in hours.values())
    assert x.most_by_day == firsts[len(firsts) * 3 // 4 - 1] // 24 + 1        # 228 people: the 171st
    later = [h for h in sum(hours.values(), []) if h >= x.most_by_day * 24]
    new = [h for h in firsts if h >= x.most_by_day * 24]
    assert x.repeats_after == pytest.approx(1 - len(new) / len(later))


def test_a_day_is_its_real_size_when_a_campaign_outlasts_the_simulation():
    """8 weeks are simulated as 4 and scaled up. The days show the 4, not twice as much a day."""
    r = report(small(campaigns=[{"budget_minor": 25_000, "weeks": 1}, {"budget_minor": 200_000, "weeks": 8}]),
               verify_replay=False)
    short, long = (c.exposure for c in r.campaigns)
    assert len(short.views) == len(long.views) == 28
    assert sum(short.views) == r.campaigns[0].views > 0 and set(short.views[7:]) == {0}
    assert short.saw_by_age[-1] == short.saw_by_age[6]
    assert sum(long.views) * 2 == pytest.approx(r.campaigns[1].views, abs=2)
    assert sum(long.spend_minor) * 2 == pytest.approx(r.campaigns[1].spend_minor, abs=2)
    assert sum(long.first) == r.campaigns[1].saw


def test_the_stored_report_is_up_to_date(trail_run):
    """If this fails after a change you meant: python -m tests.test_report"""
    def rounded(x):
        if isinstance(x, dict):
            return {k: rounded(v) for k, v in x.items()}
        return [rounded(v) for v in x] if isinstance(x, list) else float(f"{x:.9g}") if isinstance(x, float) else x
    assert rounded(trail_report()) == rounded(stored(trail_run).model_dump(mode="json"))


# What the document itself promises

def test_report_survives_json(trail):
    assert Report.model_validate_json(trail.model_dump_json()) == trail


def test_the_plan_inside_still_knows_what_was_entered(trail):
    again = Report.model_validate_json(trail.model_dump_json()).scenario
    assert again == read_scenario(EXAMPLE)
    assert again.model_dump(exclude_unset=True) == json.loads(EXAMPLE)


def test_report_of_3000_people_is_small(trail):
    x = trail.campaigns[0].exposure
    people = {k: v * 10 for k, v in trail.people.model_dump().items()}
    each = {k: getattr(x, k) * 10 for k in ("group", "seen", "clicked", "bought")}
    large = trail.model_dump() | {"people": people, "campaigns": [
        trail.campaigns[0].model_dump() | {"exposure": x.model_dump() | each}]}
    assert len(trail.model_dump_json()) < 200_000
    assert len(Report.model_validate(large).model_dump_json()) < 400_000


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
    for c, ages in ((first, (1, 2)), (second, (3, 4, 5))):
        assert sum(c.exposure.seen) * two.people_each == pytest.approx(c.views)
        for age, group in zip(two.people.age, c.exposure.group, strict=True):
            assert (group == "out") == (age not in ages)
    assert two.plan.expected.sales_value_minor == sum(
        c.verdict.expected.sales_value_minor for c in two.campaigns)


def test_rival_ads_are_shown_as_rivals_and_never_counted_as_yours(two):
    ads = [two.feed.cards[x.card] for v in two.feed.visits for x in v if x.card is not None]
    assert ads and {(c.whose, c.by) for c in ads} <= {("yours", "Shoe"), ("yours", "Sock"), ("rival", "Rival")}
    yours = sum(sum(c.exposure.seen) for c in two.campaigns)
    assert yours < two.feed.views * two.shares.ads          # the rest were the rival's
    assert any(i.path == "" and i.label == "Rivals" and i.source == "assumption" for i in two.inputs)


def test_plan_without_ads_still_builds_a_report():
    r = report(small(campaigns=[{"budget_minor": 0, "weeks": 1}]), verify_replay=False)
    c = r.campaigns[0]
    assert (c.views, c.saw, c.most_seen, c.median_seen, c.top_fifth_share) == (0, 0, 0, 0, None)
    assert c.why_no_views == "no budget" and r.visits == []
    assert c.price_per_thousand_minor is None and c.beside_harmful is None
    assert sum(b.people for b in c.often) == c.never_came_across
    assert set(c.exposure.group) <= {"out", "free", "none"} and set(c.exposure.views) == {0}
    assert c.exposure.most_by_day is c.exposure.repeats_after is None
    assert r.plan.tone == "unknown" and r.shares.ads == 0
    assert Report.model_validate_json(r.model_dump_json()) == r


def test_more_than_300_people_are_all_there():
    r = report(small(run={"simulated_people": 400}), verify_replay=False)
    c, groups = r.campaigns[0], Counter(r.campaigns[0].exposure.group)
    assert r.simulated_people == len(r.people.age) == groups.total() == 400
    assert c.kept_ad_free + sum(b.people for b in c.often) == 400 - groups["out"] == round(c.match / r.people_each)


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


if __name__ == "__main__":
    run = simulated(read_scenario(EXAMPLE), verify_replay=False)
    TRAIL_REPORT.write_text(stored(run).model_dump_json() + "\n", encoding="utf-8", newline="\n")
