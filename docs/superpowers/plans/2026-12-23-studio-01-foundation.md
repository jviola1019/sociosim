# Studio Plan 1: Foundation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Commit the existing interface fixes, then replace the hand-written web server with FastAPI while everything a user or test can see stays the same.

**Architecture:** Tests first move behind one helper that starts a server, so the same tests can run against the old server and the new one. The 1,173-line `web/app.py` is then split into focused modules under `socio_sim/api/`. FastAPI routes sit inside one outer security layer that sees every request before any route does. The old server is deleted once both pass.

**Tech Stack:** Python 3.11+, FastAPI 0.168, Uvicorn 0.58, pytest, Playwright. No interface framework in this plan.

**Spec:** [docs/superpowers/specs/2026-12-23-studio-redesign-design.md](../specs/2026-12-23-studio-redesign-design.md), sections 4 and 13 (phases 0 and 1). Sequence: [roadmap](2026-12-23-studio-roadmap.md).

## Global Constraints

- Same behaviour: every URL, status code, JSON field and header listed in Task 4 stays as it is today. The current interface keeps working unchanged.
- Test assertions are never edited in this plan. Only imports and server start-up lines change. The three exceptions are named in Task 5.
- The three locked event-stream baselines in `tests/test_determinism_regression.py` stay unchanged.
- The core (`engine`, `ads`, `analytics`, `validation`) never imports `socio_sim.api`.
- New runtime dependencies: `fastapi>=0.168,<1` and `uvicorn>=0.58,<1` only. Use plain `uvicorn`, not `uvicorn[standard]`.
- FastAPI's `/docs`, `/redoc` and `/openapi.json` stay off: they load scripts from another site, which the security policy blocks.
- Bind to `127.0.0.1` by default. No new outbound request of any kind.
- Commit messages end with `Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>`. Never commit to `main`. Merging is the owner's decision.

**FULL CHECK** (named in the steps below; the test groups run at the same time):

```bash
ruff check socio_sim tests run.py scripts examples; echo "lint $?"
B="tests/test_a11y_axe.py tests/test_e2e_playwright.py tests/test_persona_flows.py"
W="tests/test_web.py tests/test_security.py tests/test_ops.py tests/test_store.py tests/test_presets.py tests/test_pipeline.py"
(python -m pytest -q $B; echo "browser $?") & (python -m pytest -q $W; echo "web $?") &
(python -m pytest -q $(for f in $B $W; do echo "--ignore=$f"; done); echo "rest $?") & wait
for s in evidence_gate claim_scan secret_scan numeric_provenance_scan asset_qa; do python scripts/$s.py >/dev/null; echo "$s $?"; done
```

Expected: every line ends in `0`. The suite held 494 tests on 2026-12-23. The count may only grow.

## Review Focus

1. **A route crashes.** The user sees a plain error, never internal detail, and the security headers are still sent. Test in Task 4.
2. **An upload without a stated size** (chunked). It is refused with 411, not read into memory. Test in Task 4.
3. **The port is already in use.** The console says so and names a fix, instead of printing a traceback. On Windows two programs can otherwise share a port silently. Test in Task 5.
4. **Ctrl+C while a simulation runs.** The program stops within a few seconds. Test in Task 5.
5. **The page is opened as `localhost` or `[::1]`** instead of `127.0.0.1`. It works, and saving still works. Test in Task 4.

---

### Task 1: Commit the existing fixes and the approved design

**Files:**
- Modify: `tests/test_claim_scan.py:97`, `tests/test_e2e_playwright.py:53,91-96` (layout only)
- Modify: `CHANGELOG.md`
- Commit as they stand: `scripts/claim_scan.py`, `socio_sim/web/static/app.js`, `socio_sim/web/static/style.css`, `tests/test_a11y_axe.py`, `docs/UI_INVESTIGATION_PLAN_2026-12-23.md`, `docs/superpowers/`

**Interfaces:**
- Produces: branch `feat/studio-01-foundation`, on which every later task commits.

- [ ] **Step 1: Create the branch.** Run `git switch -c feat/studio-01-foundation`. The uncommitted files come with it.
- [ ] **Step 2: Confirm the starting failures.** Run `ruff check socio_sim tests run.py scripts examples`. Expected: `Found 9 errors`, all in the two test files above.
- [ ] **Step 3: Fix the layout only.** Put each statement that shares a line on its own line, remove the trailing spaces on line 53, and end `test_claim_scan.py` with a newline. Change no assertion.
- [ ] **Step 4: Run FULL CHECK.** Expected: all `0`.
- [ ] **Step 5: Read `git diff` once in full.** These edits came from another tool. Anything beyond what `docs/UI_INVESTIGATION_PLAN_2026-12-23.md` describes is reported to the owner before committing.
- [ ] **Step 6: Commit in two parts.**

```bash
git add scripts/claim_scan.py socio_sim/web/static tests CHANGELOG.md docs/UI_INVESTIGATION_PLAN_2026-12-23.md
git commit -m "fix(ui): preset reset, narrow layout, keyboard focus and dark-mode contrast"
git add docs/superpowers
git commit -m "docs: approved studio design, control catalogue and plans"
```

### Task 2: One way to start a server in tests

Seven test files each start the old server by hand. They move behind one helper, so Task 5 can switch servers in one place.

**Files:**
- Create: `tests/live_server.py`, `tests/test_live_server.py`
- Modify: `tests/test_web.py`, `tests/test_security.py`, `tests/test_ops.py`, `tests/test_store.py`, `tests/test_persona_flows.py`, `tests/test_a11y_axe.py`, `tests/test_e2e_playwright.py`

**Interfaces:**
- Produces, in `tests/live_server.py`:

```python
@dataclass
class LiveServer:
    base: str            # "http://127.0.0.1:<port>"
    port: int
    def stop(self) -> None: ...      # returns only when the port is closed; safe to call twice

def start_live_server(*, token: str | None = None, expose_token: bool = True,
                      store: RunStore | None = None,
                      max_body_bytes: int | None = None) -> LiveServer: ...
```

- [ ] **Step 1: Write the failing test**

```python
def test_stop_closes_the_port_and_restores_the_store(tmp_path):
    before = app._STORE
    srv = start_live_server(store=RunStore(tmp_path / "db.sqlite"))
    assert json.loads(urllib.request.urlopen(srv.base + "/api/runs").read())["count"] == 0
    srv.stop(); srv.stop()
    assert app._STORE is before
    with pytest.raises(urllib.error.URLError):
        urllib.request.urlopen(srv.base + "/api/health", timeout=2)
```

- [ ] **Step 2: Run it.** `python -m pytest -q tests/test_live_server.py`. Expected: FAIL, no module `tests.live_server`.
- [ ] **Step 3: Implement the helper over today's `ThreadingHTTPServer` and `app.Handler`.** `store` and `max_body_bytes` replace `app._STORE` and `app.MAX_BODY_BYTES`, and `stop()` puts them back.
- [ ] **Step 4: Run it again.** Expected: PASS.
- [ ] **Step 5: Convert the seven files.** Replace every `ThreadingHTTPServer(..., app.Handler)` block, local `_boot` and `_serve`, and every `monkeypatch.setattr(app, "_STORE" or "MAX_BODY_BYTES", ...)` that feeds a live server. Leave the two tests that patch `ThreadingHTTPServer` itself for Task 5.
- [ ] **Step 6: Check nothing was missed.** `git grep -n "app.Handler" -- tests` lists only `tests/live_server.py`.
- [ ] **Step 7: Run FULL CHECK, then commit** `test: start every live server through one helper`.

### Task 3: Split the server file into focused modules

Code moves, behaviour does not. The old request handler stays in `web/app.py` and imports what it needs.

**Files:**
- Create: `socio_sim/api/__init__.py` and the modules below
- Modify: `socio_sim/web/app.py`, `socio_sim/web/store.py:137` (comment), `socio_sim/pipeline.py:4` (comment)
- Modify: `scripts/provenance_allowlist.json:267`, `socio_sim/data/scenario_assumptions.json:709`, `SOURCE_LEDGER.md:76`
- Test: `tests/test_api_layout.py`; imports in `tests/test_web.py`, `test_security.py`, `test_presets.py`, `test_pipeline.py`, `test_numeric_provenance.py`

**Interfaces:**
- Produces (same bodies as today, leading underscore dropped):

| Module | Names |
|---|---|
| `api/security.py` | `SECURITY_HEADERS`, `MAX_BODY_BYTES`, `RateLimiter`, `host_allowed(headers, allowed_hosts=frozenset()) -> bool` |
| `api/run_request.py` | `build_config(body) -> RunConfig`, `normalize_campaign_specs(body) -> list[dict]`, `campaigns_fn(body)`, `profile_scales()`, `PROFILES`, `CAMPAIGN_ECON_DEFAULTS`, `DEFAULT_EU_OPTOUT_RATE`, `DEFAULT_HUMAN_REVIEW_ACCURACY`, `DEFAULT_APPEAL_GRANT_FP_RATE` |
| `api/results.py` | `jsonable(obj)`, `chart_data(result, summary)`, `sample_feed(result, limit=9)`, `build_payload(analysis, cfg, body, n_replicates, elapsed_s) -> dict` |
| `api/metadata.py` | `asset_web_path(rec)`, `asset_registry()`, `seed_protocol_status(root_seed=None)`, `commit_sha()` |
| `api/static_files.py` | `STATIC_DIR`, `CONTENT_TYPES`, `safe_static_path(suffix)` |
| `api/jobs.py` | `class JobRunner(store: RunStore)` with `start(kind: Literal["run", "compare"], body: dict) -> str` and `snapshot(job_id: str) -> dict \| None` |

- [ ] **Step 1: Write the failing test**

```python
def test_core_does_not_import_the_server():
    root = Path(socio_sim.__file__).parent
    files = [f for f in root.rglob("*.py") if f.relative_to(root).parts[0] not in {"api", "web"}]
    bad = [str(f) for f in files if re.search(r"socio_sim\.(api|web)\b.*", _code_only(f))]
    assert files and bad == []

def test_job_runner_reports_unknown_jobs_and_finishes_a_run(tmp_path):
    jobs = JobRunner(RunStore(tmp_path / "db.sqlite"))
    assert jobs.snapshot("nope") is None
    jid = jobs.start("run", {"profile": "test", "n_agents": 40, "n_ticks": 6, "verify_replay": False})
    job = wait_until_done(jobs, jid, timeout_s=60)
    assert job["status"] == "done" and job["result"]["n_events"] > 0
```

`_code_only` returns the file's import lines, found with `ast`, so comments do not count.

- [ ] **Step 2: Run it.** Expected: FAIL, no module `socio_sim.api`.
- [ ] **Step 3: Move the code by the table.** `JobRunner` owns the job dictionary, its lock and the worker threads. `snapshot` returns a copy taken under the lock, as `GET /api/job` does today (audit item F-03).
- [ ] **Step 4: Move the two path-keyed records.** The allowlist key becomes `socio_sim/api/security.py::MAX_BODY_BYTES`. The registry path becomes `socio_sim.api.run_request.CAMPAIGN_ECON_DEFAULTS`. Without this the provenance scan fails with "stale".
- [ ] **Step 5: Update test imports.** No assertion changes.
- [ ] **Step 6: Check size.** `wc -l socio_sim/web/app.py socio_sim/api/*.py`. Expected: `web/app.py` under 420 lines, and no `api` module over 400.
- [ ] **Step 7: Run FULL CHECK, then commit** `refactor(api): split the web server into focused modules`.

### Task 4: The FastAPI application

**Files:**
- Create: `socio_sim/api/state.py`, `socio_sim/api/guard.py`, `socio_sim/api/app.py`, `socio_sim/api/routes/{__init__,meta,runs,files}.py`
- Modify: `pyproject.toml` (dependencies), `requirements.txt`, `tests/live_server.py`
- Test: `tests/test_api_guard.py`

**Interfaces:**
- Consumes: every name in Task 3's table.
- Produces:

```python
@dataclass
class ServerState:                       # api/state.py
    store: RunStore
    jobs: JobRunner
    access_token: str | None = None
    expose_token: bool = True
    allowed_hosts: frozenset[str] = frozenset()
    rate_limiter: RateLimiter | None = None
    max_body_bytes: int = MAX_BODY_BYTES

def create_app(state: ServerState) -> FastAPI: ...        # api/app.py, routes only
def build_asgi(state: ServerState) -> ASGIApp: ...        # Guard(create_app(state), state)
```

**The guard** (`api/guard.py`, plain ASGI, wrapped around the whole app, not added with `add_middleware`, so that crash responses pass through it). It adds `SECURITY_HEADERS` to every response and applies these checks in order. Bodies are `{"error": "<text>"}`.

| Applies to | Check | Status and text |
|---|---|---|
| GET | Host not allowed | 403 `host rejected` |
| GET on `/api/creative`, `/api/job*`, `/api/runs*` when `expose_token` is false | Token | 403 `missing or invalid access token` |
| POST, DELETE | Host, then Origin or Referer | 403 `cross-origin request rejected` |
| POST, DELETE | Token, if the server has one (constant-time compare) | 403 `missing or invalid access token` |
| POST | Rate limit | 429 `rate limit exceeded; retry shortly` |
| POST | Content type is not `application/json` | 415 `Content-Type must be application/json` |
| POST | No `Content-Length` | 411 `Content-Length required` |
| POST | Too large | 413 `request body too large` |

**The routes**

| Route | Returns |
|---|---|
| `GET /`, `/index.html`, `/static/{path}` | Files through `safe_static_path`, types from `CONTENT_TYPES` |
| `GET /api/health`, `/api/ready`, `/api/meta` | As today; `/api/ready` answers 503 when not ready |
| `GET /api/job/{id}`, `/api/runs`, `/api/runs/{id}`, `/api/runs/{id}/export?fmt=`, `/api/creative` | As today, with the same 404 texts |
| `POST /api/run`, `/api/compare` | `{"job_id": ...}`; 400 `invalid JSON`, or 400 `<ErrorType>: <message>` from `build_config` and `normalize_campaign_specs` |
| `DELETE /api/runs/{id}` | `{"deleted": bool}`, 404 when nothing was deleted |

Bodies are read as raw JSON, not through a Pydantic model, so error texts stay as they are. Typed request bodies arrive with the new interface in plan 3.

- [ ] **Step 1: Write the failing tests**

```python
def test_crash_hides_detail_and_keeps_headers(monkeypatch):
    monkeypatch.setattr("socio_sim.api.routes.meta.commit_sha", _raise("secret detail"))
    status, headers, body = get("/api/health")
    assert status == 500 and json.loads(body) == {"error": "internal error"}
    assert "secret" not in body and headers["X-Frame-Options"] == "DENY"

def test_chunked_upload_is_refused_unread():
    assert post_chunked("/api/run", b'{"profile":"test"}') == (411, "Content-Length required")

def test_unknown_path_is_json_404():
    assert get("/nope")[0] == 404 and json.loads(get("/nope")[2]) == {"error": "not found"}

@pytest.mark.parametrize("host", ["localhost", "[::1]"])
def test_other_loopback_names_can_read_and_write(host):
    h = {"Host": f"{host}:8765", "Origin": f"http://{host}:8765"}
    assert get("/api/health", h)[0] == 200 and post("/api/run", SMALL_RUN, h)[0] == 200

def test_interactive_docs_are_off():
    assert [get(p)[0] for p in ("/docs", "/redoc", "/openapi.json")] == [404, 404, 404]
```

- [ ] **Step 2: Install and run.** `python -m pip install -e .[dev,e2e]`, then `python -m pytest -q tests/test_api_guard.py`. Expected: FAIL, no module `socio_sim.api.app`.
- [ ] **Step 3: Implement state, guard, routes and app.** Register one handler each for `HTTPException` (404 gives `not found`) and `Exception` (`internal error`; the traceback goes to the server's own log).
- [ ] **Step 4: Teach the helper both servers.** `start_live_server` reads `SOCIOSIM_TEST_BACKEND`, `stdlib` (default) or `fastapi`. For FastAPI it binds a socket, runs `uvicorn.Server(...).run(sockets=[sock])` in a thread, waits for `started`, and stops with `should_exit`.
- [ ] **Step 5: Run the new tests, then the whole suite against the new server.** `SOCIOSIM_TEST_BACKEND=fastapi` with FULL CHECK. Expected: all `0`. This is the spec's phase 1 test: the 41 web and 28 security tests pass against FastAPI.
- [ ] **Step 6: Run FULL CHECK against the old server too.** Expected: all `0`.
- [ ] **Step 7: Commit** `feat(api): FastAPI server with the existing behaviour and guards`.

### Task 5: Switch over and delete the old server

**Files:**
- Create: `socio_sim/api/server.py`, `tests/test_server_start.py`
- Delete: `socio_sim/web/app.py`
- Modify: `run.py:427-429`, `tests/live_server.py`, `tests/test_security.py` (three tests), `Dockerfile` (comment)

**Interfaces:**
- Produces, in `socio_sim/api/server.py`:

```python
def build_state(host: str) -> ServerState: ...    # reads SOCIOSIM_ACCESS_TOKEN and SOCIOSIM_ALLOWED_HOSTS
def serve(host: str = "127.0.0.1", port: int = 8765, open_browser: bool = True) -> int: ...  # exit code
```

- [ ] **Step 1: Write the failing tests**

```python
def test_busy_port_is_explained(capsys):
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0)); s.listen()
        port = s.getsockname()[1]
        assert serve(port=port, open_browser=False) == 1
    out = capsys.readouterr().out
    assert f"Port {port} is already in use" in out and f"--port {port + 1}" in out

def test_stop_is_quick_while_a_simulation_runs():
    srv = start_live_server()
    post(srv, "/api/run", {"profile": "quick", "verify_replay": False})
    t = time.monotonic(); srv.stop()
    assert time.monotonic() - t < 6
```

- [ ] **Step 2: Run them.** Expected: FAIL, no module `socio_sim.api.server`.
- [ ] **Step 3: Implement.** Move the start-up rules from today's `serve()` into `build_state` with the same `RuntimeError` texts. `serve` binds the socket itself, so it can report a busy port, and passes it to Uvicorn. Use `SO_EXCLUSIVEADDRUSE` on Windows and `SO_REUSEADDR` elsewhere. Uvicorn settings: `log_level="warning"`, `access_log=False`, `server_header=False`, `timeout_graceful_shutdown=3`.
- [ ] **Step 4: Convert the three start-up tests** (`test_non_loopback_serve_requires_explicit_allowed_hosts`, `test_f01_expose_token_hidden_when_access_token_env_set`, `test_f04_remote_bind_error_names_cleartext_token_risk`) to call `build_state(host)`. The errors matched, `allowed_hosts` and `expose_token` checks stay the same.
- [ ] **Step 5: Delete the old server.** `git rm socio_sim/web/app.py`; drop the environment switch from the helper; `run.py` returns `serve(...)`.
- [ ] **Step 6: Check nothing refers to it.** `git grep -nE "web\.app|web/app|ThreadingHTTPServer|SOCIOSIM_TEST_BACKEND" -- '*.py' '*.json' '*.yml' Dockerfile Makefile` prints nothing.
- [ ] **Step 7: Try it by hand.** `python run.py --web --no-open`, open the page, run the Quick profile, open History, export the report, press Ctrl+C. Record what happened in the commit body.
- [ ] **Step 8: Run FULL CHECK, then commit** `feat(api)!: serve the console with FastAPI and remove the old server`.

### Task 6: Packaging, security notes and handoff

**Files:**
- Modify: `.github/workflows/ci.yml`, `.github/workflows/release.yml`, `Makefile` (installed-wheel smoke), `scripts/wheel_qa.py`
- Modify: `SECURITY.md`, `README.md`, `CHANGELOG.md`, `HANDOFF.md`, `AUDIT_LOG.md`, `socio_sim/web/store.py` (docstring)

- [ ] **Step 1: Extend the package checks.** `wheel_qa.py` requires `socio_sim/api/app.py` and `socio_sim/web/static/index.html` in the wheel. The three installed-wheel smokes also run:

```python
from socio_sim.api.app import build_asgi
from socio_sim.api.server import build_state
assert build_asgi(build_state("127.0.0.1"))
```

- [ ] **Step 2: Run them.** `rm -rf build dist && python -m build --wheel && python scripts/wheel_qa.py`, then `bandit -q -r socio_sim -ll`, `pip-audit --skip-editable` and `python scripts/license_inventory.py`, at the same time. Expected: all exit 0. Look at `build/` and `dist/` before deleting them; both are generated and ignored by git.
- [ ] **Step 3: Update `SECURITY.md`.** Point each control at its new location. Add two notes. First, a request so malformed that Uvicorn cannot read it gets a fixed plain-text 400 without the security headers and never reaches the app. Second, FastAPI brings in `opentelemetry-api`, which sends nothing unless a separate exporter is installed, and none is.
- [ ] **Step 4: Update the remaining documents.** CHANGELOG, a context-reset packet in HANDOFF, AUDIT_LOG with quoted check output, and any sentence saying the server needs no installation.
- [ ] **Step 5: Run the coverage gate.** `python -m pytest -q --cov=socio_sim --cov-fail-under=85`. Expected: 85% or more.
- [ ] **Step 6: Commit** `docs: security notes, changelog and handoff for the FastAPI server`, push the branch and open a pull request. The owner merges.
