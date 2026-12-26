"""Running a plan: steady progress, stopping, and never half a result."""

import os
import subprocess
import sys
import threading
import time

import pytest

from socio_sim.api import jobs as jobs_module
from socio_sim.api.jobs import Busy, JobRunner
from socio_sim.scenario import Scenario
from socio_sim.scenario.report import Report
from socio_sim.storage import RunStore

FILE = {"name": "Small", "currency": "USD", "products": [{"name": "Shoe", "price_minor": 5000}],
        "audience": {"people": 10_000}, "campaigns": [{"budget_minor": 25_000, "weeks": 1}],
        "run": {"simulated_people": 100}}


def plan(**run):
    return Scenario.model_validate(FILE | {"run": {"simulated_people": 100} | run})


@pytest.fixture
def store(tmp_path):
    return RunStore(tmp_path / "studio.db")


@pytest.fixture
def jobs(store):
    runner = JobRunner(store)
    yield runner
    if going := runner.current():
        runner.stop(going["id"])
        wait(runner, going["id"])


def wait(jobs, job, until=lambda j: j["status"] != "running"):
    end = time.monotonic() + 60
    while not until(now := jobs.snapshot(job)):
        assert time.monotonic() < end, now
        time.sleep(0.01)
    return now


def test_a_run_is_saved_with_its_plan_and_report(jobs, store):
    plan_id = store.save_plan(FILE)["id"]
    job = jobs.start_plan(plan(), plan_id)
    going = jobs.current()
    assert going == jobs.snapshot(job) | {"elapsed_s": going["elapsed_s"], "progress": going["progress"],
                                          "day": going["day"]}
    assert set(going) == {"id", "name", "plan_id", "status", "phase", "progress", "day", "days",
                          "elapsed_s", "expected_s", "run_id", "error"}
    assert (going["name"], going["plan_id"], going["status"], going["days"]) == ("Small", plan_id, "running", 7)
    assert going["expected_s"] > 0
    done = wait(jobs, job)
    assert (done["status"], done["progress"], done["error"]) == ("done", 1, None)
    assert done["elapsed_s"] > 0 and jobs.snapshot(job)["elapsed_s"] == done["elapsed_s"]
    assert jobs.current() is None

    row, saved = store.runs()[0], store.run(done["run_id"])
    report = Report.model_validate(saved["report"])
    assert saved["scenario"] == FILE and report.evidence.repeat.same is True
    head = row["headline"]
    c = report.campaigns[0]
    assert (head["views"], head["spend_minor"], head["saw"]) == (c.views, c.spend_minor, c.saw)
    assert (head["verdict"], head["tone"], head["currency"]) == (report.plan.text, report.plan.tone, "USD")
    assert (head["simulated_people"], head["random_seed"]) == (100, 42)
    assert store.plans() == []                                 # it is no longer waiting to be run


def test_a_plan_changed_during_its_run_still_waits_to_be_run(jobs, store):
    plan_id = store.save_plan(FILE)["id"]
    job = jobs.start_plan(plan(repeat_check=False), plan_id)
    store.save_plan(FILE | {"name": "Changed"}, plan_id=plan_id)
    assert wait(jobs, job)["status"] == "done"
    assert [p["file"]["name"] for p in store.plans()] == ["Changed"]


def test_progress_only_goes_up_through_both_passes(jobs):
    job, seen = jobs.start_plan(plan(), None), []
    wait(jobs, job, lambda j: seen.append(j) or j["status"] != "running")
    progress = [j["progress"] for j in seen]
    assert progress == sorted(progress)
    assert list(dict.fromkeys(j["phase"] for j in seen))[:2] == ["running", "repeating"]
    assert max(j["progress"] for j in seen if j["phase"] == "running") <= .5
    assert all(1 <= j["day"] <= 7 for j in seen)


@pytest.mark.parametrize("phase", ["running", "repeating"])
def test_stop_keeps_the_plan_and_saves_no_run(jobs, store, phase):
    plan_id = store.save_plan(FILE)["id"]
    job = jobs.start_plan(plan(), plan_id)
    wait(jobs, job, lambda j: j["phase"] == phase and j["progress"] > 0)
    assert jobs.stop(job)
    assert wait(jobs, job)["status"] == "stopped" and store.runs() == [] and store.plan(plan_id)
    assert len(store.plans()) == 1 and jobs.current() is None
    assert not jobs.stop(job) and not jobs.stop("no such job")


def test_second_run_is_refused_and_names_the_first(jobs):
    job = jobs.start_plan(plan(), None)
    with pytest.raises(Busy) as refused:
        jobs.start_plan(plan(), None)
    assert refused.value.job_id == job
    jobs.stop(job)
    wait(jobs, job)
    assert jobs.start_plan(plan(), None) != job                # the place is free at once


def test_the_old_page_and_the_studio_share_the_one_place(jobs, monkeypatch):
    go = threading.Event()
    monkeypatch.setattr(jobs, "_run", lambda job_id, body: go.wait(30))
    old = jobs.start("run", {})
    for start in (lambda: jobs.start_plan(plan(), None), lambda: jobs.start("compare", {})):
        with pytest.raises(Busy) as refused:
            start()
        assert (refused.value.job_id, str(refused.value)) == (old, "A simulation is still running. One run at a time.")
    go.set()
    wait(jobs, old)
    new = jobs.start_plan(plan(), None)
    with pytest.raises(Busy, match="Small is still running"):
        jobs.start("run", {})
    jobs.stop(new)


def test_a_crash_is_reported_in_plain_words_and_frees_the_slot(jobs, store, monkeypatch):
    def broken(*args):
        raise ValueError("boom")
    monkeypatch.setattr(jobs_module, "build_report", broken)
    job = wait(jobs, jobs.start_plan(plan(repeat_check=False), None))
    assert job["status"] == "error" and store.runs() == []
    assert job["error"] == ("SocioSim hit a problem and the run stopped. Nothing was saved, and your plan "
                            "is unchanged. For a bug report: ValueError: boom")
    monkeypatch.undo()
    assert wait(jobs, jobs.start_plan(plan(repeat_check=False), None))["status"] == "done"


def test_running_out_of_memory_says_what_to_do(jobs, monkeypatch):
    def full(*args, **kwargs):
        raise MemoryError
    monkeypatch.setattr(jobs_module, "run_and_analyze", full)
    assert wait(jobs, jobs.start_plan(plan(), None))["error"] == (
        "This computer ran out of memory. Nothing was saved. Try fewer simulated people.")


def test_nothing_is_saved_when_the_process_dies_mid_run(tmp_path):
    code = f"""
import sys, time
from socio_sim.api.jobs import JobRunner
from socio_sim.scenario import Scenario
from socio_sim.storage import RunStore
file = {FILE!r} | {{"run": {{"simulated_people": 1000}}}}
store = RunStore(sys.argv[1]); jobs = JobRunner(store)
job = jobs.start_plan(Scenario.model_validate(file), store.save_plan(file)["id"])
while not jobs.snapshot(job)["progress"]: time.sleep(.01)
print("going", flush=True); time.sleep(60)
"""
    child = subprocess.Popen([sys.executable, "-c", code, str(tmp_path / "studio.db")],
                             stdout=subprocess.PIPE, text=True, env=os.environ | {"PYTHONPATH": "."})
    try:
        assert child.stdout.readline().strip() == "going"
    finally:
        child.kill()
        child.communicate()
    store = RunStore(tmp_path / "studio.db")
    assert store.runs() == [] and [p["run_id"] for p in store.plans()] == [None]


def test_repeat_check_off_or_too_many_people_is_said_in_the_report(jobs, store, monkeypatch):
    def repeat(**run):
        done = wait(jobs, jobs.start_plan(plan(**run), None))
        return Report.model_validate(store.run(done["run_id"])["report"]).evidence.repeat
    off = repeat(repeat_check=False)
    assert (off.checked, off.same, off.why_not) == (False, None, "The repeat check was turned off.")
    for module in ("socio_sim.scenario.run_size", "socio_sim.scenario.report"):
        monkeypatch.setattr(f"{module}.REPLAY_AGENT_LIMIT", 99)
    many = repeat()
    assert not many.checked and "more than 99 simulated people" in many.why_not
