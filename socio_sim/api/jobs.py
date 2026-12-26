"""Run simulations in background threads and report their progress."""

from __future__ import annotations

import logging
import threading
import time
import uuid
from collections.abc import Callable
from typing import Literal

from socio_sim.api.results import build_payload, jsonable
from socio_sim.api.run_request import build_config, campaigns_fn
from socio_sim.experiments.compare import compare
from socio_sim.llm_bootstrap import (DEFAULT_HOST, ensure_model,
                                     ensure_server, server_up)
from socio_sim.pipeline import _headline_metrics, run_and_analyze
from socio_sim.scenario.compile import CompiledRun, compile_scenario
from socio_sim.scenario.definition import Scenario
from socio_sim.scenario.report import Report, build_report, headline, plan_hash
from socio_sim.scenario.results import real_size_results
from socio_sim.scenario.run_size import expected_load, is_repeated
from socio_sim.storage import RunStore


class Busy(Exception):
    """Something is already running. Two at once would share this computer's memory."""

    def __init__(self, job_id: str, name: str):
        super().__init__(f"{name} is still running. One run at a time.")
        self.job_id, self.name = job_id, name


class _Stopped(Exception):
    pass


class JobRunner:
    def __init__(self, store: RunStore):
        self.store = store
        self.on_saved: Callable[[Report], None] = lambda report: None       # told of each finished plan
        self._jobs: dict[str, dict] = {}
        self._current: str | None = None        # the plan being run
        self._lock = threading.Lock()

    def start_plan(self, s: Scenario, plan_id: str | None) -> str:
        """Run a plan and save the result. `Busy` while anything else runs."""
        c = compile_scenario(s)
        plan = self.store.plan(plan_id) if plan_id else None
        job_id = uuid.uuid4().hex[:12]
        with self._lock:
            self._refuse_if_busy()
            self._current = job_id
            # Keys with an underscore stay in here.
            self._jobs[job_id] = {
                "id": job_id, "name": s.name, "plan_id": plan_id, "status": "running",
                "phase": "running", "progress": 0.0, "day": 1, "days": c.config.n_ticks // 24,
                "elapsed_s": 0.0, "run_id": None, "error": None,
                "expected_s": 60 * expected_load(c.config, s.run.repeat_check)[0],
                "_started": time.monotonic(), "_stop": False}
        threading.Thread(target=self._run_plan, args=(job_id, s, c, plan), daemon=True).start()
        return job_id

    def _refuse_if_busy(self) -> None:
        """Call it with the lock held. Runs of the old page have no name."""
        for job_id, job in self._jobs.items():
            if job["status"] == "running":
                raise Busy(job_id, job.get("name", "A simulation"))

    def stop(self, job_id: str) -> bool:
        """Ask a plan's run to stop. False if it is over, or already being saved."""
        with self._lock:
            job = self._jobs.get(job_id, {})
            if job_id != self._current or job["phase"] == "saving":
                return False
            job["_stop"] = True
            return True

    def busy(self) -> bool:
        with self._lock:
            return any(job["status"] == "running" for job in self._jobs.values())

    def current(self) -> dict | None:
        """The plan being run."""
        return self.snapshot(self._current) if self._current else None

    def clear(self) -> None:
        """Delete everything. `Busy` while anything runs, which would be saved
        afterwards; and nothing can start until it is done."""
        with self._lock:
            self._refuse_if_busy()
            self.store.clear()
            self._jobs.clear()          # results of the old page

    def _run_plan(self, job_id: str, s: Scenario, c: CompiledRun, plan: dict | None) -> None:
        end, report = {"status": "done", "run_id": job_id, "progress": 1.0}, None
        try:
            report = self._simulate_and_save(job_id, s, c, plan)
        except _Stopped:
            end = {"status": "stopped"}
        except MemoryError:
            end = {"status": "error", "error": "This computer ran out of memory. Nothing was saved. "
                                               "Try fewer simulated people."}
        except Exception as exc:
            logging.getLogger(__name__).exception("The run of %r failed", s.name)
            end = {"status": "error", "error": (
                "SocioSim hit a problem and the run stopped. Nothing was saved, and your plan is "
                f"unchanged. For a bug report: {type(exc).__name__}: {exc}")}
        with self._lock:
            job = self._jobs[job_id]
            job.update(end, elapsed_s=time.monotonic() - job.pop("_started"))
            self._current = None
        if report:
            self.on_saved(report)

    def _simulate_and_save(self, job_id: str, s: Scenario, c: CompiledRun, plan: dict | None) -> Report:
        job, repeat = self._jobs[job_id], is_repeated(c.config, s.run.repeat_check)

        def step(**fields) -> None:
            with self._lock:
                if job["_stop"]:
                    raise _Stopped
                job.update(fields)

        def on_hour(hour: int, hours: int) -> None:
            passed = (hour + hours * (job["phase"] == "repeating")) / hours
            step(progress=passed / (2 if repeat else 1), day=(hour - 1) // 24 + 1)

        a = run_and_analyze(
            c.config, write=False, verify_replay=repeat, campaigns_fn=c.campaigns,
            progress_callback=on_hour,
            on_phase=lambda phase: step(phase="repeating") if phase == "verifying replay" else None)
        step(phase="saving")
        report = build_report(s, c, a, real_size_results(a.result, s, c))
        self.store.save_run(
            job_id, name=s.name, scenario=s.model_dump(mode="json", exclude_unset=True),
            plan_hash=plan_hash(s), headline=headline(report).model_dump(),
            report=report.model_dump(mode="json"), elapsed_s=time.monotonic() - job["_started"])
        if plan:
            self.store.plan_was_run(plan["id"], job_id, seen=plan["updated_at"])
        return report

    def start(self, kind: Literal["run", "compare"], body: dict) -> str:
        """For the old page. `Busy` while anything else runs."""
        job_id = uuid.uuid4().hex[:12]
        with self._lock:
            self._refuse_if_busy()
            self._jobs[job_id] = {"status": "running", "progress": 0.0,
                                  "tick": 0, "phase": "queued"}
        target = self._compare if kind == "compare" else self._run
        threading.Thread(target=self._guarded, args=(target, job_id, body),
                         daemon=True).start()
        return job_id

    def snapshot(self, job_id: str) -> dict | None:
        """A copy taken under the lock (F-03): workers insert keys, and
        iterating a live dict while it resizes raises."""
        with self._lock:
            job = self._jobs.get(job_id)
            if job is None:
                return None
            now = {k: v for k, v in job.items() if not k.startswith("_")}
            if "_started" in job:
                now["elapsed_s"] = time.monotonic() - job["_started"]
            return now

    def _set(self, job_id: str, **fields) -> None:
        with self._lock:
            self._jobs[job_id].update(fields)

    def _guarded(self, target, job_id: str, body: dict) -> None:
        try:
            target(job_id, body)
            self._set(job_id, status="done", progress=1.0)
        except Exception as exc:
            self._set(job_id, status="error", error=f"{type(exc).__name__}: {exc}")

    def _run(self, job_id: str, body: dict) -> None:
        cfg = build_config(body)
        self._set(job_id, n_ticks=cfg.n_ticks)
        # Preview (1) vs Research (N replicates -> Monte Carlo intervals).
        n_replicates = max(1, min(int(body.get("n_replicates", 1) or 1), 200))

        def on_phase(phase):
            self._set(job_id, phase=phase)

        # On-demand local LLM bootstrap so the dashboard's ollama mode works
        # without separate setup (skip for user-supplied openai_compatible).
        if cfg.content_mode == "ollama" and not server_up(DEFAULT_HOST):
            on_phase("starting local LLM")
            ensure_server(DEFAULT_HOST, log=on_phase)
            on_phase("loading model")
            ensure_model(cfg.llm_model or "qwen2.5:0.5b", DEFAULT_HOST, log=on_phase)
        started = time.time()

        # Same run → analyze → verify pipeline the CLI and examples use.
        analysis = run_and_analyze(
            cfg, verify_replay=bool(body.get("verify_replay", cfg.n_agents <= 2000)),
            n_replicates=n_replicates, campaigns_fn=campaigns_fn(body),
            progress_callback=lambda tick, total: self._set(
                job_id, progress=tick / total, tick=tick),
            on_phase=on_phase)
        payload = build_payload(analysis, cfg, body, n_replicates,
                                time.time() - started)
        self._set(job_id, result=payload)
        # Persist to the run database so it appears in History and can be
        # reopened, compared, or exported later.
        try:
            self.store.save(job_id, payload, label=body.get("label", ""))
        except Exception as exc:
            self._set(job_id, history_warning=f"{type(exc).__name__}: {exc}")

    def _compare(self, job_id: str, body: dict) -> None:
        """Baseline-vs-intervention experiment (common random numbers).
        `body` is a normal run config; `body["intervention"]` holds the overrides
        that define the intervention arm; `compare_replicates` sets N."""
        n = max(2, min(int(body.get("compare_replicates", 10) or 10), 100))
        self._set(job_id, phase="comparing (baseline vs intervention)")
        base = build_config(body)
        interv = build_config({**body, **(body.get("intervention") or {})})
        res = compare(base, interv, n, _headline_metrics,
                      campaigns_fn=campaigns_fn(body))
        self._set(job_id, result=jsonable({
            "compare": res, "n_replicates": n,
            "baseline_jurisdictions": list(base.jurisdictions),
            "intervention_jurisdictions": list(interv.jurisdictions),
            "provenance": "crn-paired-monte-carlo",
        }))
