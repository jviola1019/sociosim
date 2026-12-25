"""50 possible launches: what the low and high guesses mean for the result."""

import numpy as np
import pytest

from socio_sim.evidence import scenario_assumptions
from socio_sim.scenario.definition import rate_guesses
from socio_sim.scenario.launches import (DRAWS, GUESSES_HOLD, SEED_SPREAD, against, draw_rate,
                                         launches, what_if)
from socio_sim.scenario.report import inputs
from tests.test_judge import TRAIL, figures, trail

#: The run in docs/superpowers/specs/evidence/2026-12-25-launches, and one with twice the budget.
RUN = {"campaigns": [{"views": 624_500, "clicks": 4010.933601849587, "spend_minor": 500_000}]}
DOUBLE = {"campaigns": [{"views": 1_248_600, "clicks": 8221.6, "spend_minor": 999_990}]}
CLICK, BUY = (.0038, .0076, .0114), (.03, .05, .07)


def shoe(**changes):
    return trail(**{"unit_cost_minor": 5400} | changes)


def spent(minor, clicks=4010.93):
    return {"campaigns": [RUN["campaigns"][0] | {"spend_minor": minor, "clicks": clicks}]}


def values(f):
    return [x.value for x in f.shown]


# How the guesses are read

def test_a_quarter_of_the_rates_lies_beyond_each_guess():
    rates = draw_rate(0, *CLICK)
    assert len(rates) == DRAWS
    assert (rates < CLICK[0]).mean() == pytest.approx(.25, abs=.001)
    assert (rates > CLICK[2]).mean() == pytest.approx(.25, abs=.001)
    assert np.median(rates) == pytest.approx(CLICK[1], rel=.01)
    assert np.quantile(rates, [.1, .9]) == pytest.approx([.0020, .0164], abs=.0001)


def test_low_guess_of_zero_stops_one_launch_in_four():
    rates = draw_rate(0, 0, .0076, .0114)
    assert (rates == 0).mean() == pytest.approx(.25, abs=.001) and rates.min() == 0


def test_three_equal_guesses_leave_only_luck():
    assert np.unique(draw_rate(1, .05, .05, .05)).tolist() == [.05]
    sure = {f"{name}_rate{end}": x for name, x in (("click", .0076), ("purchase", .05)) for end in ("", "_low", "_high")}
    f = launches(shoe(**sure), RUN)
    assert {(x.click_rate, x.purchase_rate) for x in f.shown} == {(.0076, .05)}
    assert 700_000 < f.low < 1_004_101 < f.high < 1_300_000


def test_no_rate_above_100_percent():
    rates = draw_rate(1, .5, .9, 1)
    assert rates.max() == 1 and rates.min() > 0


def test_expected_rate_of_zero_sells_nothing():
    f = what_if(shoe(), RUN, 0, click_rate=0).launches
    assert {x.sales for x in f.shown} == {0} and f.failing == 50
    assert f.text == "All 50 possible launches lose money"


def test_the_reading_is_recorded_and_listed_as_our_assumption():
    recorded = scenario_assumptions()
    assert recorded["assumption.scenario.guesses_hold"]["value"] == GUESSES_HOLD == .5
    assert recorded["assumption.scenario.seed_spread"]["value"] == SEED_SPREAD == .08
    row, = [i for i in inputs(shoe()) if i.label == "Real rate lands between low and high guess"]
    assert (row.value, row.source, row.path) == ("Half of the time", "assumption", "")
    assert row.note.startswith("A real rate lands between its low and high guess half of the time. This is our")


# The 50 launches

@pytest.mark.parametrize("price, failing", [(12_900, 10), (10_000, 17), (8_400, 25)])
def test_losing_launches_match_the_evidence(price, failing):
    f = launches(shoe(price_minor=price), RUN)
    assert (f.measure, f.failing, len(f.shown)) == ("kept", failing, 50)
    assert sum(v < 0 for v in values(f)) == failing and values(f) == sorted(values(f))
    assert f.text == f"{failing} of 50 possible launches lose money"


def test_eight_in_ten_land_where_the_evidence_says():
    f = launches(shoe(), RUN)
    assert (f.low, f.high) == pytest.approx((-222_500, 3_581_500), rel=.01)
    assert sum(f.low <= v <= f.high for v in values(f)) == 40


def test_the_same_plan_gives_the_same_fifty():
    assert launches(shoe(), RUN) == launches(shoe(), RUN)


def test_each_launch_adds_up():
    for x in launches(shoe(), RUN).shown:
        assert x.value == x.sales * (12_900 - 5_400) - 500_000


def test_without_a_product_cost_the_line_is_sales():
    f = launches(trail(), RUN)
    assert (f.measure, f.failing, f.text) == ("sales", None, "")
    assert (f.low, f.high) == pytest.approx((37, 546), abs=2)
    assert values(f) == [x.sales for x in f.shown]
    assert launches(trail(), RUN, measure="kept") is None


def test_a_target_makes_it_cost_per_sale():
    f = launches(shoe(worth_it_if="target", target_cost_minor=4_000), RUN)
    assert (f.measure, f.failing) == ("cost_per_sale", 20)
    assert f.text == "20 of 50 possible launches cost more than your target for each sale"
    assert (f.low, f.high) == pytest.approx((919, 13_514), abs=2)
    assert launches(shoe(worth_it_if="target", target_cost_minor=4_000), RUN, measure="kept").failing == 10


def test_launches_without_a_sale_come_last():
    few = {"campaigns": [{"views": 3_000, "clicks": 22.8, "spend_minor": 2_400}]}
    f = launches(shoe(worth_it_if="target", target_cost_minor=4_000), few)
    sold = [v for v in values(f) if v is not None]
    assert 0 < len(sold) < 50 and values(f) == sorted(sold) + [None] * (50 - len(sold))
    assert f.high is None and f.failing >= 50 - len(sold)


@pytest.mark.parametrize("spend, clicks, text", [
    (50_000, 4_011, "Fewer than 1 in 50 possible launches lose money"),
    (1_000, 4_011, "Fewer than 1 in 50 possible launches lose money"),      # a few sell nothing
    (1_000, 400_000, "None of the possible launches loses money"),
    (120_000, 4_011, "1 of 50 possible launches loses money"),
    (90_000_000, 4_011, "All 50 possible launches lose money")])
def test_every_wording(spend, clicks, text):
    assert launches(shoe(), spent(spend, clicks)).text == text


def test_wording_with_a_target_and_for_sign_ups():
    s = shoe(goal="sign_ups", worth_it_if="target", target_cost_minor=10**9)
    assert launches(s, spent(500_000, 400_000)).text == "None of the possible launches costs more than your target for each sign-up"


def test_a_plan_that_never_ran_has_no_launches():
    never = {"campaigns": [{"views": 0, "clicks": 0.0, "spend_minor": 0}]}
    assert launches(shoe(), never) is None
    w = what_if(shoe(), never, 0)
    assert w.launches is None and w.moves == [] and w.verdict.text == "The ads did not run"
    assert against((shoe(), never), (shoe(), RUN)) is None


def test_two_campaigns_share_a_launchs_luck():
    one, two = launches(shoe(), figures(TRAIL)), launches(shoe(campaigns=2), figures(TRAIL, TRAIL))
    assert [x.sales for x in two.shown] == [2 * x.sales for x in one.shown]
    assert values(two) == [2 * v for v in values(one)]
    assert [(x.click_rate, x.purchase_rate) for x in two.shown] == [
        pytest.approx((x.click_rate, x.purchase_rate)) for x in one.shown]
    assert launches(shoe(campaigns=2), figures(TRAIL, TRAIL), 1) == one


def test_a_campaign_that_never_ran_changes_nothing():
    never = {"views": 0, "clicks": 0.0, "spend_minor": 0}
    assert launches(shoe(campaigns=2), figures(TRAIL, never)) == launches(shoe(), figures(TRAIL))


# What if

def test_levers_move_verdict_and_launches_together():
    w = what_if(shoe(), RUN, 0, price_minor=10_000)
    assert w.launches == launches(shoe(price_minor=10_000), RUN)
    assert w.verdict.expected.kept_minor == pytest.approx(422_500, abs=100)
    w = what_if(shoe(), RUN, 0, unit_cost_minor=0, click_rate=.0152, purchase_rate=.025)
    assert w.verdict.expected.kept_minor == pytest.approx(2_087_052, abs=2)
    assert w.verdict.high.click_rate == pytest.approx(.0228)
    assert shoe().products[0].price_minor == 12_900      # the plan itself is untouched


def test_what_moves_the_result_most():
    moves = {m.lever: (m.lower, m.higher) for m in what_if(shoe(), figures(TRAIL), 0).moves}
    assert list(moves) == ["price", "click", "buy", "cost"]
    assert moves["price"] == pytest.approx((463_677, 1_474_282), abs=2)
    assert moves["click"] == moves["buy"] == pytest.approx((675_199, 1_262_760), abs=2)
    assert moves["cost"] == pytest.approx((1_180_501, 757_457), abs=2)


def test_moves_start_from_where_the_levers_are():
    m = what_if(shoe(), figures(TRAIL), 0, price_minor=20_000).moves[0]
    assert m == what_if(shoe(price_minor=20_000), figures(TRAIL), 0).moves[0]


def test_only_levers_that_change_the_line_are_listed():
    for s in (trail(), shoe(worth_it_if="target", target_cost_minor=4_000)):
        assert [m.lever for m in what_if(s, RUN, 0).moves] == ["click", "buy"]
    assert what_if(shoe(), RUN).moves == []             # the whole plan
    assert what_if(shoe(worth_it_if="target", target_cost_minor=4_000), RUN, 0, click_rate=0).moves == []


def test_a_rate_a_fifth_higher_stops_at_100_percent():
    s = shoe(purchase_rate=.9, purchase_rate_low=.8, purchase_rate_high=1)
    lower, higher = next((m.lower, m.higher) for m in what_if(s, RUN, 0).moves if m.lever == "buy")
    now = what_if(s, RUN, 0).verdict.expected.kept_minor
    assert (higher + 500_000) / (now + 500_000) == pytest.approx(1 / .9, abs=1e-4)
    assert (lower + 500_000) / (now + 500_000) == pytest.approx(.8, abs=1e-4)


# Two plans

def test_twice_the_budget_leaves_more_in_40_of_50():
    x = against((shoe(), RUN), (shoe(), DOUBLE))
    assert (x.measure, x.same, x.b_better, x.a_better) == ("kept", False, 41, 9)     # 40 and 10 in all 5,000
    assert (x.a.failing, x.b.failing) == (10, 10)
    assert (x.a_loss, x.b_loss) == pytest.approx((217_736, 427_574), rel=.01)
    assert x.a.text == launches(shoe(), RUN).text
    assert [p.click_rate for p in x.a.shown] == [p.click_rate for p in x.b.shown]   # the same launch
    y = against((shoe(), DOUBLE), (shoe(), RUN))
    assert (y.a_better, y.b_better) == (41, 9)


@pytest.mark.parametrize("other", [
    (shoe(), DOUBLE), (shoe(price_minor=9_900), RUN), (shoe(unit_cost_minor=12_000), RUN),
    (shoe(click_rate_low=.001, click_rate=.02, click_rate_high=.03), DOUBLE)],
    ids=["double", "cheaper", "costly", "other guesses"])
def test_the_50_shown_stand_for_both_plans(other):
    """What a reader can count in the picture is what the text beside it says, on this page
    and on each plan's own."""
    x = against((shoe(), RUN), other)
    pairs = [(p.value, q.value) for p, q in zip(x.a.shown, x.b.shown, strict=True)]
    for told, own, values in ((x.a, launches(shoe(), RUN), [p for p, _ in pairs]), (x.b, launches(*other), [q for _, q in pairs])):
        assert told.failing == own.failing == sum(v < 0 for v in values)
        assert (told.low, told.high, told.text) == (own.low, own.high, own.text)
        line = [v.value for v in own.shown]             # each dot stays near its place on the plan's own page
        for i, v in enumerate(sorted(values)):
            assert line[max(i - 1, 0)] <= v <= line[min(i + 1, 49)] or i in (0, 49)
    assert x.a_better == sum(p > q for p, q in pairs) and x.b_better == sum(q > p for p, q in pairs)
    assert [p for p, _ in pairs] == sorted(p for p, _ in pairs)


def test_two_seeds_of_one_plan_are_the_same():
    other = {"campaigns": [RUN["campaigns"][0] | {"clicks": 4010.93 * 1.05}]}
    x = against((shoe(), RUN), (shoe(), other))
    assert x.same and x.seed_spread == SEED_SPREAD


def test_a_lower_product_cost_is_a_real_difference():
    x = against((shoe(), RUN), (shoe(unit_cost_minor=4_000), RUN))
    assert not x.same and x.b_better == 50 and x.a_better == 0


def test_two_plans_without_a_common_money_line_count_sales():
    for other in (trail(), shoe(currency="EUR", market_cpm_minor=700)):
        x = against((shoe(), RUN), (other, DOUBLE))
        assert (x.measure, x.a_loss, x.b_loss, x.b_better) == ("sales", None, None, 50)


def test_guesses_are_the_plans_own():
    s = shoe(click_rate=.02, click_rate_low=.01, click_rate_high=.03)
    assert rate_guesses(s.campaigns[0], "other")["click_rate"] == (.01, .02, .03)
    rates = [x.click_rate for x in launches(s, RUN).shown]
    assert .005 < np.median(rates) < .04 and min(rates) < .01 and max(rates) > .03
