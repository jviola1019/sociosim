"""A scenario becomes engine inputs, and the results come back at the size of
the real business, in its own currency."""

import json
import os
import subprocess
import sys
from decimal import Decimal
from math import sqrt
from pathlib import Path

import pytest

import run as run_cli
from socio_sim.agents.personas import AGE_GROUPS
from socio_sim.config import RunConfig
from socio_sim.engine import Simulation
from socio_sim.scenario import Scenario
from socio_sim.scenario.compile import compile_scenario
from socio_sim.scenario.definition import read_scenario
from socio_sim.scenario.money import to_minor
from socio_sim.scenario.results import assumed_numbers, real_size_results
from socio_sim.scenario.run_size import expected_load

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


def test_normal_sales_are_what_the_simulation_sells():
    simulated = []
    for seed in range(1, 5):
        # Every age: the simulation counts only people the campaign is aimed at.
        s = scenario(people=10_000, weekly_sales=5_000, weeks=2, simulated=100,
                     audience={"ages": AGE_GROUPS.tolist()})
        s.run.random_seed = seed
        c = compile_scenario(s)
        result = Simulation(c.config, campaigns=c.campaigns(c.config)).run(write=False)
        simulated.append(len(result.log.by_kind("organic_conversion")))
    expected = real_size_results(result, s, c)["products"][0]["normal_sales"] / c.people_scale
    assert expected == pytest.approx(100)
    assert abs(sum(simulated) / 4 - expected) <= 3 * sqrt(expected / 4)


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


def test_everyone_who_matches_can_be_in_the_ad_free_group():
    s = scenario(people=1000, simulated=100, only_ages=["65+"], only_interests=["health"])
    s.ads.kept_ad_free = 0.5
    for s.run.random_seed in range(40):
        c = compile_scenario(s)
        result = Simulation(c.config, campaigns=c.campaigns(c.config)).run()
        offers = [e["data"]["holdout"] for e in result.log.by_kind("ad_opportunity")]
        if offers and all(offers):
            break
    r = real_size_results(result, s, c)["campaigns"][0]
    assert (r["views"], r["why_no_views"]) == (0, "everyone who matches is kept ad-free")


def test_each_campaign_keeps_its_own_product_length_and_price():
    s = scenario(rivals=[{"name": "Rival", "budget_minor": 20_000}])
    s.products.append(s.products[0].model_copy(update={"name": "Sock", "price_minor": 900}))
    s.campaigns.append(s.campaigns[0].model_copy(
        update={"product": 1, "weeks": 3, "budget_minor": 60_000}))
    shoe, sock = full_results(s)["campaigns"]
    assert (shoe["product"], sock["product"]) == ("Shoe", "Sock")
    assert shoe["spend_minor"] == pytest.approx(10_000, rel=0.03)
    assert sock["spend_minor"] == pytest.approx(60_000, rel=0.03)
    for r, price in ((shoe, 12_900), (sock, 900)):
        assert r["sales_value_minor"] == pytest.approx(r["ad_sales"] * price, abs=1)


def test_numbers_nobody_entered_are_listed_once():
    s = scenario(cpm=None)
    s.products[0].category = "online_shop"
    s.products.append(s.products[0].model_copy(update={"category": "retail"}))
    own = {"product": 1, "budget_minor": 1, "click_rate": 0.0, "purchase_rate": 0.05, "market_cpm_minor": 1,
           "purchase_rate_low": 0.04, "purchase_rate_high": 0.06}
    s.campaigns += [s.campaigns[0], type(s.campaigns[0])(**own)]
    assert assumed_numbers(s) == [
        "Ads cost USD 8.00 per thousand views. This is our assumption, not a measured price. "
        "Marketing firms report averages from about $1 to $18. If you have an ad account, use its price.",
        "1.05% of views get a click. This is the middle of 7 large US Facebook ad campaigns by online shops "
        "from 2015, which ranged from 0.63% to 9.09%. Use your own rate if you know it.",
        "Low and high guesses for clicks are 0.77% and 1.25% of views, where the middle half of those "
        "campaigns starts and ends.",
        "5% of clicks lead to a sale, with 3% and 7% as low and high guesses. This is our assumption, "
        "not a measured rate. Use your own rate if you know it."]
    s.campaigns = s.campaigns[-1:]
    assert assumed_numbers(s) == []
    s.rivals = scenario(rivals=[{"name": "R", "budget_minor": 1}]).rivals
    assert assumed_numbers(s) == [
        "Rivals pay the market price of your longest campaign, run for as long, advertise to your "
        "whole audience, and get a click on 0.76% of views. This is our assumption, not a measurement."]


@pytest.mark.parametrize("category,line", [
    ("other", "0.76% of views get a click. This is the middle of 15 large US Facebook ad campaigns "
              "from 2015, which ranged from 0.04% to 9.09%."),
    ("retail", "0.23% of views get a click. This is the middle of 5 large US Facebook ad campaigns "
               "by retailers from 2015, which ranged from 0.12% to 3.33%.")])
def test_a_click_rate_we_chose_names_its_source(category, line):
    s = scenario()
    s.products[0].category = category
    assert any(x.startswith(line) for x in assumed_numbers(s))


def test_views_need_no_excuse():
    assert run(scenario())["why_no_views"] is None


def test_an_audience_nobody_matches_is_refused():
    with pytest.raises(ValueError, match="No one matches both the audience and 'Show only to'"):
        scenario(audience={"ages": ["18-24"]}, only_ages=["65+"])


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
    assert "What we assumed" in out.stdout and "not a measured price" in out.stdout
    assert len(json.loads((tmp_path / "results.json").read_text())["assumed"]) == 4


def test_what_the_command_prints_and_saves(tmp_path, capsys):
    s = scenario(people=200, budget="100000", currency="EUR", weekly_sales=3)
    file = tmp_path / "s.json"
    file.write_text(s.model_dump_json(), encoding="utf-8")
    assert run_cli.run_scenario(file, str(tmp_path / "out")) == 0
    printed = capsys.readouterr().out
    assert "of EUR 100,000.00" in printed
    assert "The rest was not spent" in printed          # 200 people cannot see that many ads
    assert "on top of normal sales" in printed
    assert json.loads((tmp_path / "out/results.json").read_text())["currency"] == "EUR"
    # Harmful posts, moderation and the network are only in the report.
    assert "Harmful-content exposure" in (tmp_path / "out/report.md").read_text(encoding="utf-8")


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


def test_a_second_run_keeps_the_first(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    file = tmp_path / "my shoe.json"
    file.write_text(scenario(people=100, budget="0").model_dump_json(), encoding="utf-8")
    assert run_cli.run_scenario(file) == run_cli.run_scenario(file) == 0
    assert {p.parent.name for p in tmp_path.glob("out/*/results.json")} == {"my shoe", "my shoe-2"}
    printed = capsys.readouterr().out
    assert "my shoe-2" in printed
    # The same holds for a folder the user names.
    assert run_cli.run_scenario(file, "mine") == run_cli.run_scenario(file, "mine") == 0
    assert (tmp_path / "mine/results.json").exists() and (tmp_path / "mine-2/results.json").exists()
    assert "This should take about" not in printed      # a short run needs no warning


#: One computer (16 threads, 15 GB), 2026-12-24: people, weeks, seconds, peak MB.
#: Runs of up to 2,000 people include the second run that checks the first.
MEASURED = [(1000, 1, 43.1, 305), (1000, 4, 193.2, 879), (3000, 1, 57.2, 457),
            (10_000, 1, 199.6, 1204)]


@pytest.mark.parametrize("people,weeks,seconds,mb", MEASURED)
def test_the_expected_time_and_memory_are_near_the_measured_ones(people, weeks, seconds, mb):
    minutes, gb = expected_load(RunConfig(n_agents=people, n_ticks=weeks * 168))
    assert 1 / 1.5 < minutes * 60 / seconds < 1.5
    assert 1 / 1.5 < gb * 1024 / mb < 1.5


#: The studio's three sizes, 2026-12-25, nothing else running: people, seconds for 4 weeks.
@pytest.mark.parametrize("people,seconds", [(300, 35), (1000, 143), (3000, 188)])
def test_the_studio_shows_minutes_within_a_quarter_of_the_measured_ones(people, seconds):
    minutes, _ = expected_load(RunConfig(n_agents=people, n_ticks=4 * 168))
    assert 0.8 < minutes * 60 / seconds < 1.25
    assert max(1, round(minutes)) == max(1, round(seconds / 60))


def test_the_expected_time_grows_with_the_run():
    def minutes(people, weeks=1):
        return expected_load(RunConfig(n_agents=people, n_ticks=weeks * 168))[0]
    assert minutes(1000) < minutes(2000) and minutes(2001) < minutes(10_000)
    assert minutes(1000, 1) < minutes(1000, 4)
    # Runs of up to 2,000 people are run twice, so one person more takes half the time.
    assert minutes(2001) == pytest.approx(minutes(2000) / 2, rel=0.01)


@pytest.mark.parametrize("people,said", [
    (10**9, "Each stands for 10,000,000 of your 1,000,000,000."),
    (10**6, "Each stands for 10,000 of your 1,000,000."),
    (50_000, "Each stands for 500 of your 50,000."), (150, "Each stands for 1.5 of your 150.")])
def test_a_large_audience_is_written_out(tmp_path, monkeypatch, capsys, people, said):
    def stop(*_, **__):
        raise KeyboardInterrupt
    monkeypatch.setattr(run_cli, "run_and_analyze", stop)
    file = tmp_path / "s.json"
    file.write_text(scenario(people=people, simulated=100).model_dump_json(), encoding="utf-8")
    with pytest.raises(KeyboardInterrupt):
        run_cli.run_scenario(file, str(tmp_path / "out"))
    assert said in capsys.readouterr().out


def test_a_long_run_says_so_before_it_starts(tmp_path, monkeypatch, capsys):
    def stop(*_, **__):
        raise KeyboardInterrupt
    monkeypatch.setattr(run_cli, "run_and_analyze", stop)
    file = tmp_path / "big.json"
    file.write_text(scenario(simulated=10_000, weeks=4).model_dump_json(), encoding="utf-8")
    with pytest.raises(KeyboardInterrupt):
        run_cli.run_scenario(file, str(tmp_path / "out"))
    assert ("This should take about 11 minutes and 4.8 GB of memory. That is a guide from one "
            "computer; yours may be slower or faster.") in capsys.readouterr().out


def test_a_missing_or_broken_file_is_explained(tmp_path):
    broken = tmp_path / "broken.json"
    broken.write_text("{}")
    for path, why in ((tmp_path / "none.json", "none.json"), (broken, "name: Field required")):
        out = subprocess.run([sys.executable, "run.py", "--scenario", str(path)], cwd=ROOT,
                             capture_output=True, text=True, timeout=60)
        assert out.returncode == 1 and why in out.stdout and "Traceback" not in out.stderr
