"""The studio's routes: controls, plans and runs, over real HTTP."""

import copy
import http.client
import json
import re
import time
from pathlib import Path

import pytest

from socio_sim.api.jobs import JobRunner
from socio_sim.api.models import Controls
from socio_sim.api.routes.plans import STARTERS
from socio_sim.api.security import RateLimiter
from socio_sim.scenario import Scenario, iter_controls
from socio_sim.scenario.definition import check_file
from socio_sim.scenario.judge import Verdict
from socio_sim.scenario.report import Report
from socio_sim.storage import RunStore
from tests.live_server import start_live_server

ROOT = Path(__file__).resolve().parents[1]
JSON = {"Content-Type": "application/json"}
BLANK = {"currency": "USD", "products": [{}], "audience": {}, "campaigns": [{}]}
FILE = {"name": "Small", "currency": "USD",
        "products": [{"name": "Shoe", "price_minor": 5000, "unit_cost_minor": 2000}],
        "audience": {"people": 10_000}, "campaigns": [{"budget_minor": 25_000, "weeks": 1}],
        "run": {"simulated_people": 100, "repeat_check": False}}


class Studio:
    def __init__(self, store, **options):
        self.store = store
        self.server = start_live_server(store=store, **options)

    def raw(self, method, path, body=None, headers=JSON):
        conn = http.client.HTTPConnection("127.0.0.1", self.server.port, timeout=60)
        try:
            conn.request(method, path, body, headers)
            r = conn.getresponse()
            return r.status, r.read()
        finally:
            conn.close()

    def __call__(self, method, path, body=None, headers=JSON):
        text = None if method in ("GET", "DELETE") else json.dumps({} if body is None else body)
        status, answer = self.raw(method, path, text, headers)
        return status, json.loads(answer)

    def ok(self, method, path, body=None):
        status, answer = self(method, path, body)
        assert status in (200, 201, 202), (status, answer)
        return answer

    def finish(self, job):
        end = time.monotonic() + 60
        while (now := self.ok("GET", f"/api/job/{job['id']}"))["status"] == "running":
            assert time.monotonic() < end, now
            time.sleep(0.02)
        return now

    def plan(self, file):
        return self.ok("POST", "/api/plans", {"file": file})

    def run(self, file):
        job = self.finish(self.ok("POST", f"/api/plans/{self.plan(file)['id']}/run"))
        assert job["status"] == "done", job
        return self.ok("GET", f"/api/runs/{job['run_id']}")


@pytest.fixture
def start(tmp_path):
    """start(**server options) -> Studio"""
    going = []

    def one(**options):
        going.append(Studio(RunStore(tmp_path / "studio.db"), **options))
        return going[-1]
    yield one
    for studio in going:
        studio.server.stop()


@pytest.fixture
def live(start):
    studio = start()
    yield studio
    if job := studio.ok("GET", "/api/runs")["running"]:
        studio("POST", f"/api/job/{job['id']}/stop")
        studio.finish(job)


def problems(check):
    return {p["path"]: p["message"] for p in check["problems"]}


# -- controls

def test_every_control_has_a_label_a_fix_and_a_step():
    for path, c in iter_controls():
        assert c.label and c.step in (1, 2, 3, 5), path
        # A switch or a list of choices cannot be filled in wrongly; the rest can.
        assert re.fullmatch(r"[A-Z].*\.", c.fix), path
        assert not re.search(r"\b(ticks?|agents?|holdout|CPM|CTR|ROAS|labelled|personalised)\b",
                             f"{c.label} {c.help} {c.fix} {c.unit} {c.names}", re.I), path


def test_controls_say_everything_a_form_needs(live):
    answer = Controls.model_validate(live.ok("GET", "/api/controls"))
    controls = {c.path: c for c in answer.controls}
    assert list(controls) == [p for p, _ in iter_controls()]

    price, people = controls["products[].price_minor"], controls["audience.people"]
    assert (price.label, price.kind, price.low, price.required) == ("Price", "money", 1, True)
    assert (people.kind, people.low, people.high, people.unit) == ("number", 100, 10**9, "people")
    cost = controls["products[].unit_cost_minor"]
    assert (cost.kind, cost.required, cost.default) == ("money", False, None)
    places = controls["audience.places"]
    assert (places.kind, places.default) == ("many", ["US"])
    assert [(c.value, c.name) for c in places.choices] == [
        ("US", "United States"), ("EU", "European Union"), ("CN", "China")]
    ages = controls["audience.ages"]
    assert ages.choices[0].name == "13 to 17" and "13-17" not in ages.default
    assert (controls["campaigns[].weeks"].kind, controls["campaigns[].weeks"].default) == ("number", 4)
    kept = controls["ads.kept_ad_free"]
    assert (kept.kind, kept.low, kept.high, kept.default, kept.advanced) == ("percent", .05, .5, .1, True)
    assert controls["audience.connections"].multiple_of == 2
    assert controls["ads.label_ads"].kind == "switch" and controls["name"].kind == "text"
    assert controls["name"].max_length == 100 and controls["goal"].kind == "one"
    harms = controls["platform.harmful_shares"]
    assert (harms.kind, harms.high, len(harms.choices)) == ("each", 1, 7)
    for c in answer.controls:           # every choice has a name of its own
        names = [x.name for x in c.choices]
        assert len(names) == len(set(names)) and all(names), c.path

    assert {c.code: c.decimals for c in answer.currencies}["JPY"] == 0 and len(answer.currencies) == 35
    assert [(r.people, r.name, round(r.minutes)) for r in answer.run_sizes] == [
        (300, "Quick look", 1), (1000, "Standard", 3), (3000, "Thorough", 4)]
    assert len(answer.sample_people) == 300
    assert {p.age for p in answer.sample_people} == set(range(6))
    assert {p.interest for p in answer.sample_people} == set(range(8))
    assert [s.id for s in answer.starters] == ["trail_shoe", "veg_box", "bike_repair"]


# -- plans

def test_plan_goes_from_blank_to_result_over_http(live):
    new = live.plan(BLANK)
    assert set(problems(new["check"])) == {
        "name", "products.0.name", "products.0.price_minor", "audience.people", "campaigns.0.budget_minor"}
    check = live.ok("PUT", f"/api/plans/{new['id']}",
                    {"file": FILE, "seen": new["check"]["updated_at"]})
    assert check["problems"] == [] and 0 < check["minutes"] < 1 and check["gigabytes"] > 0
    listed = live.ok("GET", "/api/plans")
    assert [(p["id"], p["name"]) for p in listed["plans"]] == [(new["id"], "Small")]

    job = live.ok("POST", f"/api/plans/{new['id']}/run")
    assert (job["name"], job["plan_id"], job["status"]) == ("Small", new["id"], "running")
    done = live.finish(job)
    assert done["status"] == "done"
    assert live.ok("GET", "/api/plans")["plans"] == []

    runs = live.ok("GET", "/api/runs")
    row, = runs["saved"]
    assert (row["id"], row["name"], runs["running"]) == (done["run_id"], "Small", None)
    found = live.ok("GET", f"/api/runs/{row['id']}")
    report = Report.model_validate(found["report"])
    assert row["headline"]["views"] == report.campaigns[0].views > 0
    assert found["plan"] == FILE and found["same_plan"] == [] and found["text"] is None

    again = live.run(FILE | {"name": "Again", "run": FILE["run"] | {"random_seed": 7}})
    assert [(r["id"], r["headline"]["random_seed"]) for r in again["same_plan"]] == [(row["id"], 42)]


def test_unfinished_plan_is_saved_with_one_problem_per_field(live):
    file = copy.deepcopy(FILE)
    file["products"][0]["price_minor"] = "abc"
    file["audience"] |= {"people": "120", "ages": ["18-24", "nobody", "no one"], "connections": 7}
    file["platform"] = {"harmful_shares": {"hate": "lots", "fraud": 4}}
    new = live.plan(file)
    assert problems(new["check"]) == {
        "products.0.price_minor": "Enter a price above 0.",
        "audience.people": "Enter a number from 100 to 1,000,000,000.",      # text, although it reads as one
        "audience.ages": "Choose at least one age group.",
        "audience.connections": "Enter an even number from 2 to 50.",
        "platform.harmful_shares": "Enter a percent from 0 to 100."}
    assert len(new["check"]["problems"]) == 5
    assert live.ok("GET", f"/api/plans/{new['id']}")["file"] == file         # kept as typed


@pytest.mark.parametrize("change,path,message", [
    ({"products": [{"name": "Shoe", "price_minor": 1, "weekly_sales": 10_001}]}, "audience.people",
     "Normal weekly sales can't be more than the number of people."),
    ({"currency": "JPY"}, "campaigns.0.market_cpm_minor", "Enter a market price in JPY."),
    ({"campaigns": [{"budget_minor": 1, "click_rate": .01, "click_rate_low": .02}]},
     "campaigns.0.click_rate", "Put the three click rates in order, lowest first."),
    ({"campaigns": [{"budget_minor": 1, "purchase_rate_high": .01}]},
     "campaigns.0.purchase_rate", "Put the three purchase rates in order, lowest first."),
    ({"worth_it_if": "target"}, "target_cost_minor", "Enter the most you'd pay to win one sale."),
    ({"campaigns": [{"budget_minor": 1, "only_ages": ["13-17"]}]}, "campaigns.0.only_ages",
     "No one matches both the audience and 'Show only to'."),
    ({"campaigns": [{"budget_minor": 1, "product": 3}]}, "campaigns.0.product",
     "Campaign 1 needs a product from the list."),
])
def test_checks_across_fields_name_the_field_to_change(live, change, path, message):
    assert problems(live.plan(FILE | change)["check"]) == {path: message}
    # They are found while other fields are still empty, or step 3 would look finished.
    unfinished = FILE | change
    del unfinished["name"]
    assert problems(live.plan(unfinished)["check"]) == {"name": "Enter a name.", path: message}


def test_starting_values_are_listed_before_the_plan_is_complete(live):
    assumed = {a["path"]: a for a in live.plan(BLANK)["check"]["assumed"]}
    assert assumed["campaigns.0.market_cpm_minor"]["value"] == 800
    assert assumed["campaigns.0.market_cpm_minor"]["source"] == "assumption"
    assert (assumed["campaigns.0.click_rate"]["value"], assumed["campaigns.0.click_rate"]["source"]) == (
        .0076, "study")
    assert assumed["campaigns.0.purchase_rate_high"]["value"] == .07
    yen = live.plan(BLANK | {"currency": "JPY"})["check"]["assumed"]
    assert "campaigns.0.market_cpm_minor" not in {a["path"] for a in yen}    # our price is in dollars


def test_two_tabs_second_save_gets_409_and_first_is_kept(live):
    new = live.plan(FILE)
    seen = new["check"]["updated_at"]
    first = live.ok("PUT", f"/api/plans/{new['id']}", {"file": FILE | {"name": "First"}, "seen": seen})
    assert first["updated_at"] > seen
    status, answer = live("PUT", f"/api/plans/{new['id']}", {"file": FILE | {"name": "Second"}, "seen": seen})
    assert (status, answer) == (409, {"error": "This plan was changed in another window."})
    assert live.ok("GET", f"/api/plans/{new['id']}")["file"]["name"] == "First"


def test_a_deleted_plan_can_be_brought_back(live):
    plan = live.plan(FILE)["id"]
    assert live.ok("DELETE", f"/api/plans/{plan}") == {"deleted": True}
    assert live.ok("GET", "/api/plans")["plans"] == []
    for method, path in [("GET", ""), ("DELETE", ""), ("POST", "/run")]:
        assert live(method, f"/api/plans/{plan}{path}") == (404, {"error": "unknown plan"})
    assert live("PUT", f"/api/plans/{plan}", {"file": FILE, "seen": 0})[0] == 404
    assert live.ok("POST", f"/api/plans/{plan}/restore") == {"restored": True}
    assert live("POST", f"/api/plans/{plan}/restore")[0] == 404
    assert len(live.ok("GET", "/api/plans")["plans"]) == 1


def test_an_unfinished_plan_is_not_run(live):
    status, answer = live("POST", f"/api/plans/{live.plan(BLANK)['id']}/run")
    assert (status, answer["error"]) == (422, "Fix 5 things before you run this plan.")
    assert len(answer["problems"]) == 5


def test_second_run_gets_409_with_the_job_going(live):
    plan = live.plan(FILE | {"run": {"simulated_people": 1000}})["id"]
    job = live.ok("POST", f"/api/plans/{plan}/run")
    status, answer = live("POST", f"/api/plans/{plan}/run")
    assert (status, answer["job"]["id"], answer["error"]) == (
        409, job["id"], "Small is still running. One run at a time.")
    assert live.ok("GET", "/api/runs")["running"]["id"] == job["id"]
    assert live.ok("POST", f"/api/job/{job['id']}/stop") == {"stopping": True}
    assert live.finish(job)["status"] == "stopped"
    assert live.ok("POST", f"/api/job/{job['id']}/stop") == {"stopping": False}
    assert live("POST", "/api/job/none/stop") == (404, {"error": "unknown job"})


def test_file_with_three_products_and_two_campaigns_comes_back_whole(live):
    file = FILE | {"products": [{"name": f"Shoe {i}", "price_minor": 5000 + i} for i in range(3)],
                   "campaigns": [{"product": 2, "budget_minor": 1}, {"product": 0, "budget_minor": 2}],
                   "rivals": [{"name": "Rival", "budget_minor": 3}]}
    new = live.plan(file)
    assert new["check"]["problems"] == [] and new["file"] == file


@pytest.mark.parametrize("change,reason", [
    ({"schema_version": 2}, "This file was made by a newer version of SocioSim."),
    ({"audience": {"people": 1000, "similarity": .2}},
     "SocioSim has no setting called audience.similarity."),
    ({"products": []}, "This is not a plan SocioSim can open. Look at products."),
    ({"campaigns": ["x"]}, "This is not a plan SocioSim can open. Look at campaigns.0."),
    ({"campaigns": [{"budget_minor": float("nan")}]}, "This is not a plan SocioSim can open."),
])
def test_newer_or_unknown_file_is_refused_with_the_reason(live, change, reason):
    assert live("POST", "/api/plans", {"file": FILE | change}) == (422, {"error": reason})
    plan = live.plan(FILE)
    body = {"file": FILE | change, "seen": plan["check"]["updated_at"]}
    assert live("PUT", f"/api/plans/{plan['id']}", body) == (422, {"error": reason})
    assert live.ok("GET", f"/api/plans/{plan['id']}")["file"] == FILE


@pytest.mark.parametrize("body", [{}, {"file": 3}, {"file": {}}, []])
def test_a_body_that_is_no_plan_gets_a_plain_answer(live, body):
    status, answer = live("POST", "/api/plans", body)
    assert status == 422 and set(answer) == {"error"} and isinstance(answer["error"], str)


# -- runs

def test_what_if_agrees_with_the_verdict_and_needs_no_run(live):
    run = live.run(FILE)
    verdict = run["report"]["campaigns"][0]["verdict"]
    at = f"/api/runs/{run['id']}/what-if?campaign=0"
    click, buy = (verdict["expected"][k] for k in ("click_rate", "purchase_rate"))
    same = Verdict.model_validate(live.ok("GET", f"{at}&click={click}&buy={buy}"))
    assert same.text == verdict["text"]
    assert same.expected.sales == pytest.approx(verdict["expected"]["sales"])
    twice = live.ok("GET", f"{at}&click={click}&buy={2 * buy}")
    assert twice["expected"]["sales"] == pytest.approx(2 * verdict["expected"]["sales"])
    assert len(live.ok("GET", "/api/runs")["saved"]) == 1
    assert live("GET", f"{at}&click=2&buy=0")[0] == 422
    assert live("GET", f"/api/runs/{run['id']}/what-if?campaign=1&click=0&buy=0")[0] == 404
    assert live("GET", "/api/runs/none/what-if?campaign=0&click=0&buy=0")[0] == 404


def test_rename_delete_and_undo_a_run(live):
    run = live.run(FILE)["id"]
    assert live.ok("PUT", f"/api/runs/{run}", {"name": "Better"}) == {"renamed": True}
    assert live.ok("GET", f"/api/runs/{run}")["name"] == "Better"
    assert live("PUT", f"/api/runs/{run}", {"name": ""})[0] == 422
    assert live.ok("DELETE", f"/api/runs/{run}") == {"deleted": True}
    assert live.ok("GET", "/api/runs")["saved"] == []
    for method, path, body in [("GET", "", None), ("PUT", "", {"name": "x"}), ("GET", "/export", None),
                               ("GET", "/what-if?campaign=0&click=0&buy=0", None)]:
        assert live(method, f"/api/runs/{run}{path}", body) == (404, {"error": "unknown run"})
    assert live.ok("POST", f"/api/runs/{run}/restore") == {"restored": True}
    assert live.ok("GET", f"/api/runs/{run}")["name"] == "Better"
    assert live("POST", f"/api/runs/{run}/restore")[0] == 404


def test_opening_a_list_clears_what_was_deleted_a_while_ago(live, monkeypatch):
    plan = live.plan(FILE)["id"]
    live.ok("DELETE", f"/api/plans/{plan}")
    now = time.time
    monkeypatch.setattr("socio_sim.storage.store.time.time", lambda: now() + 61)
    live.ok("GET", "/api/runs")
    assert live("POST", f"/api/plans/{plan}/restore")[0] == 404


def test_old_run_opens_as_text(live):
    live.store.save("old", {"config": {}, "report_md": "# Report\nAll the text.",
                            "manifest": {"config_hash": "a", "stream_hash": "b"}}, label="Last year")
    row, = live.ok("GET", "/api/runs")["saved"]
    assert (row["id"], row["name"], row["headline"]) == ("old", "Last year", None)
    found = live.ok("GET", "/api/runs/old")
    assert found["text"] == "# Report\nAll the text."
    assert found["report"] is found["plan"] is None and found["same_plan"] == []
    assert live("GET", "/api/runs/old/what-if?campaign=0&click=0&buy=0") == (404, {
        "error": "This run was saved before SocioSim kept plans, so it can only be read."})


# -- the guard

def test_put_has_the_same_limits_as_post(start, live):
    path, body = f"/api/plans/{live.plan(FILE)['id']}", json.dumps({"file": FILE, "seen": 0})
    assert live.raw("PUT", path, body, {"Content-Type": "text/plain"})[0] == 415
    assert live.raw("PUT", path, body, JSON | {"Origin": "http://evil.example"})[0] == 403
    assert start(max_body_bytes=50).raw("PUT", path, body)[0] == 413
    limited = start(rate_limiter=RateLimiter(rate_per_min=1, burst=1))
    assert [limited.raw("PUT", path, body)[0] for _ in range(2)] == [200, 429]
    assert start(token="s3cret").raw("PUT", path, body)[0] == 403


@pytest.mark.parametrize("path", [
    "/api/controls", "/api/plans", "/api/plans/x", "/api/job/x", "/api/runs", "/api/runs/x",
    "/api/runs/x/what-if?campaign=0&click=0&buy=0", "/api/anything-added-later"])
def test_reads_need_the_token_when_the_server_is_shared(start, path):
    shared = start(token="s3cret", expose_token=False)
    assert shared("GET", path) == (403, {"error": "missing or invalid access token"})
    assert shared("GET", path, headers={"X-SocioSim-Token": "s3cret"})[0] in (200, 404)
    assert shared("GET", "/api/health")[0] == shared("GET", "/api/meta")[0] == 200


# -- starters

@pytest.mark.parametrize("starter", STARTERS, ids=lambda s: s.id)
def test_each_starter_is_a_finished_plan_that_runs(starter, tmp_path):
    assert check_file(starter.file)[0] == []
    store = RunStore(tmp_path / "studio.db")
    jobs = JobRunner(store)
    small = starter.file | {"run": {"simulated_people": 100, "repeat_check": False}}
    job = jobs.start_plan(Scenario.model_validate(small), None)
    while (now := jobs.snapshot(job))["status"] == "running":
        time.sleep(0.05)
    assert now["status"] == "done" and store.runs()[0]["headline"]["views"] > 0


def test_trail_shoe_starter_is_the_example_file_with_a_cost():
    example = json.loads((ROOT / "examples" / "scenario_trail_shoe.json").read_text())
    del example["run"]
    example["products"][0]["unit_cost_minor"] = 5400
    assert STARTERS[0].file == example
