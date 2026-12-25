# Studio Interface Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replace the old web page with SocioSim Studio: a guided setup, runs you can stop, compare and repeat, and results that a finance or marketing user can read without help.

**Architecture:** The Python side comes first: a verdict, a typed report, storage and routes, each tested without a browser. The React interface is then built on those routes, page by page, next to the old page. The last build task switches over and deletes the old page. Every figure and every verdict is worked out in Python; the browser only formats them.

**Tech Stack:** Python 3.11+, FastAPI, pydantic 2, SQLite. React 19.3.1, TypeScript 7.1.2, Vite 8.4.6, `@vitejs/plugin-react` 6.4.0. Tests: pytest, Playwright, axe, `node --test`. No router, state, chart or component library.

**Spec:** the [studio design](../specs/2026-12-23-studio-redesign-design.md) and its [control catalogue](../specs/2026-12-23-control-catalogue.md). The approved [mockup](../specs/mockups/2026-12-24-studio/README.md) decides layout and wording wherever it and the design differ.

## Global Constraints

- Assumptions are never shown as measured evidence.
- The three locked stream hashes in `tests/test_determinism_regression.py` do not change, and `python scripts/seed_protocol_eval.py --verify-committed` exits 0.
- No new `RunConfig` field and no change to how the engine behaves. Scenario files from plan 2 still open; `schema_version` stays 1 because every new field is optional.
- A new scenario control lands in the same commit as the result it changes and its case in `tests/test_controls_live.py`.
- The core (`scenario/`, `storage/`, engine) never imports `socio_sim.api`.
- TypeScript types are generated from the server's models, never typed by hand.
- Users never need Node. The built interface is committed and ships inside the Python package.
- Nothing leaves the computer, except one request when the user presses "Get today's rate".
- Interface words come from the mockup: American spelling, sentence case, and none of "agent", "tick", "holdout", "CPM", "CTR", "ROAS".
- WCAG 2.2 AA is the target, checked by axe and scripted keyboard tests. No ADA or full conformance is claimed.
- The evidence, claim, secret, numeric provenance and asset scans, and ruff, pass after every task.

## Review Focus

1. **SocioSim is closed in the middle of a run.** The setup is kept, no half-finished run is listed, and the page says what happened. (Tasks 4 and 9)
2. **The same plan is open in two tabs, or a second run is started.** Newer work is never silently replaced, and the page points to the run already going. (Tasks 4 and 5)
3. **Numbers typed the way people write them:** "1.200,50", "$1,200", "1 200", yen with a decimal, dinars with three. They are read correctly or refused with a reason, and never cleared. (Task 8)
4. **A file with several products and campaigns, or from a newer version.** Nothing in it is dropped, or it is refused with a reason. (Tasks 5 and 8)
5. **A product called `=1+1` or `<b>Shoe</b>`.** It stays plain text on screen, in print and in a spreadsheet. (Task 13)

## Calls for the owner to check

| Call | Why |
|---|---|
| The built interface is committed to the repository | A checkout, Docker and the package keep working without Node. A new CI job, `interface`, rebuilds it and fails if the committed copy differs. Making that job a required check is the owner's decision once it has passed |
| Saved results stay in the table they are in | The design moves them to a new table. Adding columns is safer and does the same job. The database is still backed up first |
| Runs from the studio do not write the event file (about 30 MB) | A run can be repeated exactly from its plan and seed. The command line still writes it |
| Setup accepts several products and campaigns | The mockup shows one of each, but the file allows 20. The page adds "Add another" and a picker, so an imported file loses nothing |
| "Not run yet" list on the Runs page | The mockup has no way back to a plan that was started and left |
| One run at a time | Each run uses up to 1.5 GB of memory |

**Left out until a later plan, as the roadmap says:** group and positioning fields (3b);
pictures, headline, text, button, business name, description and post writer (4); start month
and the year ahead (5); product type, returns, fees, Money and Financials (6). Post cards show
topic, author, likes and labels, but no invented wording. Also left out: number and date style and shortened amounts, because the browser's own
settings decide them, and the crowd filling up during a run.

## File map

| Path | Holds |
|---|---|
| `socio_sim/scenario/definition.py` | New fields; `help` and `fix` text per control; `check_file` |
| `socio_sim/scenario/judge.py` | Low, expected and high outcomes, and the verdict |
| `socio_sim/scenario/report.py` | Typed report: everything the result tabs show |
| `socio_sim/storage/store.py` | Runs, plans, preferences, migration, backup. Replaces `web/store.py` |
| `socio_sim/api/models.py` | Request and response models |
| `socio_sim/api/routes/plans.py`, `preferences.py`; `runs.py` | The routes in tasks 5 and 6 |
| `socio_sim/api/exchange.py` | The one outside request |
| `scripts/build_types.py` | Writes `frontend/src/api.gen.ts` |
| `frontend/` | `src/main.tsx`, `app.tsx`, `router.ts`, `api.ts`, `format.ts`, `model.ts`, `ui.tsx`, `crowd.tsx`, `charts.tsx`, `style.css`, one file per page in `src/pages/`, tests beside them |
| `socio_sim/web/static/app/` | The built interface: `index.html`, `app.js`, `index.css`, font, `licenses.txt` |
| `socio_sim/data/starters/*.json` | Trail shoe, veg box, bike repair |
| `tests/studio.py`, `tests/test_studio_*.py` | Browser tests: one helper, one file per page group |

---

### Task 1: Storage that keeps plans, preferences and old runs

**Files:** Create `socio_sim/storage/__init__.py`, `socio_sim/storage/store.py`, `tests/test_storage.py`. Delete `socio_sim/web/store.py` and change its imports in `run.py`, `api/jobs.py`, `api/server.py`, `api/state.py` and the tests.

**Interfaces**
- Produces, in `socio_sim.storage`: `DEFAULT_DB` (same path), `SCHEMA_VERSION = 1`, `NewerDatabase(RuntimeError)`, `Conflict(Exception)` and `RunStore(path=DEFAULT_DB)`. Its present methods keep working until task 14. New ones:

```python
def save_run(self, run_id: str, *, name: str, scenario: dict, plan_hash: str,
             headline: dict, report: dict, elapsed_s: float) -> None
def runs(self) -> list[dict]                      # newest first, no report; old runs have scenario None
def run(self, run_id: str) -> dict | None         # one of those, plus "report" or the old "payload"
def same_plan(self, plan_hash: str) -> list[dict]
def rename_run(self, run_id: str, name: str) -> bool
def delete_run(self, run_id: str) -> bool         # hidden, not gone
def restore_run(self, run_id: str) -> bool
def save_plan(self, file: dict, *, plan_id: str | None = None, seen: float | None = None) -> dict
def plan(self, plan_id: str) -> dict | None
def plans(self) -> list[dict]                     # not run since the last change
def plan_was_run(self, plan_id: str, run_id: str) -> None
def delete_plan(self, plan_id: str) -> bool
def restore_plan(self, plan_id: str) -> bool
def preferences(self) -> dict
def set_preferences(self, value: dict) -> None
def purge(self, older_than_s: float = 60) -> None # removes what was deleted longer ago
def backup(self, to: Path) -> Path
def clear(self) -> None
```

**Decisions.** `PRAGMA user_version` holds the version; today's databases are 0. Going to 1 adds the columns `scenario`, `plan_hash`, `headline` and `deleted_at` to `runs`, and the tables `plans(id, name, file, run_id, created_at, updated_at, deleted_at)` and `preferences(id, value)`. A database that has runs is first copied to `<name>.before-studio.bak` with SQLite's own backup call. An existing backup is never replaced; the next one gets `-2`. The change runs inside `BEGIN IMMEDIATE` and checks the version again there, so two processes cannot both do it. `save_plan` raises `Conflict` when the row changed after `seen`.

- [ ] **Step 1: Write the failing tests**

```python
def test_old_database_is_backed_up_then_opened(old_db):        # 200 rows in today's table
    store = RunStore(old_db)
    assert len(store.runs()) == 200 and store.runs()[0]["scenario"] is None
    assert store.run("run-0")["payload"] == OLD_PAYLOAD
    backup = old_db.with_name(old_db.name + ".before-studio.bak")
    assert count_rows(backup) == 200 and user_version(backup) == 0

def test_backup_is_never_replaced(old_db): ...                 # an existing .bak keeps its bytes; "-2" is made
def test_failed_upgrade_leaves_the_database_as_it_was(old_db, monkeypatch): ...  # user_version 0, rows intact
def test_two_stores_can_open_an_old_database_at_once(old_db): ...  # two threads, one backup, no error
def test_newer_database_is_refused(tmp_path):                  # user_version = 2
    with pytest.raises(NewerDatabase, match="made by a newer version of SocioSim"): ...

def test_saving_over_a_newer_copy_is_refused(store):
    first = store.save_plan({"name": "A"})
    store.save_plan({"name": "B"}, plan_id=first["id"], seen=first["updated_at"])
    with pytest.raises(Conflict):
        store.save_plan({"name": "C"}, plan_id=first["id"], seen=first["updated_at"])
    assert store.plan(first["id"])["name"] == "B"

def test_unfinished_plan_keeps_exactly_what_was_typed(store): ...  # {"budget_minor": "12,x"} comes back unchanged
def test_deleted_run_can_be_restored_until_it_is_purged(store): ...
def test_a_plan_leaves_the_list_once_run_and_returns_when_changed(store): ...
```

- [ ] **Step 2:** `pytest tests/test_storage.py` → FAIL, `No module named 'socio_sim.storage'`
- [ ] **Step 3:** Implement `RunStore` as above. Run the change with single `execute` calls; `executescript` would commit halfway. Add the new test file to the `windows` job, because file locks differ there.
- [ ] **Step 4:** `pytest tests/test_storage.py tests/test_store.py tests/test_ops.py tests/test_security.py tests/test_web.py` → PASS
- [ ] **Step 5:** Commit `feat: storage for plans, preferences and deleted runs`

---

### Task 2: Goal, pass mark, guesses and the verdict

**Files:** Create `socio_sim/scenario/judge.py`, `tests/test_judge.py`. Modify `scenario/definition.py`, `scenario/click_rates.py`, `scenario/compile.py`, `scenario/results.py`, `run.py` (`run_scenario`), `data/scenario_assumptions.json`, `tests/test_controls_live.py`.

**Interfaces**
- New optional fields: `Scenario.goal` (`"sales" | "sign_ups" | "known"`, default sales), `Scenario.worth_it_if` (`"pays" | "target"`, default pays), `Scenario.target_cost_minor`, `Product.unit_cost_minor`, `AdCampaign.click_rate_low`, `click_rate_high`, `purchase_rate_low`, `purchase_rate_high`. `AdCampaign.purchase_rate` becomes `Share | None = None`, so a form that sends every field cannot hide that the 5% is ours.
- Produces in `judge.py`:

```python
class Outcome(BaseModel):
    click_rate: float; purchase_rate: float; clicks: float; sales: float
    sales_value_minor: int; return_on_spend: float | None
    kept_minor: int | None; cost_per_sale_minor: int | None

class Verdict(BaseModel):
    text: str; tone: Literal["good", "mixed", "bad", "unknown"]
    low: Outcome; expected: Outcome; high: Outcome
    needed_return: float | None               # sales for each 1 spent that covers product and ads
    break_even_purchase_rate: float | None    # at the expected click rate; one campaign only

def guesses(s: Scenario, c: AdCampaign) -> list[tuple[float, float]]   # low, expected, high
def judge(s: Scenario, figures: dict, campaign: int, *, click_rate: float | None = None,
          purchase_rate: float | None = None) -> Verdict
def judge_plan(s: Scenario, figures: dict) -> Verdict                  # every campaign added up
```

`figures` is what `real_size_results` returns. Clicks and sales scale with the two rates, which extra runs confirmed.

**Empty guesses.** No click rate entered: the 25% and 75% points of the category's campaigns, to a hundredth of a percent. A click rate entered without guesses: 0.5 and 1.5 times it, the spread of all 15 campaigns. Purchases: 0.6 and 1.4 times, our own assumption. Nothing goes above 100%. Record the multipliers as `assumption.scenario.guess_spread`.

**Verdict wording**

| Holds at | "The ads pay for themselves" | "Each sale costs less than a target" | Tone |
|---|---|---|---|
| Low | The ads pay for themselves, even at your low guesses | Each sale costs less than your target, even at your low guesses | good |
| Expected | The ads pay for themselves at the rates you expect, but not at your low guesses | Each sale costs less than your target at the rates you expect, but not at your low guesses | mixed |
| High only | The ads lose money at the rates you expect | Each sale costs more than your target at the rates you expect | bad |
| None | The ads lose money, even at your high guesses | Each sale costs more than your target, even at your high guesses | bad |

A missing product cost gives "Enter what one sale costs you to see if the ads pay" (unknown). No views gives "The ads did not run" (unknown). With the goal "sign_ups", "sale" reads "sign-up". The goal "known" keeps the text; the Summary then leads with people reached.

- [ ] **Step 1: Write the failing tests**

```python
TRAIL = {"views": 620_000, "clicks": 3917.073242, "ad_sales": 195.8536621, "spend_minor": 499_923, ...}

def test_trail_shoe_verdict():                       # price 12900, cost 5400, no rates entered
    v = judge(trail(unit_cost_minor=5400), figures(TRAIL), 0)
    assert v.text == "The ads pay for themselves at the rates you expect, but not at your low guesses"
    assert [o.kept_minor for o in (v.low, v.expected, v.high)] == [-59_252, 968_979, 2_584_772]
    assert v.break_even_purchase_rate == pytest.approx(0.017017, abs=1e-6)
    assert v.needed_return == pytest.approx(1.72)

@pytest.mark.parametrize("category, low, high", [
    ("online_shop", .0077, .0125), ("retail", .0022, .0054), ("other", .0038, .0114)])
def test_click_guesses_come_from_the_study(category, low, high): ...

def test_every_wording(pass_mark, spend, text, tone): ...       # all 8 cells of the table
def test_missing_cost_and_no_views_are_unknown(): ...
def test_zero_click_rate_judges_without_dividing_by_zero(): ...
def test_same_business_in_dollars_yen_and_dinars_gets_the_same_verdict(): ...
def test_whole_plan_is_the_sum_of_its_rounded_campaigns(): ...
def test_guesses_out_of_order_and_missing_target_are_refused(): ...
def test_sending_the_default_purchase_rate_empty_still_lists_it_as_assumed(): ...
```

New cases in `test_controls_live.py`: goal → "lead figure" changes; `worth_it_if` and `target_cost_minor` → "verdict" changes; `unit_cost_minor` → "left after ads" down; each low and high guess → its "low sales" or "high sales" up.

- [ ] **Step 2:** `pytest tests/test_judge.py` → FAIL, `No module named 'socio_sim.scenario.judge'`
- [ ] **Step 3:** Add the fields and `judge.py`. Use `statistics.quantiles(..., n=4, method="inclusive")`. `run_scenario` prints the verdict and the low to high range, and writes both to `results.json`.
- [ ] **Step 4:** `pytest tests/test_judge.py tests/test_scenario_definition.py tests/test_scenario_run.py tests/test_click_rates.py tests/test_evidence.py tests/test_controls_live.py` → PASS
- [ ] **Step 5:** Commit `feat: a verdict with low, expected and high guesses`

---

### Task 3: The typed report

**Files:** Create `socio_sim/scenario/report.py`, `tests/test_report.py`. Modify `socio_sim/analytics/report.py:94` (wording).

**Interfaces**
- Produces `build_report(s: Scenario, c: CompiledRun, a: Analysis, figures: dict) -> Report`, `plan_hash(s: Scenario) -> str` (sha256 of the file without `name` and `run`), and pydantic models:

| Model | Fields |
|---|---|
| `Report` | `version` (1), `scenario`, `weeks`, `simulated_people`, `people_each`, `plan: Verdict`, `campaigns`, `products` (name, normal sales), `inputs`, `crowd`, `visits`, `shares` (ads, harmful, made with AI, as shares of post views), `evidence` |
| `CampaignReport` | `product`, `verdict`, `views`, `spend_minor`, `budget_minor`, `price_per_thousand_minor`, `why_no_views`, `in_audience`, `match`, `could_see`, `saw`, `kept_ad_free`, `never_came_across`, `median_seen`, `most_seen`, `top_fifth_share`, `often` (low, high, people, share of views), `beside_harmful` (views, share), `ad_free` (people, buyers, `low`, `high`, `can_tell`) |
| `CrowdPerson` | `id`, `age` (0 to 5), `interest` (0 to 11), `matches`, `kept_ad_free`, `seen`, `clicked` |
| `Visit` | `person`, `age`, `interest`, `why`, `hour`, `shown`, `ads_seen_in_run`, `items` (at most 9: `kind`, `id`, `by`, `topic`, `media`, `harm`, `ai_made`, `likes`, `views`, `hours_ago`) |
| `Input` | `label`, `value`, `unit`, `source` (`"entered" \| "study" \| "assumption"`), `note` |
| `Evidence` | `events`, `fingerprint`, `repeat` (`checked`, `same`, `why_not`), `moderation` (harmful, flagged, removed at once, removed in all, removed by mistake), `by_age` (age, harmful, missed or `None` under 10 posts), `sample` (3 events of each kind) |

**Decisions**
- "Removed in all" counts reviewers' removals. The engine's own `moderation_confusion` leaves them out; it feeds the benchmark comparison, so it stays, and its line in `report.md` now says "Removed automatically".
- The crowd is every person up to 300, otherwise 300 taken at even steps. Counts always use everyone.
- `beside_harmful` counts this campaign's views only, by the rule in `brand_safety`.
- `often` uses the bins 0, 1 to 4, 5 to 9, 10 to 19, 20 to 39, 40 to 79, 80 and over, and covers those who could see the ads.
- Visits, never the same person twice: someone whose ad count is the middle one among those who saw any (first visit with an ad); someone who bought, else who clicked most (the visit of that ad); whoever saw the most (first visit with an ad). Ties go to the lowest number. A visit nobody fits is left out.
- `can_tell` is true when the 95% range of the difference leaves out zero.

- [ ] **Step 1: Write the failing tests.** One fixture runs the trail shoe example once (300 people, seed 42, about half a minute). The figures are those of the approved mockup.

```python
def test_trail_shoe_matches_the_mockup(trail):
    c, e = trail.campaigns[0], trail.evidence
    assert (c.kept_ad_free, c.never_came_across, c.most_seen) == (44, 17, 112)
    assert round(c.saw / trail.people_each) == 228 and round(c.top_fifth_share, 2) == .63
    assert sum(b.people for b in c.often) == 245 and round(c.beside_harmful.share, 3) == .073
    assert e.events == 147_078 and not c.ad_free.can_tell
    m = e.moderation
    assert (m.harmful, m.flagged, m.removed_at_once, m.removed_in_all, m.removed_by_mistake) == (226, 178, 61, 70, 5)
    assert [a.harmful for a in e.by_age] == [5, 42, 82, 52, 39, 6]
    assert [a.missed and round(a.missed, 2) for a in e.by_age] == [None, .67, .71, .77, .59, None]
    assert trail.visits[1].person == 97 and trail.visits[1].hour == 119

def test_report_survives_json(trail): assert Report.model_validate_json(trail.model_dump_json()) == trail
def test_report_is_small(trail): assert len(trail.model_dump_json()) < 200_000
def test_every_number_nobody_entered_is_marked_as_ours_or_the_studys(trail): ...
def test_plan_hash_ignores_name_seed_and_size_but_not_budget(): ...
def test_plan_without_ads_or_with_two_campaigns_still_builds_a_report(): ...
def test_crowd_of_1000_is_300_people_and_its_counts_cover_all(): ...
```

- [ ] **Step 2:** `pytest tests/test_report.py` → FAIL, `No module named 'socio_sim.scenario.report'`
- [ ] **Step 3:** Implement `report.py` from `a.result.log`, `a.result.personas`, `measure_campaign` and `brand_safety`. "Flagged" is a harmful post with a harmful score in its `classify` event.
- [ ] **Step 4:** `pytest tests/test_report.py tests/test_analytics.py tests/test_pipeline.py` → PASS
- [ ] **Step 5:** Commit `feat: one typed report behind every result page`

---

### Task 4: Runs that show progress, stop, and never leave half a result

**Files:** Modify `socio_sim/api/jobs.py`, `socio_sim/pipeline.py:149` (pass `progress_callback` to the repeat run too), `socio_sim/scenario/definition.py` (`RunSize.repeat_check: bool = True`), `socio_sim/scenario/run_size.py`. Test: `tests/test_studio_jobs.py`.

**Interfaces**
- Produces: `Busy(Exception)` with `.job_id`; `JobRunner.start_plan(s: Scenario, plan_id: str | None) -> str`; `JobRunner.stop(job_id: str) -> bool`; `JobRunner.current() -> dict | None`. A studio job's snapshot has `id, name, plan_id, status, phase, progress, day, days, elapsed_s, expected_s, run_id, error`. `status` is `running`, `done`, `stopped` or `error`; `phase` is `running`, `repeating` or `saving`.
- `expected_load(cfg, repeat: bool = True) -> tuple[float, float]`

**Decisions.** Progress covers both passes, so it never goes back to zero. Stopping raises inside the progress callback, so it takes effect within one simulated hour. The run is written in one transaction after the report is complete. A finished run marks its plan as run. A repeat check is asked for by default and is not done above `REPLAY_AGENT_LIMIT` people; the report says why.

- [ ] **Step 1: Write the failing tests** (100 people, one week, real engine)

```python
def test_a_run_is_saved_with_its_plan_and_report(jobs): ...
def test_progress_only_goes_up_through_both_passes(jobs): ...
def test_stop_keeps_the_plan_and_saves_no_run(jobs, store):     # also while repeating
    job = jobs.start_plan(plan(), plan_id); assert jobs.stop(job)
    assert wait(jobs, job)["status"] == "stopped" and store.runs() == [] and store.plan(plan_id)
def test_second_run_is_refused_and_names_the_first(jobs): ...
def test_a_crash_is_reported_in_plain_words_and_frees_the_slot(jobs, monkeypatch): ...
def test_nothing_is_saved_when_the_process_dies_mid_run(tmp_path): ...   # child process, killed after 2 s
def test_repeat_check_off_or_too_many_people_is_said_in_the_report(jobs): ...
```

- [ ] **Step 2:** `pytest tests/test_studio_jobs.py` → FAIL, `'JobRunner' object has no attribute 'start_plan'`
- [ ] **Step 3:** Implement. Use `write=False`. `run.repeat_check` joins the exempt set of the live-controls test with a pointer to the test above, because that test runs the engine directly.
- [ ] **Step 4:** `pytest tests/test_studio_jobs.py tests/test_pipeline.py tests/test_api_layout.py tests/test_scenario_run.py` → PASS
- [ ] **Step 5:** Commit `feat: stop a run, one at a time, with steady progress`

---

### Task 5: Routes for controls, plans and runs

**Files:** Create `socio_sim/api/models.py`, `socio_sim/api/routes/plans.py`, `tests/test_studio_api.py`, `socio_sim/data/starters/{trail_shoe,veg_box,bike_repair}.json`. Modify `api/routes/runs.py`, `api/guard.py`, `api/app.py`, `scenario/definition.py`, `pyproject.toml` (package data).

**Interfaces**
- `Control` gains `help: str = ""` and `fix: str = ""`. Labels, help and fix texts become those in the mockup's `setup.js`; this is the only place they are written.
- `check_file(file: dict) -> list[Problem]`, with `Problem(path: str, message: str)`. A field problem answers with that control's `fix`. Checks across fields name the field to change: too few people for the normal sales → `audience.people`; missing market price → `campaigns.0.market_cpm_minor`; guesses out of order → `campaigns.0.click_rate` or `purchase_rate`; no target → `target_cost_minor`; nobody matches → `campaigns.0.only_ages`.

| Route | Does |
|---|---|
| `GET /api/controls` | Every control: path, label, step, advanced, unit, when, help, type, choices, limits, default. Also currencies with decimals, run sizes with minutes, starters, and 300 sample people (age, main interest) for the audience preview |
| `GET /api/plans`, `GET /api/plans/{id}` | Plans not run yet; one plan with its check |
| `POST /api/plans` | New plan from `{file}`: blank, starter, copy, import, or "Edit and run again" |
| `PUT /api/plans/{id}` | Saves `{file, seen}`, finished or not. Answers with `Check(problems, minutes, gigabytes, assumed, updated_at)`. 409 when changed elsewhere |
| `DELETE /api/plans/{id}`, `POST /api/plans/{id}/restore` | Delete and undo |
| `POST /api/plans/{id}/run` | 202 with the job; 409 with the job already going; 422 with problems |
| `GET /api/job/{id}`, `POST /api/job/{id}/stop` | Progress; stop |
| `GET /api/runs` | Saved runs with headline figures, plus `running` |
| `GET /api/runs/{id}` | Report, plan, and other runs of the same plan (seed, people, return). Old runs: their saved text |
| `PUT /api/runs/{id}`, `DELETE`, `POST /api/runs/{id}/restore` | Rename, delete, undo |
| `GET /api/runs/{id}/what-if?campaign=&click=&buy=` | A `Verdict` for other rates |

**Decisions.** `run_sizes` are 300 "Quick look", 1,000 "Standard" (default) and 3,000 "Thorough", with about 1, 3 and 4 minutes for four weeks from `expected_load`. The guard treats PUT like POST (rate, size, type). Every `/api/` read needs the token except `health`, `ready` and `meta`. A file with another `schema_version` answers "This file was made by a newer version of SocioSim". An unknown setting is named. Opening the plan list or run list calls `purge()`. The trail shoe starter is `examples/scenario_trail_shoe.json` with a $54 product cost and the default run size; a test keeps everything else equal. The other two take name, price and cost from the mockup.

- [ ] **Step 1: Write the failing tests**

```python
def test_every_control_has_a_label_a_fix_and_a_step(): ...
def test_plan_goes_from_blank_to_result_over_http(live): ...            # create, save, run, poll, read
def test_unfinished_plan_is_saved_with_one_problem_per_field(live): ...  # price "abc" → "Enter a price above 0."
def test_checks_across_fields_name_the_field_to_change(live, change, path): ...   # the 5 cases above
def test_two_tabs_second_save_gets_409_and_first_is_kept(live): ...
def test_second_run_gets_409_with_the_job_going(live): ...
def test_file_with_three_products_and_two_campaigns_comes_back_whole(live): ...
def test_newer_or_unknown_file_is_refused_with_the_reason(live): ...
def test_what_if_agrees_with_the_verdict_and_needs_no_run(live): ...
def test_old_run_opens_as_text(live): ...
def test_put_has_the_same_limits_as_post(live): ...                      # 413, 415, 429, 403
def test_reads_need_the_token_when_the_server_is_shared(live, path): ...  # every new GET
def test_each_starter_is_a_finished_plan_that_runs(starter): ...
def test_trail_shoe_starter_is_the_example_file_with_a_cost(): ...
```

- [ ] **Step 2:** `pytest tests/test_studio_api.py` → FAIL with 404 answers
- [ ] **Step 3:** Implement. Answers of `/api/runs` keep their old keys beside the new ones until task 14, so the old page still works.
- [ ] **Step 4:** `pytest tests/test_studio_api.py tests/test_api_guard.py tests/test_security.py tests/test_web.py tests/test_scenario_definition.py tests/test_scenario_run.py` → PASS
- [ ] **Step 5:** Commit `feat: routes for controls, plans and runs`

---

### Task 6: Preferences, exchange rate, backup, delete everything

**Files:** Create `socio_sim/api/exchange.py`, `socio_sim/api/routes/preferences.py`, `tests/test_preferences.py`. Modify `api/models.py`, `api/app.py`.

**Interfaces**
- `Preferences(new_currency="USD", also_show: str | None = None, rates: dict[str, Rate] = {}, theme: "system" | "light" | "dark", motion: "system" | "reduced")`; `Rate(value: str, as_of: date | None, source: "typed" | "ECB")`. Rates are keyed "USD/EUR".
- `fetch_rate(base: str, quote: str) -> Rate`, raising `RateUnavailable` with a sentence for the user.
- `GET` and `PUT /api/preferences` (the answer also names the folder the data is in); `POST /api/preferences/rate` with `{base, quote}`; `GET /api/backup` (a copy of the database); `POST /api/clear` with `{"confirm": "delete everything"}`, refused during a run.

**Decisions.** The file is `https://www.ecb.europa.eu/stats/eurofxref/eurofxref-daily.xml`, read with `http.client.HTTPSConnection` to that one host, so a redirect cannot lead elsewhere: 10 seconds, 200 kB at most, matched with a regular expression rather than an XML parser. Rates are against the euro; others are divided and kept to six figures. Not all 35 scenario currencies are in the file; the answer then says so and offers typing a rate. No header names the user or the project.

- [ ] **Step 1: Write the failing tests**

```python
ECB = "<Cube time='2026-12-24'><Cube currency='USD' rate='1.0695'/><Cube currency='GBP' rate='0.8300'/></Cube>"

def test_rate_is_worked_out_across_the_euro(ecb):
    r = fetch_rate("USD", "GBP"); assert (r.value, str(r.as_of), r.source) == ("0.776064", "2026-12-24", "ECB")
def test_offline_slow_huge_or_odd_answers_give_one_clear_sentence(ecb, answer): ...
def test_currency_not_in_the_file_says_so(ecb): ...
def test_only_the_button_goes_online(live, no_network): ...     # every other route works without a connection
def test_changing_every_preference_leaves_the_fingerprint_identical(live): ...
def test_backup_opens_as_a_database_with_every_run_and_plan(live): ...
def test_clear_needs_the_words_and_no_run_going(live): ...
```

- [ ] **Step 2:** `pytest tests/test_preferences.py` → FAIL, `No module named 'socio_sim.api.exchange'`
- [ ] **Step 3:** Implement.
- [ ] **Step 4:** `pytest tests/test_preferences.py tests/test_security.py` and `bandit -q -r socio_sim -ll` → PASS
- [ ] **Step 5:** Commit `feat: preferences, a daily exchange rate, backup and clear`

---

### Task 7: Toolchain, shell and Preferences panel

**Files:** Create `frontend/` (`package.json`, lock file, `tsconfig.json`, `vite.config.ts`, `index.html`, `public/licenses.txt`, font), `src/{main.tsx,app.tsx,router.ts,api.ts,format.ts,ui.tsx,style.css,api.gen.ts}`, `src/pages/preferences.tsx`, `src/format.test.ts`, `scripts/build_types.py`, `.gitattributes`, `tests/studio.py`, `tests/test_studio_shell.py`, `tests/test_frontend_build.py`. Modify `.github/workflows/ci.yml`, `pyproject.toml`, `api/static_files.py` (`.woff2`, `.txt`), `scripts/wheel_qa.py`.

**Interfaces**
- `python scripts/build_types.py [--check]` writes `api.gen.ts` from every model in `api/models.py`, `Report`, `Verdict` and `Scenario`. A script of our own because `openapi-typescript` 7.13.0 needs an older TypeScript.
- `api.ts`: `get<T>(path)`, `send<T>(method, path, body?)`, `ApiError(status, body)`, `download(name, blob)`. The token goes in a header, so file downloads are fetched, not linked.
- `router.ts`: `useRoute(): Route`, `go(path: string)`. Paths: `#/`, `#/plans/{id}/{product|audience|advertising|review}`, `#/jobs/{id}`, `#/runs/{id}/{summary|feed|marketing|evidence|report}`, `#/compare/{a}/{b}`.
- `format.ts`: `money(minor, currency, digits?)`, `count(n, digits?)`, `percent(share, digits?)`, `range(a, b, f)`, `second(minor, currency, preferences): string | null`, `clock(hour)`. All through `Intl.NumberFormat`.
- `ui.tsx`: `Icon`, `Button`, `Field`, `Picks`, `Choice`, `Slider`, `Switch`, `More`, `Menu`, `Dialog`, `useToast()`, `Explain`, `Table`, `VerdictLine`.
- `tests/studio.py`: fixture `studio` (live server, empty store), `finished_run(store)` (one small real run per test session), `accessible(page)` (axe, WCAG 2.0 to 2.2 A and AA), `opened(page, path, theme, width)`.

**Decisions**
- `vite.config.ts`: `base: "/static/app/"`, output to `../socio_sim/web/static/app`, fixed file names, `assetsInlineLimit: 0`, no module preload, dev proxy to port 8765. `engines.node` is `>=22.18`. Versions are exact.
- `.gitattributes`: `frontend/** text eol=lf` and `socio_sim/web/static/app/** -text`, so Windows and Linux build the same bytes.
- CI job `interface` on Node 24, with `actions/setup-node@8fccf151e3ba8038c300f83b40c8fd1e94f9c5ce # v7.2.0`: `npm ci`, `npx tsc`, `node --test "src/**/*.test.ts"`, `npx vite build`, `git diff --exit-code socio_sim/web/static/app`, `npm audit`. If Linux ever builds other bytes than Windows, the copy built by CI is the one to commit.
- The bundler drops React's licence comments, so `licenses.txt` carries the MIT text for React, React DOM and Scheduler, and the font's OFL.
- Colors, type, spacing and motion are copied from the mockup's `style.css`. Keyboard actions never animate.
- A shared server without a known token shows one field, "Access token", not a browser prompt.

- [ ] **Step 1: Write the failing tests**

```ts
test("money follows the currency", () => {
  assert.equal(money(500000, "USD"), "$5,000.00"); assert.equal(money(5000, "JPY"), "¥5,000");
  assert.equal(money(1234567, "KWD", 3).replace(/\s/, " "), "KWD 1,234.567"); });
test("no rate, no second amount", () => assert.equal(second(500000, "JPY", withRate("USD/EUR", "0.935")), null));
test("a second amount says it is about", () => assert.equal(second(500000, "USD", withRate("USD/EUR", "0.935")), "about €4,675.00"));
```
```python
def test_types_match_the_models(): assert run("scripts/build_types.py", "--check") == 0
def test_built_page_only_loads_its_own_files_and_ships_licenses(): ...
def test_shell_has_no_console_errors_and_no_outside_requests(studio): ...
def test_preferences_apply_at_once_and_survive_a_reload(studio): ...       # theme, motion, second currency
def test_rate_button_offline_says_why_and_lets_you_type_one(studio): ...
def test_escape_closes_preferences_and_returns_focus(studio): ...
def test_shared_server_asks_for_the_token_in_the_page(studio): ...
@pytest.mark.parametrize("theme", ["light", "dark"])
@pytest.mark.parametrize("width", [1440, 700, 390, 320])
def test_shell_and_preferences_are_accessible(studio, theme, width): ...   # axe, and no sideways scroll
```

- [ ] **Step 2:** `pytest tests/test_frontend_build.py` → FAIL, no built page
- [ ] **Step 3:** Build the toolchain, shell and panel. The new page is at `/static/app/index.html` until task 14.
- [ ] **Step 4:** `node --test "src/**/*.test.ts"` in `frontend/`, `pytest tests/test_frontend_build.py tests/test_studio_shell.py tests/test_ci_workflow.py` → PASS. Push, and read the `interface` job: the committed build matches Linux.
- [ ] **Step 5:** Commit `feat: studio shell and preferences`

---

### Task 8: Setup steps 1 to 3

**Files:** Create `src/pages/setup.tsx`, `src/crowd.tsx`, `src/model.ts`, `src/model.test.ts`, `src/number.test.ts`, `tests/test_studio_setup.py`. Modify `src/format.ts`, `src/ui.tsx`.

**Interfaces**
- `readNumber(text: string, locale: string): number | null`, `toMinor(n: number, currency: string): number | null` (null when it has more decimals than the currency)
- `get(file, path)` and `set(file, path, value)` for paths such as `campaigns.0.budget_minor`
- `whatItBuys(file, crowd): {spend, views, perPerson, limited}`, `removeProduct(file, index)` (takes the product's own campaigns with it; if none would be left, the last one moves to the first product)
- `<Control path>` draws any control from `/api/controls`, so a page only lists paths and layout. `<Crowd people mode onPick?>`

**Decisions**
- Reading numbers: with both signs present, the last one is the decimal sign. One sign that repeats groups thousands. One sign followed by exactly three digits follows the reader's locale. Anything else after one sign is a decimal. Currency signs, spaces and apostrophes are dropped.
- A value the page cannot read is saved as typed. The server answers with that field's fix text.
- Autosave 1.5 seconds after the last change, when leaving a field, and before leaving a page. The header says "Saving", "Saved" or "Not saved. Trying again". A 409 offers "Load the newer version" or "Keep mine as a copy".
- "Next" shows only this step's problems: "Fix 3 things to continue", each a link to its field. An error appears on leaving a field, never while the mouse button is down.
- Changing the currency with amounts entered asks: keep the number, or convert at the stated rate. The market price is cleared when leaving dollars.
- "Add another product" and "Add another campaign" sit at the end of their steps; with two or more, a row of buttons picks which one is shown. Removing one offers Undo, and campaigns keep pointing at the right product.
- Advanced sections are closed, and open by themselves when they hold a problem.

- [ ] **Step 1: Write the failing tests**

```ts
const cases = [["1,200.50","en-US",1200.5],["1.200,50","de-DE",1200.5],["1.200,50","en-US",1200.5],["1,200","en-US",1200],
  ["1.200","de-DE",1200],["1.200","en-US",1.2],["12,5","en-US",12.5],["1.200.000","en-US",1200000],["$1,200","en-US",1200],
  ["1 200","fr-FR",1200],["1'200","de-CH",1200],["-5","en-US",-5],["","en-US",null],["12,x","en-US",null]];
test("minor units", () => { assert.equal(toMinor(12.5,"JPY"), null); assert.equal(toMinor(1.234,"KWD"), 1234); assert.equal(toMinor(1.15,"USD"), 115); });
test("removing a product keeps campaigns on theirs", () => assert.deepEqual(
  removeProduct({products: ["A","B","C"], campaigns: [{product: 2}, {product: 1}]}, 0).campaigns, [{product: 1}, {product: 0}]));
```
```python
def test_first_plan_without_opening_an_advanced_section(studio): ...        # from a blank plan to Review
def test_every_control_is_on_some_step(studio): ...                         # compares with /api/controls
def test_the_seven_states_of_a_field(studio): ...  # empty, default, edited, checking, problem, unavailable with reason, saved
def test_what_was_typed_is_never_cleared(studio): ...                       # "12,x" survives Next, reload and Back
def test_german_reader_types_german_numbers(studio): ...                    # locale de-DE, saved as 120050
def test_reload_brings_back_the_last_change(studio): ...
def test_plan_open_in_two_tabs_offers_both_versions(studio): ...
def test_changing_currency_asks_before_it_converts(studio): ...
def test_imported_file_with_three_products_shows_and_keeps_all(studio): ...
def test_whole_setup_by_keyboard(studio): ...
def test_setup_is_accessible(studio, step, theme, width): ...               # sections closed and open
```

- [ ] **Step 2:** `node --test "src/**/*.test.ts"` → FAIL, `readNumber` is not exported
- [ ] **Step 3:** Implement the three steps, with labels and layout from `setup.js` lines 75 to 159.
- [ ] **Step 4:** Both test commands → PASS; `git diff --exit-code` after a rebuild → no change
- [ ] **Step 5:** Commit `feat: guided setup`

---

### Task 9: Review, run, progress and stop

**Files:** Create `src/pages/review.tsx`, `src/pages/running.tsx`, `tests/test_studio_running.py`. Modify `src/model.ts`.

**Interfaces:** Consumes `Check`, the job routes and `/api/controls`. Produces `inWords(file, controls): Section[]` in `model.ts`, also used by Compare and the printed report.

**Decisions.** Review shows every choice in plain words with an Edit link, then lists "Changed under advanced" and what we assumed. Run size, name, exact size, seed and repeat check sit beside it. The minutes come from the server and change with weeks and size. Above 2,000 people the repeat switch is off, with the reason. The page asks for progress once a second. It says which day is being simulated, about how long is left, and, during the repeat, "Running it again to compare". Leaving the page does not stop the run; the header shows it from every page. If the server no longer knows the job, the page says "SocioSim was closed during this run, so it was not finished. Your setup is kept."

- [ ] **Step 1: Write the failing tests**

```python
def test_review_shows_every_changed_setting_in_words(studio): ...       # "Ages 18 to 24, interested in technology"
def test_run_reaches_its_summary_and_says_so(studio): ...
def test_stop_returns_to_the_setup_with_the_plan_intact(studio): ...    # toast "Run stopped. Your setup is kept."
def test_server_restarted_mid_run_says_what_happened(studio): ...
def test_running_run_is_reachable_from_other_pages(studio): ...
def test_starting_a_second_run_points_to_the_first(studio): ...
def test_progress_is_announced_without_flooding_a_screen_reader(studio): ...   # role=status changes at most every 10 s
def test_review_and_running_are_accessible(studio, page, theme, width): ...
```

- [ ] **Step 2:** `pytest tests/test_studio_running.py` → FAIL
- [ ] **Step 3:** Implement both pages from `setup.js` lines 174 to 195.
- [ ] **Step 4:** The same command → PASS
- [ ] **Step 5:** Commit `feat: review a plan, run it, stop it`

---

### Task 10: Runs list, starters and Compare

**Files:** Create `src/pages/runs.tsx`, `src/pages/compare.tsx`, `tests/test_studio_runs.py`. Modify `src/model.ts`, `src/model.test.ts`.

**Interfaces:** `differences(a, b, controls): {label, a, b}[]` leaves out name and seed. `sameResult(a: number, b: number): boolean` is true under an 8% gap.

**Decisions**
- Top of the page: blank plan, three starters, "Open a file". Then "Not run yet", when there is any, and "Your runs". Starter cards are typeset, without pictures.
- Runs in different currencies are listed in their own currency. Comparing them hides money rows and says why.
- Menu per run: Rename, Duplicate as a new plan, Save plan to a file, Delete. Undo stays for 10 seconds.
- Compare says "Each dollar brings back about the same in both" when `sameResult`, and names the 8% spread behind it. When the budgets differ it adds "Read the bigger budget as a best case".
- Runs saved before plans existed offer "Read" only.

- [ ] **Step 1: Write the failing tests**

```ts
test("differences reads like the setup", () => assert.deepEqual(differences(A, B, controls), [{label: "Budget", a: "$5,000", b: "$10,000"}]));
test("8% is the line", () => { assert.ok(sameResult(5, 5.39)); assert.ok(!sameResult(5, 5.41)); });
```
```python
def test_empty_list_invites_a_first_plan(studio): ...
def test_starter_opens_a_filled_in_plan(studio, starter): ...
def test_edit_and_run_again_leaves_the_old_run_alone(studio): ...
def test_delete_and_undo(studio): ...                                  # and gone after a minute
def test_plan_saved_to_a_file_opens_again_unchanged(studio): ...
def test_wrong_file_says_what_is_wrong_and_keeps_the_page(studio): ...  # picture, empty, newer version
def test_compare_two_runs_lists_what_differs(studio): ...
def test_old_run_can_be_read_but_not_run_again(studio): ...
def test_200_runs_stay_quick(studio): ...                              # list drawn within 1 s
def test_runs_and_compare_are_accessible(studio, page, theme, width): ...
```

- [ ] **Step 2:** Both test commands → FAIL
- [ ] **Step 3:** Implement from `results.js` lines 19 to 57.
- [ ] **Step 4:** Both test commands → PASS
- [ ] **Step 5:** Commit `feat: runs list, starters and compare`

---

### Task 11: Summary

**Files:** Create `src/pages/summary.tsx`, `src/charts.tsx`, `tests/test_studio_summary.py`.

**Interfaces:** Consumes `Report`, `Verdict` and the what-if route. Produces `<BreakEven>`, `<Bars>`, `<Dots>` in `charts.tsx`, each with a table of the same numbers.

**Decisions**
- Heading: the verdict. Goal "known" leads with "About 38,000 of your 50,000 people would see the ads" and puts the verdict under it. The figure the goal is about comes first.
- Five figures as in the mockup, each a button that explains what it means, how it is worked out, the range and the source. Without a product cost, "Left after" reads "Needs what one sale costs you", with a link to that field.
- Moving a slider asks the what-if route once per drawn frame at most, and only the latest answer is used. The curve is drawn from `break_even_purchase_rate`. The result is announced when the slider is let go. The sliders are off, with the reason, when the click rate is 0.
- "Before you spend" lists only risks that apply: a rate nobody entered; the top fifth got over half of the views; the ad-free comparison cannot tell; under 95% of the budget was spent; more than four weeks, so the rest is scaled up.
- With several campaigns, "All ads" comes first, then one button each. The sliders appear for one campaign.

- [ ] **Step 1: Write the failing tests** (on the trail shoe report from task 3, stored directly)

```python
def test_summary_shows_the_mockups_figures(studio):                     # with unit_cost_minor 5400
    assert figures(page) == ["$4,999", "38,000", "196", "$5.05", "$9,690"]
def test_every_figure_explains_itself(studio): ...                      # by mouse and by keyboard
def test_sliders_change_verdict_and_figures_together(studio): ...       # 1% of clicks buy: "The ads lose money at the rates you expect"
def test_missing_cost_says_what_to_enter_and_links_there(studio): ...
def test_goal_and_pass_mark_change_the_heading(studio, goal, pass_mark): ...
def test_second_currency_shows_rate_date_and_source(studio): ...
def test_plan_without_ads_and_plan_with_two_campaigns(studio): ...
def test_summary_is_accessible(studio, theme, width): ...
```

- [ ] **Step 2:** `pytest tests/test_studio_summary.py` → FAIL
- [ ] **Step 3:** Implement from `results.js` lines 59 to 110.
- [ ] **Step 4:** The same command → PASS
- [ ] **Step 5:** Commit `feat: summary with a verdict, ranges and what would have to go wrong`

---

### Task 12: Feed and Marketing

**Files:** Create `src/pages/feed.tsx`, `src/pages/marketing.tsx`, `tests/test_studio_marketing.py`. Modify `src/model.ts`, `src/model.test.ts`.

**Interfaces:** `peopleNeeded(base, lift, kept): number` and `smallestLift(base, kept, people): number`, as in the mockup's `model.js`. They plan a real test and judge nothing in the run.

**Decisions**
- Feed: three visits, filters "Everything", "Ads", "Harmful posts", details per post, and beside it the whole run's shares, so three visits are not taken for the average. Harmful posts are covered and named by type. An ad card shows product name, price and "Sponsored", or "No ad label" when that is off.
- Marketing: from audience to sales; how often people saw the ad, with a table; beside harmful posts; "Did the ads cause the sales?"; "Plan a real test". Each heading states this run's result, not a fixed sentence.
- "Your audience over a year", "Who to target" and "Positioning" are not shown until their plans.

- [ ] **Step 1: Write the failing tests**

```ts
test("people needed", () => { assert.equal(Math.round(peopleNeeded(.0032,.5,.1)), 114072); assert.equal(Math.round(peopleNeeded(.05,.2,.5)), 16310); });
test("smallest rise is the inverse", () => assert.ok(Math.abs(smallestLift(.05, .5, peopleNeeded(.05, .2, .5)) - .2) < 1e-6));
```
```python
def test_feed_shows_posts_in_the_order_seen(studio): ...
def test_harmful_posts_stay_covered(studio): ...
def test_feed_says_wording_is_not_simulated(studio): ...
def test_marketing_matches_the_report(studio): ...      # 245 could see, 228 saw, top fifth 63%, most 112
def test_heading_changes_when_few_people_saw_the_ad(studio): ...
def test_test_planner_refuses_nonsense_and_explains(studio): ...
def test_feed_and_marketing_are_accessible(studio, page, theme, width): ...
```

- [ ] **Step 2:** Both test commands → FAIL
- [ ] **Step 3:** Implement from `results.js` lines 112 to 150.
- [ ] **Step 4:** Both test commands → PASS
- [ ] **Step 5:** Commit `feat: feed and marketing pages`

---

### Task 13: Evidence, print and spreadsheet

**Files:** Create `src/pages/evidence.tsx`, `src/pages/report.tsx`, `src/export.ts`, `src/export.test.ts`, `tests/test_studio_evidence.py`.

**Interfaces:** `toCsv(rows: (string | number | null)[][]): string`, `figureRows(report): Row[]` with the columns Figure, Value, Unit, Low, High, Where it comes from.

**Decisions**
- "What the results rest on" has one row per input with its source. "Would another run agree?" plots saved runs of the same plan. With fewer than three it says so and offers "Run again with another seed".
- "Why fewer posts are removed than flagged" shows harmful, flagged, removed at once, and removed in all with reviewers.
- Save report: "Report to print" (all four tabs on one page with a contents list and a print style), "Spreadsheet" (CSV with byte order mark), "Everything, for a check" (the plan and report as JSON). When a second currency is on, the spreadsheet holds both amounts and the rate.
- Text cells that start with `=`, `+`, `-`, `@`, a tab or a line break get a leading apostrophe. Numbers do not, so negative amounts stay numbers.

- [ ] **Step 1: Write the failing tests**

```ts
test("text cannot become a formula", () => assert.equal(toCsv([["=1+1", -5, 'a "b", c']]), `"'=1+1",-5,"a ""b"", c"\r\n`));
test("rows add up", () => assert.equal(value("Sales value") - value("Product cost") - value("Spent on ads"), value("Left after product and ads")));
```
```python
def test_evidence_matches_the_report(studio): ...               # 226, 178, 61, 70; 147,078 events
def test_too_few_posts_says_so_instead_of_a_share(studio): ...
def test_seeds_plot_needs_three_runs(studio): ...
def test_repeat_check_not_done_says_why(studio): ...
def test_product_named_like_markup_or_a_formula_stays_text(studio): ...   # pages, print, CSV; no dialog opens
def test_print_page_has_all_tabs_and_no_buttons(studio): ...              # emulated print media, PDF over 2 pages
def test_saved_everything_file_reopens_as_the_same_plan(studio): ...
def test_evidence_and_report_are_accessible(studio, page, theme, width): ...
```

- [ ] **Step 2:** Both test commands → FAIL
- [ ] **Step 3:** Implement from `results.js` lines 192 to 207.
- [ ] **Step 4:** Both test commands → PASS
- [ ] **Step 5:** Commit `feat: evidence, printable report and spreadsheet`

---

### Task 14: Switch over and delete the old page

**Files**
- Delete `web/static/{app.js,index.html,style.css}`, `api/run_request.py`, `presets.py`, `tests/test_presets.py`, and `ads/markets.py` if `git grep` finds no other use.
- Modify `api/routes/files.py` (`/` serves the studio), `api/routes/runs.py`, `api/routes/meta.py`, `api/results.py`, `api/jobs.py`, `api/security.py`, `api/metadata.py`, `storage/store.py`, `pyproject.toml`, `scripts/wheel_qa.py`, `scripts/numeric_provenance_scan.py`, `scripts/provenance_allowlist.json`, `.github/workflows/release.yml`.
- Rework `tests/test_web.py`, `test_e2e_playwright.py`, `test_persona_flows.py`, `test_a11y_axe.py`, `test_security.py`, `test_server_start.py`, `test_store.py`, `test_claim_scan.py`, `test_numeric_provenance.py`, `test_api_guard.py`.

**Decisions**
- Before deleting a test, list what it protects in `AUDIT_LOG.md`: kept, moved to which test, or gone with its feature. Engine and security checks that only happened to live in `test_web.py` move, they do not go.
- Removed routes: `/api/run`, `/api/compare`, `/api/creative`. The command line keeps profiles, replicates and policy comparisons, and `docs/usage.md` says so.
- The security policy drops `'unsafe-inline'` for styles. The new page ran under that policy without a console error in a trial build.
- The numeric provenance scan reads `frontend/src/*.ts` and `.tsx` in place of the old page. The claim scan reads them too.
- The stock pictures stay for now. Plan 4 decides, because the asset checks and the package depend on them.

- [ ] **Step 1: Write the failing tests**

```python
def test_home_page_is_the_studio(live): ...
def test_removed_routes_are_gone(live, path): ...                       # 404
def test_policy_allows_no_inline_style_or_script(live): ...
def test_no_file_mentions_the_deleted_modules(): ...
def test_marketing_user_plans_runs_and_exports(studio): ...             # replaces test_persona_flows
def test_finance_user_compares_two_budgets_in_euros(studio): ...
def test_quant_user_repeats_a_run_and_gets_the_same_fingerprint(studio): ...
```

- [ ] **Step 2:** `pytest tests/test_studio_shell.py tests/test_security.py` → FAIL on the new checks
- [ ] **Step 3:** Delete, rework and move as listed.
- [ ] **Step 4:** Full suite in 12 to 16 groups side by side → 0 failed, coverage at least 85%. `python -m build --wheel` and `python scripts/wheel_qa.py` → pass. In a clean environment without Node, the installed package serves the studio.
- [ ] **Step 5:** Commit `feat!: the studio replaces the old page`

---

### Task 15: Documents and final checks

**Files:** Modify `README.md`, `docs/usage.md`, `docs/ACCESSIBILITY.md`, `SECURITY.md`, `KNOWN_LIMITATIONS.md`, `CHANGELOG.md`, `AUDIT_LOG.md`, `HANDOFF.md`, the roadmap, the design (sections 4 and 5) and the mockup's README.

- [ ] **Step 1:** `docs/usage.md`: start the studio, make a plan, read the results, where the data is, how to put back a backup, how to build the interface. `SECURITY.md`: new routes, the one outside request, what a shared server exposes. `KNOWN_LIMITATIONS.md`: bigger budgets are a best case; age and interests do not change who buys; 5% purchases and $8.00 are ours; no screen reader review.
- [ ] **Step 2:** Time the three run sizes on this computer, 3,000 twice, and correct the shown minutes if they are off by more than a quarter.
- [ ] **Step 3:** Compare every page with the mockup, side by side at 1440 and 390 pixels wide, light and dark. List each difference as intended or fix it.
- [ ] **Step 4:** Run everything and quote the output in `AUDIT_LOG.md`: full suite, `node --test`, `tsc`, rebuild without a difference, every scan, ruff, bandit, pip-audit, `npm audit`, locked hashes, `seed_protocol_eval.py --verify-committed`, and all four CI jobs.
- [ ] **Step 5:** Commit `docs: the studio interface`. Then one fresh reviewer reads the whole branch with the Review Focus above, and one fix pass follows.

## Spec coverage

| Spec | Task |
|---|---|
| 4 Architecture: server, types, package without Node | 5, 7, 14 |
| 4 Data model: stored plan, migration, backup | 1 |
| 5 Setup steps 1 to 3, review; drafts, stop, edit and run again | 8, 9, 10 |
| 6 Results: four tabs, run sizes, ranges, "Not enough data" | 2, 3, 5, 11, 12, 13 |
| 7 Feed, the simple version agreed for this plan | 12 |
| 10 Tests: controls, currency on screen | 2, 4, 6, 11 |
| 11 Accessibility and motion | 7 to 13 |
| Catalogue 3: goal, worth it if, product actions | 2, 9, 10 |
| Catalogue 4: Preferences and currency | 6, 7, 8, 11 |
| Catalogue 5: input types, seven states, one definition | 5, 8 |
| Catalogue 6: how figures are written | 7, 11, 12, 13 |
