"""Run simulations in background threads and report their progress."""

from __future__ import annotations

import threading
import time
import uuid
from typing import Literal

from socio_sim.api.results import build_payload, jsonable
from socio_sim.api.run_request import build_config, campaigns_fn
from socio_sim.experiments.compare import compare
from socio_sim.llm_bootstrap import (DEFAULT_HOST, ensure_model,
                                     ensure_server, server_up)
from socio_sim.pipeline import _headline_metrics, run_and_analyze
from socio_sim.web.store import RunStore


class JobRunner:
    def __init__(self, store: RunStore):
        self.store = store
        self._jobs: dict[str, dict] = {}
        self._lock = threading.Lock()

    def start(self, kind: Literal["run", "compare"], body: dict) -> str:
        job_id = uuid.uuid4().hex[:12]
        with self._lock:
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
            return dict(job) if job else None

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
