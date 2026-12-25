"""Do the ads pay? One answer in words, from the numbers a run gives."""

import json
from decimal import Decimal

import pytest
from pydantic import ValidationError

import run as run_cli
from socio_sim.evidence import scenario_assumptions
from socio_sim.scenario import Scenario
from socio_sim.scenario.definition import GUESS_SPREAD
from socio_sim.scenario.judge import guesses, judge, judge_plan, lead_figure
from socio_sim.scenario.results import assumed_numbers

#: examples/scenario_trail_shoe.json, seed 42, 300 people.
TRAIL = {"views": 620_000, "clicks": 3917.073242, "ad_sales": 195.8536621, "spend_minor": 499_923,
         "people_reached": 38_000}


def trail(*, currency="USD", products=1, campaigns=1, category="other", price_minor=12_900,
          unit_cost_minor=None, goal="sales", worth_it_if="pays", target_cost_minor=None, **campaign):
    return Scenario.model_validate({
        "name": "Trail shoe", "currency": currency, "goal": goal, "worth_it_if": worth_it_if,
        "target_cost_minor": target_cost_minor,
        "products": [{"name": f"Shoe {i}", "category": category, "price_minor": price_minor + 1000 * i,
                      "unit_cost_minor": unit_cost_minor} for i in range(products)],
        "audience": {"people": 50_000},
        "campaigns": [{"budget_minor": 500_000, "market_cpm_minor": 800, "product": i % products}
                      | campaign for i in range(campaigns)]})


def figures(*campaigns):
    return {"campaigns": [TRAIL | c for c in campaigns], "people_reached": 38_000}


def kept(v):
    return [o.kept_minor for o in (v.low, v.expected, v.high)]


def test_trail_shoe_verdict():                       # price 12900, cost 5400, no rates entered
    v = judge(trail(unit_cost_minor=5400), figures(TRAIL), 0)
    assert v.text == "The ads pay for themselves at the rates you expect, but not at your low guesses"
    assert v.tone == "mixed"
    assert kept(v) == [-59_252, 968_979, 2_584_772]
    assert v.break_even_purchase_rate == pytest.approx(0.017017, abs=1e-6)
    assert v.needed_return == pytest.approx(1.72)
    e = v.expected
    assert (e.clicks, e.sales) == pytest.approx((3917.073242, 195.8536621))
    assert (e.sales_value_minor, e.cost_per_sale_minor) == (2_526_512, 2_553)
    assert e.return_on_spend == pytest.approx(5.0538, abs=1e-4)


# Guesses

@pytest.mark.parametrize("category, low, high", [
    ("online_shop", .0077, .0125), ("retail", .0022, .0054), ("other", .0038, .0114)])
def test_click_guesses_come_from_the_study(category, low, high):
    s = trail(category=category)
    a, _, b = guesses(s, s.campaigns[0])
    assert (a[0], b[0]) == (low, high)


def test_guesses_around_your_own_rates():
    s = trail(click_rate=0.02, purchase_rate=0.8)
    assert guesses(s, s.campaigns[0]) == [
        pytest.approx((0.01, 0.48)), pytest.approx((0.02, 0.8)), pytest.approx((0.03, 1))]
    s = trail(click_rate=0.02, click_rate_low=0.019, click_rate_high=0.021,
              purchase_rate_low=0.01, purchase_rate_high=0.2)
    assert guesses(s, s.campaigns[0]) == [(0.019, 0.01), (0.02, 0.05), (0.021, 0.2)]


def test_the_spread_is_recorded_as_our_assumption():
    recorded = scenario_assumptions()["assumption.scenario.guess_spread"]["value"]
    assert recorded == {k: list(v) for k, v in GUESS_SPREAD.items()}


@pytest.mark.parametrize("campaign, message", [
    ({"click_rate": .01, "click_rate_low": .02}, "Put the three click rates in order, lowest first."),
    ({"click_rate_high": .001}, "Put the three click rates in order, lowest first."),   # below our own
    ({"purchase_rate": .5, "purchase_rate_high": .4}, "Put the three purchase rates in order, lowest first."),
    ({"click_rate": 0, "click_rate_high": .01}, "Enter an expected click rate above 0, or 0 for all three.")])
def test_guesses_out_of_order_are_refused(campaign, message):
    with pytest.raises(ValidationError, match=message):
        trail(**campaign)


def test_a_missing_target_is_refused():
    with pytest.raises(ValidationError, match="Enter the most you'd pay to win one sale."):
        trail(worth_it_if="target")


# Wording

PAYS, TARGET = {"unit_cost_minor": 5400}, {"worth_it_if": "target", "target_cost_minor": 10_000}


@pytest.mark.parametrize("pass_mark, spend, text, tone", [
    (PAYS, 400_000, "The ads pay for themselves, even at your low guesses", "good"),
    (PAYS, 499_923, "The ads pay for themselves at the rates you expect, but not at your low guesses", "mixed"),
    (PAYS, 2_000_000, "The ads lose money at the rates you expect", "bad"),
    (PAYS, 4_000_000, "The ads lose money, even at your high guesses", "bad"),
    (TARGET, 500_000, "Each sale costs less than your target, even at your low guesses", "good"),
    (TARGET, 1_000_000,
     "Each sale costs less than your target at the rates you expect, but not at your low guesses", "mixed"),
    (TARGET, 3_000_000, "Each sale costs more than your target at the rates you expect", "bad"),
    (TARGET, 5_000_000, "Each sale costs more than your target, even at your high guesses", "bad")])
def test_every_wording(pass_mark, spend, text, tone):
    v = judge(trail(**pass_mark), figures({"spend_minor": spend}), 0)
    assert (v.text, v.tone) == (text, tone)
    v = judge(trail(**pass_mark, goal="sign_ups"), figures({"spend_minor": spend}), 0)
    assert v.text == text.replace("sale", "sign-up")
    assert judge(trail(**pass_mark, goal="known"), figures({"spend_minor": spend}), 0).text == text


def test_missing_cost_and_no_views_are_unknown():
    v = judge(trail(), figures({}), 0)
    assert (v.text, v.tone) == ("Enter what one sale costs you to see if the ads pay", "unknown")
    assert kept(v) == [None] * 3 and v.break_even_purchase_rate is v.needed_return is None
    assert v.expected.return_on_spend > 5                   # known without the cost
    none = {"views": 0, "clicks": 0.0, "ad_sales": 0.0, "spend_minor": 0}
    for s in (trail(), trail(unit_cost_minor=5400), trail(**TARGET)):
        v = judge(s, figures(none), 0)
        assert (v.text, v.tone) == ("The ads did not run", "unknown")
        assert v.expected.return_on_spend is v.expected.cost_per_sale_minor is None


def test_a_target_needs_no_product_cost():
    assert judge(trail(**TARGET), figures({}), 0).tone == "good"


def test_a_product_that_costs_more_than_its_price_loses_money():
    v = judge(trail(unit_cost_minor=20_000), figures({}), 0)
    assert v.text == "The ads lose money, even at your high guesses"
    assert v.needed_return is v.break_even_purchase_rate is None


def test_zero_click_rate_judges_without_dividing_by_zero():
    s = trail(unit_cost_minor=5400, click_rate=0)
    v = judge(s, figures({"clicks": 0.0, "ad_sales": 0.0}), 0)
    assert v.text == "The ads lose money, even at your high guesses"
    assert v.expected.sales == 0 and v.expected.cost_per_sale_minor is v.break_even_purchase_rate is None
    assert judge(s, figures({"clicks": 0.0, "ad_sales": 0.0}), 0, click_rate=.01).expected.sales == 0


# Other rates, currencies and campaigns

def test_other_rates_keep_the_shape_of_the_guesses():
    s = trail(unit_cost_minor=5400)
    v = judge(s, figures({}), 0, purchase_rate=0.01)
    assert v.text == "The ads lose money at the rates you expect"
    assert v.expected.sales == pytest.approx(195.8536621 / 5)
    assert (v.low.purchase_rate, v.high.purchase_rate) == pytest.approx((.006, .014))
    assert v.break_even_purchase_rate == pytest.approx(0.017017, abs=1e-6)     # does not follow it
    assert judge(s, figures({}), 0, click_rate=.0076, purchase_rate=.05) == judge(s, figures({}), 0)
    assert judge(s, figures({}), 0, purchase_rate=0.9).high.purchase_rate == 1


def test_same_business_in_dollars_yen_and_dinars_gets_the_same_verdict():
    seen = set()
    for currency, rate in (("USD", 1), ("JPY", Decimal("1.5")), ("KWD", 5)):
        s = trail(currency=currency, price_minor=int(12_900 * rate), unit_cost_minor=int(5400 * rate))
        v = judge(s, figures({"spend_minor": int(499_923 * rate)}), 0)
        seen.add((v.text, round(v.expected.return_on_spend, 3), round(v.break_even_purchase_rate, 5)))
    assert len(seen) == 1


def test_whole_plan_is_the_sum_of_its_rounded_campaigns():
    s = trail(unit_cost_minor=5400, products=2, campaigns=2)
    f = figures({}, {"spend_minor": 123_457, "clicks": 1000.3, "ad_sales": 50.015, "views": 158_000})
    a, b, whole = judge(s, f, 0), judge(s, f, 1), judge_plan(s, f)
    assert kept(whole) == [x + y for x, y in zip(kept(a), kept(b))]
    assert whole.expected.sales_value_minor == a.expected.sales_value_minor + b.expected.sales_value_minor
    assert whole.expected.return_on_spend == pytest.approx(
        whole.expected.sales_value_minor / (499_923 + 123_457))
    assert whole.break_even_purchase_rate is None and whole.needed_return > 1
    one = trail(unit_cost_minor=5400)
    assert judge_plan(one, figures({})) == judge(one, figures({}), 0)


def test_plan_with_one_campaign_that_never_ran_is_judged_on_the_other():
    s = trail(unit_cost_minor=5400, campaigns=2)
    v = judge_plan(s, figures({}, {"views": 0, "clicks": 0.0, "ad_sales": 0.0, "spend_minor": 0}))
    assert v.tone == "mixed" and v.expected.click_rate == pytest.approx(.0076)


@pytest.mark.parametrize("goal, lead", [
    ("sales", ("Sales from ads", 196)), ("sign_ups", ("Sign-ups from ads", 196)),
    ("known", ("People who would see the ads", 38_000))])
def test_the_goal_decides_the_first_figure(goal, lead):
    assert lead_figure(trail(goal=goal), figures(TRAIL)) == lead


# What is said about numbers nobody entered

def test_sending_the_default_purchase_rate_empty_still_lists_it_as_assumed():
    s = Scenario.model_validate_json(trail(purchase_rate=None).model_dump_json())
    assert any(x.startswith("5% of clicks lead to a sale") and "3% and 7%" in x for x in assumed_numbers(s))
    assert not any("lead to a sale" in x for x in assumed_numbers(
        trail(purchase_rate=.05, purchase_rate_low=.04, purchase_rate_high=.06)))


def test_guesses_nobody_entered_are_listed():
    lines = assumed_numbers(trail(click_rate=.02, purchase_rate=.1))
    assert lines == [
        "Low and high guesses for clicks are 1.00% and 3.00% of views, half and one and a half times your "
        "rate. That is how far the middle half of 15 large US Facebook ad campaigns from 2015 spread.",
        "Low and high guesses for sales are 6% and 14% of clicks, 0.6 and 1.4 times your rate. "
        "This is our assumption, not a measured range."]


def test_the_command_prints_and_saves_the_verdict(tmp_path, capsys):
    s = trail(unit_cost_minor=5400, goal="known")
    s.audience.people = 200
    s.campaigns[0].weeks = 1
    file = tmp_path / "s.json"
    file.write_text(s.model_dump_json(), encoding="utf-8")
    assert run_cli.run_scenario(file, str(tmp_path / "out")) == 0
    printed = capsys.readouterr().out
    saved = json.loads((tmp_path / "out/results.json").read_text())
    assert saved["campaigns"][0]["verdict"]["text"] in printed and saved["plan"]["text"] in printed
    assert "Left after ads" in printed and "at your low guesses" in printed
    assert "People who would see the ads" in printed and saved["people_reached"] > 0
