# Owner decisions and leftovers of plan 2: Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Carry out the owner's decisions of 2026-12-24 and close every point plan 2 left open, before the interface (plan 3) starts.

**Architecture:** Everything happens in the scenario layer (`socio_sim/scenario/`) and the `--scenario` command. The engine, the web page and the other commands do not change. Click rates come from one published table kept in the package, and every number the tool assumed is listed with the results.

**Tech Stack:** Python 3.11+, pydantic 2, pytest. No new packages.

**Spec:** the decisions below, on top of the [studio design](../specs/2026-12-23-studio-redesign-design.md) and its [control catalogue](../specs/2026-12-23-control-catalogue.md).

## Decisions of the owner, 2026-12-24

| Question | Decision | Task |
|---|---|---|
| Merge #12 and #13? | Both, #12 first | Before task 1 |
| Licence | MIT, in the name of jviola1019 | 1 |
| Click rate nobody entered | 0.76%, from a published study of 15 US Facebook campaigns | 2 |
| Product categories | Same study: online shops 1.05%, retail 0.23%, anything else 0.76% | 2 |
| Market price of $8.00 | Keep; say it is our assumption, give the reported $1 to $18 range, ask for the user's own price | 3 |
| Ad-free group per campaign | Keep and explain | 3 |
| Interests match the strongest one | Keep and explain | 3 |
| A harmful type set by hand ignores the overall level | Keep and explain | 3 |
| "How alike are connected people?" | Remove; the engine keeps its default | 4 |
| Odd number of connections | Ask for an even number | 4 |
| File without a currency | Refuse with a clear message | 4 |
| Second run overwrites the first | Each scenario run gets its own folder | 5 |
| Long runs | Time them, then show expected time and memory first | 6 |
| Required checks | Add `controls` and `windows` once #13 is merged | 8 |

Task 7 closes the last deferred point, a weak test. It needs no decision.

## The source for click rates

Gordon, Zettelmeyer, Bhargava and Chapsky, "A Comparison of Approaches to
Advertising Measurement: Evidence from Big Field Experiments at Facebook",
Marketing Science 38(2), 2019, doi 10.1287/mksc.2018.1135. Table 1 of the
authors' version of April 12, 2018
(`https://www.kellogg.northwestern.edu/faculty/gordon_b/files/fb_comparison.pdf`,
sha256 `f1844925865cb4f3a01e25d08c7b6395c3b758ac495da7abfe2d585f3f15879f`)
gives views and clicks for 15 US campaigns run in 2015:

| Kind of business | Views | Clicks | Rate |
|---|---:|---:|---:|
| Retail | 39,167,679 | 45,401 | 0.12% |
| Financial services | 577,005,340 | 247,122 | 0.04% |
| E-commerce | 7,655,089 | 48,005 | 0.63% |
| Retail | 14,261,207 | 474,341 | 3.33% |
| E-commerce | 7,334,636 | 89,649 | 1.22% |
| Telecom | 590,377,329 | 5,914,424 | 1.00% |
| Retail | 61,248,021 | 139,471 | 0.23% |
| E-commerce | 2,250,984 | 204,688 | 9.09% |
| E-commerce | 35,197,874 | 222,050 | 0.63% |
| Tech | 2,943,890 | 22,390 | 0.76% |
| E-commerce | 11,633,187 | 106,534 | 0.92% |
| Retail | 10,070,742 | 54,423 | 0.54% |
| E-commerce | 2,121,967 | 22,305 | 1.05% |
| E-commerce | 36,814,315 | 471,501 | 1.28% |
| Retail | 8,750,270 | 19,365 | 0.22% |

The middle values (medians) are 0.76% for all 15, 1.05% for the 7 online shops
and 0.23% for the 5 retailers.

**Limits to state wherever the rate is described:** large advertisers, 2015,
Facebook only, one table; the paper does not define what counts as a click.

No equally checkable source for a commercial market price was found. Marketing
firms' averages ran from $1.25 (Metricool, 2023, worldwide) to $18.20 (Birch,
October 2026, US, quoted by Shopify). None of them share their data.

## Global Constraints

- Assumptions are never shown as measured evidence.
- The three locked stream hashes in `tests/test_determinism_regression.py` do not change, and `python scripts/seed_protocol_eval.py --verify-committed` exits 0.
- No new `RunConfig` fields. The web page, the other commands and saved runs behave as before; `socio_sim/ads/markets.py` keeps its 2013 rates for the web page.
- Every control has a case in `tests/test_controls_live.py`, for 3 seeds.
- User-facing text is plain: no "tick", "agent", "CTR" or "CPM".
- Evidence, claim, secret, numeric-provenance and asset scans pass.
- Commits end with `Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>`. Nobody commits to `main` directly.

## Review Focus

1. A scenario file written for plan 2 (with `similarity`, an old category name, or no currency): a clear one-line message each, no traceback. Test in task 4.
2. Several campaigns with different categories: each click rate is listed once with the right kind of business, and entered rates are not listed as assumed. Test in task 3.
3. Two scenario runs started at the same moment: two folders, neither overwritten. Test in task 5.
4. A scenario file name with spaces or non-English letters: the folder is still created. Test in task 5.
5. A long run on a slower computer: the estimate says it is only a guide, and small runs show no warning. Test in task 6.

---

### Task 1: Licence

**Files:**
- Create: `LICENSE`
- Modify: `scripts/wheel_qa.py` (its list of required files), `README.md` (one line under a "Licence" heading)

- [ ] **Step 1:** Make `wheel_qa.py` fail when the wheel holds no `LICENSE` under its `dist-info` folder.
- [ ] **Step 2:** Build a wheel and run it. Expected: FAIL naming `LICENSE`.
- [ ] **Step 3:** Add the standard MIT text with `Copyright (c) 2026 jviola1019`. `pyproject.toml` already says `license = "MIT"`, and setuptools 77 picks the file up by itself.
- [ ] **Step 4:** Rebuild and rerun. Expected: PASS.
- [ ] **Step 5:** Commit: `docs: add the MIT licence`.

### Task 2: Click rates from the Facebook study

**Files:**
- Create: `socio_sim/scenario/click_rates.py`, `tests/test_click_rates.py`
- Modify: `socio_sim/scenario/definition.py` (`Product.category`, remove `DEFAULT_CLICK_RATE`), `socio_sim/scenario/compile.py`, `tests/test_controls_live.py` (category case), `socio_sim/data/evidence_registry.json`, `socio_sim/data/scenario_assumptions.json`

**Interfaces:**
- Produces:
  - `CAMPAIGNS: tuple[tuple[str, int, int], ...]`: kind of business, views, clicks, in the table's order
  - `CATEGORIES = ("online_shop", "retail", "other")`
  - `study_rates(category: str) -> list[float]`: sorted rates; `"other"` means all 15
  - `typical_click_rate(category: str) -> float`: their median, rounded to 4 decimals
  - `Product.category: Literal["online_shop", "retail", "other"] = "other"`

- [ ] **Step 1: Failing tests**

```python
def test_typical_rates_come_from_the_table():
    assert len(CAMPAIGNS) == 15
    assert sum(views for _, views, _ in CAMPAIGNS) == 1_406_832_530
    assert [typical_click_rate(c) for c in ("other", "online_shop", "retail")] == [0.0076, 0.0105, 0.0023]
    assert [len(study_rates(c)) for c in ("other", "online_shop", "retail")] == [15, 7, 5]

def test_a_category_sets_the_click_rate_unless_one_is_entered():
    # helper `scenario` from tests/test_scenario_run.py; category set on the product
    assert base_ctr(category="retail") == 0.0023
    assert base_ctr(category="retail", click_rate=0.02) == 0.02
    assert base_ctr() == rival_base_ctr() == 0.0076
```

- [ ] **Step 2:** Run them. Expected: FAIL, no module `click_rates`.
- [ ] **Step 3:** Implement. Rivals use `typical_click_rate("other")`. Record the source as `ev.external_aggregate.gordon_2019`; point `assumption.scenario.click_rate` at it with the limits above. The 2013 source's record says no public source for social-feed click rates was found: add "as of 2026-07-13; see ev.external_aggregate.gordon_2019".
- [ ] **Step 4:** Controls case becomes `"retail"` to `"online_shop"`, watch `ad clicks`, direction `up`. Run it and the tests above. Expected: PASS.
- [ ] **Step 5:** Commit: `feat(scenario): click rates from a published Facebook study`.

### Task 3: Say what was assumed

**Files:**
- Modify: `socio_sim/scenario/results.py`, `run.py` (`run_scenario`), `socio_sim/scenario/definition.py` (labels), `docs/usage.md`
- Test: `tests/test_scenario_run.py`

**Interfaces:**
- Consumes: `study_rates`, `typical_click_rate` (task 2)
- Produces: `assumed_numbers(s: Scenario) -> list[str]`; `real_size_results(...)["assumed"]` holds the same list. Plan 3 shows it beside the results.

Exact text, one entry per number nobody entered, each listed once:

- Price: `Ads cost USD 8.00 per thousand views. This is our assumption, not a measured price. Marketing firms report averages from about $1 to $18. If you have an ad account, use its price.`
- Click rate: `0.76% of views get a click. This is the middle of 15 US Facebook ad campaigns from 2015, which ranged from 0.04% to 9.09%. Use your own rate if you know it.` For the other categories, "15 US Facebook ad campaigns" becomes "7 US Facebook ad campaigns by online shops" or "5 US Facebook ad campaigns by retailers", with their own range.
- Purchase rate: `5% of clicks lead to a sale. This is our assumption, not a measured rate. Use your own rate if you know it.`

New labels:

| Control | Label |
|---|---|
| `audience.interests` | Main interests |
| `campaigns[].only_interests` | Show only to people whose main interest is |
| `ads.kept_ad_free` | People kept from seeing each campaign, to compare against |
| `platform.harmful_shares` | Set one harmful type yourself (replaces the level above) |

- [ ] **Step 1: Failing tests**

```python
def test_numbers_nobody_entered_are_listed():
    # two products: online_shop and retail; the second campaign enters every number
    lines = assumed_numbers(s)
    assert sum("thousand views" in x for x in lines) == 1
    assert sum("7 US Facebook ad campaigns by online shops" in x for x in lines) == 1
    assert not any("retailers" in x for x in lines)

def test_nothing_is_listed_when_everything_was_entered():
    assert assumed_numbers(all_entered) == []
```

  Also assert in `test_the_example_runs_from_the_command_line` that the output holds "What we assumed" and "not a measured price".
- [ ] **Step 2:** Run. Expected: FAIL, no `assumed_numbers`.
- [ ] **Step 3:** Implement; print the list under "What we assumed" after the results. The purchase rate counts as entered when it is in the campaign's `model_fields_set`.
- [ ] **Step 4:** In `docs/usage.md`, say: each campaign keeps its own ad-free group, so someone kept from one campaign can still see another; interests match a person's main interest only; a harmful type set by hand replaces the overall level for that type.
- [ ] **Step 5:** Run `tests/test_scenario_run.py` and `tests/test_scenario_definition.py`. Expected: PASS. Commit: `feat(scenario): list the numbers we assumed`.

### Task 4: Stricter scenario files

**Files:**
- Modify: `socio_sim/scenario/definition.py`, `socio_sim/scenario/compile.py`, `tests/test_controls_live.py` (drop the similarity case, add a currency to `BASE`), `docs/superpowers/specs/2026-12-23-control-catalogue.md` (row "Homophily": retired by the owner on 2026-12-24)
- Test: `tests/test_scenario_definition.py`

- [ ] **Step 1: Failing test**

```python
@pytest.mark.parametrize("change,line", [
    ({"currency": None}, "currency: Field required"),               # None: key left out
    ({"audience.similarity": 0.2}, "audience.similarity: Extra inputs are not permitted"),
    ({"audience.connections": 7}, "audience.connections: Input should be a multiple of 2"),
    ({"products.0.category": "apparel_footwear"}, "products.0.category: Input should be 'online_shop', 'retail' or 'other'")])
def test_files_from_before_get_one_clear_line(change, line):
    ...  # read_scenario raises ValueError whose lines include `line`
```

- [ ] **Step 2:** Run. Expected: the first three FAIL, the category passes since task 2.
- [ ] **Step 3:** Remove `similarity` and its use in `compile_scenario`; `RunConfig.homophily_rewire_fraction` keeps its default of 0.15, which was also the control's default. Give `connections` `multiple_of=2`; remove the currency's default.
- [ ] **Step 4:** Run the scenario tests and the controls test. Expected: PASS, 46 cases. Commit: `feat(scenario)!: currency required, even connections, one control fewer`.

### Task 5: A folder for every scenario run

**Files:**
- Modify: `run.py`, `docs/usage.md`
- Test: `tests/test_run_cli.py`

**Interfaces:**
- Produces: `new_run_folder(root: Path, name: str) -> Path`: creates and returns `root/name`, else `root/name-2`, `root/name-3` and so on. `mkdir` without `exist_ok` decides, so two runs can't get the same folder.

- [ ] **Step 1: Failing tests:** three calls give `shoe`, `shoe-2`, `shoe-3`; 8 threads calling at once get 8 different folders; the name `Été 靴 2027` works; `run_scenario(file, None)` twice, with the working folder set to `tmp_path`, leaves two `results.json` files.
- [ ] **Step 2:** Run. Expected: FAIL.
- [ ] **Step 3:** `--out` gets no parser default. Scenario runs without it use `new_run_folder(Path("out"), <scenario file's name without .json>)`, created only once the file has been read; every other command keeps `out/run`. The command prints the folder. An `--out` the user names is used as given.
- [ ] **Step 4:** Run. Expected: PASS. Commit: `feat(scenario): keep the results of every run`.

### Task 6: Expected time and memory

**Files:**
- Create: `socio_sim/scenario/run_size.py`
- Modify: `run.py`, `socio_sim/data/scenario_assumptions.json`, `KNOWN_LIMITATIONS.md`
- Test: `tests/test_scenario_run.py`

**Interfaces:**
- Produces: `expected_load(people: int, weeks: int) -> tuple[float, float]`: minutes and gigabytes. Plan 3 shows the same figures beside "Simulated people".

- [ ] **Step 1: Measure** on this computer, one run at a time, without the repeat check: 100, 300, 1,000 and 3,000 people for 1 week; 300 people for 4 weeks; then 10,000 people for 4 weeks if memory allows. Write the table into `AUDIT_LOG.md`.
- [ ] **Step 2: Failing tests:** the estimate is within a factor of 1.5 of every measured run of 1,000 people or more; more people or weeks never lowers it; `run_scenario` prints "This should take about" for a run expected to last 2 minutes or longer, and nothing for a short one.
- [ ] **Step 3:** Fit the simplest formula that passes (time per simulated person and week, plus a fixed start). Runs of up to `REPLAY_AGENT_LIMIT` (2,000) people run twice, because the command repeats them to check the result: count that. Text: `This should take about 12 minutes and 3 GB of memory. That is a guide from one computer; yours may be slower or faster.`
- [ ] **Step 4:** Run. Expected: PASS. Commit: `feat(scenario): say how long a big run takes`.

**Changed while building:** "more people never lowers it" was wrong. Runs of up
to 2,000 people are run twice, so 2,001 people really do take about half as long
as 2,000. The test pins that step. 10,000 people for 4 weeks was not timed: it
would hold the computer for about 13 minutes and 5 GB, and the shorter runs
already show how time and memory grow.

### Task 7: Check normal sales against the simulation

**Files:**
- Modify: `tests/test_scenario_run.py`, `tests/test_controls_live.py`

- [ ] **Step 1:** Add `test_normal_sales_are_what_the_simulation_sells`: 10,000 people, 2,000 normal sales a week, 2 weeks, 300 simulated, seeds 1 to 4. The mean number of `organic_conversion` events of campaign `c0`, times `people_scale`, is within 3 standard errors of `normal_sales` (4,000).
- [ ] **Step 2:** In the controls test, "normal sales" watches the count of those events instead of the printed figure. Its two cases use 0 to 5,000 weekly sales, and 1 to 2 weeks at 5,000.
- [ ] **Step 3:** Prove it bites: set `baseline_daily_rate` to 0 in `compile_scenario`, run both, expect FAIL, restore.
- [ ] **Step 4:** Commit: `test: check normal sales against the simulation`.

### Task 8: Records and GitHub settings

- [ ] **Step 1:** Rerun the example. Update its output and wording in `README.md`; update `docs/usage.md`, `CHANGELOG.md`, `KNOWN_LIMITATIONS.md`, `SOURCE_LEDGER.md`, the roadmap's status column, `HANDOFF.md` and `AUDIT_LOG.md` (one row per decision, with check output).
- [ ] **Step 2:** Full check: `pytest`, `ruff check .`, the five scans, the seed study's `--verify-committed`, and `wheel_qa.py` from a clean clone.
- [ ] **Step 3:** One fresh reviewer reads the whole branch; one round of fixes.
- [ ] **Step 4:** Require `test`, `controls` and `windows` on `main`, keeping "up to date before merging" on. Read the setting back.
- [ ] **Step 5:** Open the pull request. The owner merges it.
