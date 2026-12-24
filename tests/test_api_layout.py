"""The simulation core must stay usable without any server code."""

import ast
import json
import time
from pathlib import Path

import pytest

import socio_sim
from socio_sim.api.jobs import JobRunner
from socio_sim.web.store import RunStore


def _imported_modules(path: Path) -> set[str]:
    found = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            found |= {a.name for a in node.names}
        elif isinstance(node, ast.ImportFrom) and node.module:
            found |= {f"{node.module}.{a.name}" for a in node.names}
    return found


def test_core_does_not_import_the_server():
    root = Path(socio_sim.__file__).parent
    files = [f for f in root.rglob("*.py")
             if f.relative_to(root).parts[0] not in {"api", "web"}]
    bad = {str(f): m for f in files for m in _imported_modules(f)
           if f"{m}.".startswith(("socio_sim.api.", "socio_sim.web."))}
    assert files and bad == {}


def _wait_until_done(jobs: JobRunner, job_id: str, timeout_s: float = 60) -> dict:
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        job = jobs.snapshot(job_id)
        if job["status"] != "running":
            return job
        time.sleep(0.05)
    pytest.fail("job did not finish")


def test_job_runner_reports_unknown_jobs_and_finishes_a_run(tmp_path):
    jobs = JobRunner(RunStore(tmp_path / "db.sqlite"))
    assert jobs.snapshot("nope") is None
    job_id = jobs.start("run", {"profile": "test", "n_agents": 40, "n_ticks": 6,
                                "verify_replay": False, "label": "mine"})
    job = _wait_until_done(jobs, job_id)
    assert job["status"] == "done" and job["result"]["n_events"] > 0
    assert json.dumps(job, allow_nan=False)
    assert [r["label"] for r in jobs.store.list()] == ["mine"]


def test_job_runner_reports_a_failed_run_instead_of_hanging(tmp_path):
    jobs = JobRunner(RunStore(tmp_path / "db.sqlite"))
    job = _wait_until_done(jobs, jobs.start("run", {"profile": "made_up"}))
    assert job["status"] == "error" and "made_up" not in job.get("phase", "")
    assert job["error"].startswith("ValueError: profile")
