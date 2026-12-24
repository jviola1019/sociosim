"""A scenario becomes engine inputs, and the results come back at the size of
the real business, in its own currency."""

import os
import subprocess
import sys
from decimal import Decimal
from pathlib import Path

import pytest

from socio_sim.engine import Simulation
from socio_sim.scenario import Scenario
from socio_sim.scenario.compile import compile_scenario
from socio_sim.scenario.definition import read_scenario
from socio_sim.scenario.money import to_minor
from socio_sim.scenario.results import real_size_results

ROOT = Path(__file__).parents[1]
KEYS = ("views", "clicks", "ad_sales")


def scenario(*, currency="USD", people=10_000, budget="100", price="129", cpm="8", max_cpm=None,
             weekly_sales=0, audience=None, rivals=(), simulated=300, **campaign):
    def money(text):
        return None if text is None else to_minor(str(text), currency)
    return Scenario.model_validate({
        "name": "Trail shoe", "currency": currency,
        "products": [{"name": "Shoe", "price_minor": money(price), "weekly_sales": weekly_sales}],
        "audience": {"people": people} | (audience or {}),
        "campaigns": [{"budget_minor": money(budget), "market_cpm_minor": money(cpm),
                       "max_cpm_minor": money(max_cpm), "weeks": 1} | campaign],
        "rivals": list(rivals), "run": {"simulated_people": simulated}})


def full_results(s):
    c = compile_scenario(s)
    return real_size_results(Simulation(c.config, campaigns=c.campaigns(c.config)).run(), s, c)


def run(s):
    return full_results(s)["campaigns"][0]


def test_dollars_yen_and_dinars_give_the_same_decisions():
    usd, jpy, kwd = (
        run(scenario(currency=code, budget=100 * rate, price=129 * rate, cpm=8 * rate))
        for code, rate in (("USD", 1), ("JPY", 150), ("KWD", Decimal("0.5"))))
    assert usd["views"] > 0
    for other in (jpy, kwd):
        assert [other[k] for k in KEYS] == pytest.approx([usd[k] for k in KEYS], rel=0.01)
        assert other["return_on_spend"] == pytest.approx(usd["return_on_spend"], rel=0.01)


def test_a_small_business_is_simulated_person_for_person():
    c = compile_scenario(scenario(people=200, simulated=1000))
    assert (c.config.n_agents, c.people_scale) == (200, 1.0)


def test_a_bigger_audience_and_budget_scale_together():
    small, big = run(scenario(people=10_000, budget="100")), run(scenario(people=100_000, budget="1000"))
    assert big["views"] == pytest.approx(10 * small["views"], rel=0.01)


def test_results_are_the_size_of_the_real_business():
    r = run(scenario(people=10_000, budget="100"))
    assert r["spend_minor"] == pytest.approx(10_000, rel=0.02)          # all of the $100
    assert r["views"] == pytest.approx(100 / 8 * 1000, rel=0.05)        # at $8 per thousand
    assert r["sales_value_minor"] == pytest.approx(r["ad_sales"] * 12_900, abs=1)
    assert r["return_on_spend"] == pytest.approx(r["sales_value_minor"] / r["spend_minor"])


def test_per_day_and_total_budgets_agree():
    a, b = (scenario(budget="280", budget_is="total", weeks=4),
            scenario(budget="10", budget_is="per_day", weeks=4))
    assert compile_scenario(a).campaign_specs == compile_scenario(b).campaign_specs


def test_a_long_campaign_is_simulated_for_four_weeks_and_scaled_up():
    four, year = (compile_scenario(scenario(budget=b, weeks=w)) for b, w in (("100", 4), ("1300", 52)))
    assert year.config.n_ticks == four.config.n_ticks == 4 * 168
    assert year.campaign_specs[0]["budget"] == pytest.approx(four.campaign_specs[0]["budget"])


def test_normal_sales_cover_the_longest_campaign():
    s = scenario(weekly_sales=40, weeks=2, budget="0")
    assert full_results(s)["products"] == [{"name": "Shoe", "normal_sales": 80}]
    assert compile_scenario(s).campaign_specs[0]["baseline_daily_rate"] == 40 / 7 / 10_000


@pytest.mark.parametrize("change,why", [
    ({"budget": "0"}, "no budget"),
    # Half a hundredth: only a currency with three decimals can say it.
    ({"budget": "0.005", "currency": "KWD"}, "budget below the price of one view"),
    ({"budget": "1", "people": 100_000_000}, "too few simulated people for a budget this small"),
    ({"max_cpm": "0.01"}, "highest price below the market"),
    ({"rivals": [{"name": "R", "budget_minor": 10**9, "max_cpm_minor": 10**6}]}, "outbid by other ads"),
    ({"audience": {"places": ["EU"], "ages": ["13-17"]}}, "ads to these people are not allowed"),
    ({"audience": {"ages": ["65+"], "interests": ["health"]}, "people": 100},
     "no simulated person matches")])
def test_no_views_is_explained(change, why):
    r = run(scenario(**{"people": 1000} | change))
    assert (r["views"], r["return_on_spend"], r["why_no_views"]) == (0, None, why)


def test_views_need_no_excuse():
    assert run(scenario())["why_no_views"] is None


def test_an_audience_nobody_matches_is_refused():
    s = scenario(audience={"ages": ["18-24"]}, only_ages=["65+"])
    with pytest.raises(ValueError, match="No one matches both the audience and 'Show only to'"):
        compile_scenario(s)


def test_mistakes_in_a_file_are_listed_in_plain_words():
    with pytest.raises(ValueError) as e:
        read_scenario('{"name": "x", "audience": {"people": 5}, "products": [], "campaigns": [{}]}')
    lines = str(e.value).splitlines()
    assert "audience.people: Input should be greater than or equal to 100" in lines
    assert "campaigns.0.budget_minor: Field required" in lines
    with pytest.raises(ValueError, match="not a scenario file"):
        read_scenario("not json")


def test_the_example_runs_from_the_command_line(tmp_path):
    out = subprocess.run(
        [sys.executable, "run.py", "--scenario", "examples/scenario_trail_shoe.json",
         "--out", str(tmp_path)], cwd=ROOT, capture_output=True, text=True, timeout=300)
    assert out.returncode == 0, out.stderr
    assert "Ad sales" in out.stdout and "synthetic" in out.stdout.lower()


def test_names_the_console_cannot_show_do_not_stop_the_run(tmp_path):
    s = scenario(people=100)
    s.products[0].name = "\u9774"       # a shoe, in Japanese
    file = tmp_path / "s.json"
    file.write_text(s.model_dump_json(), encoding="utf-8")
    out = subprocess.run([sys.executable, "run.py", "--scenario", str(file), "--out", str(tmp_path)],
                         cwd=ROOT, capture_output=True, text=True, timeout=120,
                         env=os.environ | {"PYTHONIOENCODING": "cp1252"})
    assert out.returncode == 0, out.stderr
    assert "Campaign 1: ?" in out.stdout


def test_a_missing_or_broken_file_is_explained(tmp_path):
    broken = tmp_path / "broken.json"
    broken.write_text("{}")
    for path, why in ((tmp_path / "none.json", "none.json"), (broken, "name: Field required")):
        out = subprocess.run([sys.executable, "run.py", "--scenario", str(path)], cwd=ROOT,
                             capture_output=True, text=True, timeout=60)
        assert out.returncode == 1 and why in out.stdout and "Traceback" not in out.stderr
