# Studio Plan 2: Engine and Scenarios Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Fix how ads are priced, how budgets are spent and how sales are counted, then let a business user describe a product, audience and campaign in one file and get results at the size of their real business.

**Architecture:** The engine gains optional campaign inputs. When they are absent, every event stays byte for byte the same. A new `socio_sim/scenario/` package holds one typed definition per control, turns a scenario into engine inputs, and scales the results back up. A test moves every control from low to high and fails if nothing the user sees changes.

**Tech Stack:** Python 3.11+, NumPy, Pydantic 2 (already installed with FastAPI), pytest.

**Spec:** [design](../specs/2026-12-23-studio-redesign-design.md) sections 5, 9.1 and 10; [control catalogue](../specs/2026-12-23-control-catalogue.md) sections 2, 5 and 7. Sequence: [roadmap](2026-12-23-studio-roadmap.md). Needs [plan 1](2026-12-23-studio-01-foundation.md) merged first.

## Global Constraints

- The EU, US and CN stream hashes in `tests/test_determinism_regression.py` stay unchanged.
- No new `RunConfig` fields: its hash is pinned by the committed seed study. `python scripts/seed_protocol_eval.py --verify-committed` must exit 0 after every task.
- A `Scenario` field is added only with the result it changes.
- Money is stored as whole minor units beside one ISO 4217 code. No default amount is shown in a currency it was not stated in.
- Every new assumed number is registered in `socio_sim/data/scenario_assumptions.json`. The text always calls it an assumption.
- Labels are copied from the catalogue. No "ticks", "agents" or "CTR" in a label.
- New dependency line: `pydantic>=2.14,<3`, in `pyproject.toml` and `requirements.txt`.
- Branch `feat/studio-02-engine`. Commit messages end with `Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>`.
- **FULL CHECK** is the block in plan 1, with `tests/test_controls_live.py` as a fourth parallel group, plus the seed study command above.

## Review Focus

1. **The budget is smaller than the price of one view.** Zero views and a stated reason, no division error. Test in Task 7.
2. **The highest price is far below the market price.** Zero views, and the result says the price is why. Test in Task 7.
3. **A business smaller than the simulation** (200 people). Everyone is simulated once and nothing is scaled up. Test in Task 7.
4. **A yen or dinar business.** The same decisions as in dollars, apart from rounding. Test in Task 7.
5. **A run saved before this plan.** It loads and replays identically. Test in Task 1.

---

### Task 1: Fair prices for ad views

**Files:**
- Create: `socio_sim/ads/pricing.py`, `tests/test_ad_pricing.py`
- Modify: `socio_sim/ads/campaigns.py`, `socio_sim/ads/auction.py`, `socio_sim/data/scenario_assumptions.json`

**Interfaces:**
- Produces: `Campaign.market_cpm: float | None = None` (average cost per thousand views) and `Campaign.max_cpm: float | None = None` (most the advertiser will pay; `None` means the going price). In `pricing.py`:

```python
MARKET_PRICE_SPREAD = 0.5   # registered assumption: how much view prices vary
def seeded_uniform(*key: object) -> float: ...            # in (0, 1), from blake2s of "|".join(key)
def market_price(campaign: Campaign, root_seed: int, replicate: int, person: int, tick: int) -> float: ...
```

The tests do not determine these rules, so they are fixed here:

1. `price = market_cpm / 1000 * exp(s*z - s*s/2)`, where `s` is the spread and `z = NormalDist().inv_cdf(seeded_uniform(root_seed, replicate, "price", person, tick))`. The average equals what the user typed. All campaigns share one `z` per person and hour.
2. A campaign bids `max_cpm / 1000`, or its own drawn price when `max_cpm` is `None`. It takes part only if the bid is at least its drawn price and that price fits its remaining budget.
3. Highest bid wins. Ties go to the lowest `seeded_uniform(root_seed, replicate, "tie", campaign.id, person, tick)`.
4. The winner pays the larger of its own drawn price and the second bid, never more than its remaining budget. `RESERVE_PRICE` is not used.
5. Either every campaign has `market_cpm` or none does. A mix raises `ValueError("market_cpm must be set on every campaign or on none")`.

- [ ] **Step 1: Write the failing tests** (`run_week` is a local helper: 1,000 people, 168 hours, given campaigns and seed; it returns views, clicks and spend per campaign)

```python
def test_average_cost_is_what_the_user_typed():
    r = run_week([camp("a", market_cpm=8.0)])["a"]
    assert r.spend / r.views * 1000 == pytest.approx(8.0, rel=0.02)

def test_paying_more_wins_more_views():
    v = [run_week([camp("a", market_cpm=8.0, max_cpm=m)])["a"].views for m in (4.0, 8.0, 16.0, None)]
    assert v == sorted(v) and v[0] < 0.25 * v[3]

def test_identical_campaigns_share_views_evenly():
    r = run_week([camp("a", market_cpm=8.0), camp("b", market_cpm=8.0)])
    assert abs(r["a"].views - r["b"].views) < 0.05 * r["a"].views

def test_currency_size_does_not_change_decisions():
    usd, jpy = (run_week([camp("a", market_cpm=8.0 * k, budget=20.0 * k)])["a"] for k in (1, 150))
    assert (usd.views, usd.clicks) == (jpy.views, jpy.clicks)

def test_mixed_pricing_is_refused():
    with pytest.raises(ValueError, match="every campaign or on none"):
        run_week([camp("a", market_cpm=8.0), camp("b")])

def test_old_campaign_records_are_unchanged():
    spec = campaign_to_spec(Campaign(id="a", advertiser="A", bid=2.0, budget=100.0))
    assert not {"market_cpm", "max_cpm"} & set(spec)
    assert campaigns_from_specs([spec])[0].market_cpm is None
```

- [ ] **Step 2: Run them.** `python -m pytest -q tests/test_ad_pricing.py`. Expected: FAIL, unexpected argument `market_cpm`.
- [ ] **Step 3: Implement.** `run_auction` keeps its present path when `market_cpm` is `None`. `campaign_to_spec` leaves out any field added by this plan while it is `None`.
- [ ] **Step 4: Register the spread** as `assumption.ads.market_price_spread` in the assumptions file.
- [ ] **Step 5: Run the new tests, then FULL CHECK.** Expected: pass, and all `0`.
- [ ] **Step 6: Commit** `feat(ads): price views against a market price and settle ties by seeded chance`.

### Task 2: Spend the budget evenly and stop on time

**Files:**
- Modify: `socio_sim/ads/campaigns.py`, `socio_sim/ads/auction.py`
- Test: `tests/test_ad_pacing.py`

**Interfaces:**
- Consumes: `Campaign.market_cpm` from Task 1.
- Produces: `Campaign.active_ticks: int | None = None`, the hours the campaign runs for. `None` keeps today's behaviour.

A campaign may bid only while `spent < initial_budget * (tick + 1) / active_ticks`. While it waits for its next share, its `ad_opportunity` events are still logged, so the ad-free comparison stays fair. From `active_ticks` on, it logs and bids nothing.

- [ ] **Step 1: Write the failing tests**

```python
def test_a_tight_budget_lasts_the_whole_week():
    r = run_week([camp("a", market_cpm=8.0, budget=20.0, active_ticks=168)])["a"]
    assert 19.9 <= r.spend <= 20.0
    assert all(0.12 <= day / r.spend <= 0.17 for day in r.spend_by_day)

def test_nothing_happens_after_the_campaign_ends():
    log = run_log([camp("a", market_cpm=8.0, budget=1e6, active_ticks=72)])
    assert max(e["tick"] for k in ("ad_opportunity", "ad_auction") for e in log.by_kind(k)) == 71
```

- [ ] **Step 2: Run them.** Expected: FAIL, unexpected argument `active_ticks`.
- [ ] **Step 3: Implement, run FULL CHECK, commit** `feat(ads): spread the budget over the campaign`.

### Task 3: Normal weekly sales replace the hidden purchase habit

**Files:**
- Modify: `socio_sim/ads/campaigns.py`, `socio_sim/ads/auction.py`
- Test: `tests/test_normal_sales.py`

**Interfaces:**
- Produces: `Campaign.baseline_daily_rate: float | None = None`, the average chance per person per day of buying without ads. `None` keeps the current hidden habit.

Each person's chance becomes `base_conversion * rate / mean(base_conversion over everyone)`, capped at 1. People keep their differences and only the average changes. The random draw is always taken, even at a rate of 0, so other campaigns' draws do not shift.

- [ ] **Step 1: Write the failing tests**

```python
@pytest.mark.parametrize("rate", [0.0, 0.002, 0.05])
def test_organic_sales_match_the_entered_rate(rate):
    counts = [organic_sales(rate, people=1000, days=7, seed=s) for s in range(1, 7)]
    expected = rate * 1000 * 7
    assert abs(mean(counts) - expected) <= 3 * sqrt(expected / 6)

def test_one_campaigns_rate_does_not_move_anothers():
    first, second = (organic_events_of("b", rate_of_a=r) for r in (0.0, 0.05))
    assert first == second and first
```

- [ ] **Step 2: Run them.** Expected: FAIL, unexpected argument.
- [ ] **Step 3: Implement, run FULL CHECK, commit** `feat(ads): normal weekly sales as an input`.

### Task 4: Add up the chances of a sale

**Files:**
- Modify: `socio_sim/ads/auction.py`, `socio_sim/ads/measure.py`, `socio_sim/pipeline.py`, `socio_sim/data/scenario_assumptions.json`
- Test: `tests/test_summed_sales.py`

**Interfaces:**
- Produces: `AdSystem.expected: dict[str, ExpectedAds]`, held in memory and never written to the event log:

```python
@dataclass
class ExpectedAds:
    clicks: float = 0.0
    ad_sales: float = 0.0           # all sales these views lead to
    ad_sales_in_run: float = 0.0    # only those landing before the run ends
```

For each ad view with click chance `p`: add `p`, `p * base_cvr`, and `p * base_cvr * (1 - (1 - SALE_DELAY_P) ** (n_ticks - tick))`. `SALE_DELAY_P = 0.25` names the number now written inside `simulate_response`. `measure_campaign` gains `expected_clicks`, `expected_ad_sales` and `expected_ad_sales_in_run`. `_headline_metrics` gains `ad_sales_expected`, the total of `expected_ad_sales`.

- [ ] **Step 1: Write the failing tests** (click rate 0.05 and purchase rate 0.2, so there are enough sales to compare)

```python
def test_summed_and_counted_sales_agree():
    runs = [sales(seed=s) for s in range(1, 9)]
    diff = [r.counted - r.expected_in_run for r in runs]
    assert abs(mean(diff)) <= 3 * stdev(diff) / sqrt(len(diff))

def test_summing_removes_most_of_the_noise():
    runs = [sales(seed=s) for s in range(1, 9)]
    assert stdev(r.expected_in_run for r in runs) < 0.5 * stdev(r.counted for r in runs)
```

- [ ] **Step 2: Run them.** Expected: FAIL, no attribute `expected`.
- [ ] **Step 3: Implement and register `SALE_DELAY_P`.** The three locked hashes prove that no event changed.
- [ ] **Step 4: Run FULL CHECK, commit** `feat(ads): sum known sale chances beside the counted sales`.

### Task 5: Ads shown beside harmful posts

**Files:**
- Modify: `socio_sim/analytics/metrics.py`, `socio_sim/presets.py:170-176` (its text says this cannot be measured)
- Test: `tests/test_brand_safety.py`

**Interfaces:**
- Produces: `brand_safety(log: EventLog) -> dict` with `ad_views`, `beside_harmful`, `rate` and `ci`; also `summarize_run(...)["brand_safety"]`.

One feed is all `impression` events with the same person and hour, in log order. An ad view counts when the item directly before or after it has a true category in `HARMFUL_CATEGORIES`. The interval is the existing `wilson_interval`. With no ad views, `rate` is NaN.

- [ ] **Step 1: Write the failing tests**

```python
def test_only_direct_neighbours_in_the_same_feed_count():
    log = feeds([["ok", "AD", "harmful"], ["harmful", "ok", "AD"], ["AD"]])
    assert brand_safety(log) | {"ci": None} == {"ad_views": 3, "beside_harmful": 1, "rate": 1 / 3, "ci": None}

def test_no_ads_means_no_rate():
    assert math.isnan(brand_safety(feeds([["ok"]]))["rate"])
```

- [ ] **Step 2: Run, implement, run FULL CHECK, commit** `feat(analytics): report ads shown beside harmful posts`.

### Task 6: One definition for every control

**Files:**
- Create: `socio_sim/scenario/__init__.py`, `socio_sim/scenario/money.py`, `socio_sim/scenario/definition.py`
- Test: `tests/test_scenario_definition.py`

**Interfaces:**
- Produces:

```python
CURRENCIES: dict[str, int]                              # money.py: code -> decimals
def to_minor(amount: str, currency: str) -> int: ...    # "1200.50", "USD" -> 120050; ValueError if too precise
def to_major(minor: int, currency: str) -> Decimal: ...

@dataclass(frozen=True)
class Control:                                          # definition.py, attached with Annotated
    label: str; step: int; advanced: bool = False; unit: str = ""; when: str = ""

class Scenario(BaseModel): ...                          # extra="forbid", schema_version: Literal[1] = 1
def iter_controls(model: type[BaseModel] = Scenario) -> list[tuple[str, Control]]: ...   # ("audience.people", Control)
```

`CURRENCIES` holds the euro, the 29 currencies the European Central Bank publishes, and KWD, BHD, JOD, OMR and TND. Decimals are 0 for JPY, KRW and ISK, 3 for those last five, and 2 for the rest.

**The controls**

| Path | Label | Values, default in bold |
|---|---|---|
| `name` | Scenario name | text |
| `currency` | Currency | **USD** |
| `products[].name` | Name | text |
| `products[].category` | Product category | the existing verticals, **none** |
| `products[].price_minor` | Price | over 0 |
| `products[].weekly_sales` | Normal weekly sales | 0 to `people`, **0** |
| `audience.places` | Where are they? | US, EU, China, one or more; **US** |
| `audience.people` | How many people? | 100 to 1,000,000,000; counted before ages and interests narrow them |
| `audience.ages` | Ages | the six existing groups; **all from 18 up** |
| `audience.interests` | Interests | the eight topic names; **any** |
| `audience.connection_style` | How are people connected? | **Like a social network**, Close communities |
| `audience.connections` | Typical connections per person | 2 to 50, **10** |
| `audience.friends_know` | Do friends know each other? | 0 to 100%, **30%** |
| `audience.similarity` | How alike are connected people? | 0 to 100%, **15%** |
| `audience.connection_change` | How fast do connections change? | **Never**, Slowly, Quickly |
| `audience.leaving_monthly` | People leaving per month | 0 to 90%, **0%** |
| `platform.harmful_level` | How much harmful content? | Low, **Typical**, High |
| `platform.harmful_shares` | Adjust each type | seven optional shares |
| `platform.ai_share` | Posts made with AI | 0 to 100%, **8%** |
| `platform.flag_precision` | Of posts flagged, how many deserve it? | 1 to 100%, **90%** |
| `platform.flag_recall` | Of harmful posts, how many get flagged? | 0 to 100%, **85%** |
| `platform.reviewer_accuracy` | How often are reviewers right? | 0 to 100%, **92%** |
| `platform.review_delay_hours` | Review delay | 0 to 168, **6** |
| `platform.appeals_reversed` | Wrong removals reversed on appeal | 0 to 100%, **70%** |
| `platform.feed_order` | What order do posts appear in? | **Personalized**, Newest first, Random |
| `platform.eu_opt_out` | People who turn off personalized feeds | 0 to 100%, **20%**; EU only |
| `platform.posts_per_visit` | Posts seen per visit | 5 to 50, **20** |
| `ads.label_ads` | Label ads as ads | **on** |
| `ads.kept_ad_free` | People kept ad-free, to compare against | 5 to 50%, **10%** |
| `ads.daily_limit` | Most ads per person per day | 1 to 20, **4** |
| `campaigns[].product` | Product | position in `products`, **0** |
| `campaigns[].budget_minor` | Budget | 0 or more; 0 means no ads |
| `campaigns[].budget_is` | Budget is | **Total**, Per day |
| `campaigns[].weeks` | Runs for | 1 to 52, **4** |
| `campaigns[].market_cpm_minor` | Market price per thousand views | over 0; **8.00 for USD only**, otherwise required |
| `campaigns[].max_cpm_minor` | Highest price you'd pay per thousand views | over 0, **no limit** |
| `campaigns[].click_rate` | Click rate | 0 to 100%; **the category's rate, else 1.2%** |
| `campaigns[].purchase_rate` | Purchase rate | 0 to 100%, **5%** |
| `campaigns[].only_ages`, `only_interests` | Show only to | **everyone in the audience** |
| `rivals[].name` | Rival | text |
| `rivals[].budget_minor` | Rival's budget | same period as your longest campaign |
| `rivals[].max_cpm_minor` | Rival's highest price | over 0, **no limit** |
| `run.simulated_people` | Simulated people | 100 to 10,000, **1,000** |
| `run.random_seed` | Random seed | 0 or more, **42** |

Shares are stored as fractions from 0 to 1. The percentages for clicks and purchases, review and appeals are today's defaults. The 8.00 market price is a new assumption, registered as `assumption.scenario.market_cpm_usd`, and needs a cited source before plan 3 shows it to a user.

- [ ] **Step 1: Write the failing tests**

```python
def test_every_field_is_a_labelled_control():
    paths = [p for p, _ in iter_controls()]
    assert len(paths) == len(set(paths)) == len(leaf_fields(Scenario)) - 1      # all but schema_version
    assert not [c.label for _, c in iter_controls() if re.search(r"tick|agent|ctr|cpm", c.label, re.I)]

@pytest.mark.parametrize("text,code,minor", [("1200.50", "USD", 120050), ("1200", "JPY", 1200), ("1.234", "KWD", 1234)])
def test_money_round_trips(text, code, minor):
    assert to_minor(text, code) == minor and to_major(minor, code) == Decimal(text)

def test_money_refuses_impossible_amounts():
    with pytest.raises(ValueError, match="JPY has no decimals"):
        to_minor("12.5", "JPY")

def test_a_dollar_default_is_never_used_for_yen():
    with pytest.raises(ValidationError, match="Market price per thousand views is needed for JPY"):
        scenario(currency="JPY")

def test_sales_cannot_exceed_the_audience():
    with pytest.raises(ValidationError, match="Normal weekly sales can't be more than the number of people"):
        scenario(people=200, weekly_sales=201)
```

- [ ] **Step 2: Run, implement, run FULL CHECK, commit** `feat(scenario): one typed definition per control`.

### Task 7: Run a scenario and scale the result to the real business

**Files:**
- Create: `socio_sim/scenario/compile.py`, `socio_sim/scenario/results.py`, `examples/scenario_trail_shoe.json`
- Modify: `run.py` (`--scenario PATH`)
- Test: `tests/test_scenario_run.py`

**Interfaces:**
- Consumes: `Scenario`, `to_major`, and the campaign fields from Tasks 1 to 3.
- Produces:

```python
@dataclass(frozen=True)
class CompiledRun:
    config: RunConfig
    campaign_specs: tuple[dict, ...]        # yours first, then rivals; ids "c0", "c1", "r0"
    people_scale: float                     # real people per simulated person
    def campaigns(self, cfg: RunConfig) -> list[Campaign]: ...      # pass as campaigns_fn

def compile_scenario(s: Scenario) -> CompiledRun: ...
def real_size_results(result: RunResult, s: Scenario, c: CompiledRun) -> dict: ...
```

**Compile rules**

| Engine input | Rule |
|---|---|
| People | `n = min(simulated_people, people)`; `people_scale = people / n` |
| Length | `W = min(4, longest campaign)` weeks; `n_ticks = W * 168`; `tick_hours = 1` |
| Campaign length | `w = min(weeks, W)`; `active_ticks = w * 168` |
| Budget | Total for the whole campaign (per day: `* 7 * weeks`), then `* n / people * w / weeks` |
| Normal sales | `baseline_daily_rate = weekly_sales / 7 / people` |
| Targeting | Audience ages and interests, narrowed by "Show only to". An empty overlap raises `ValueError("No one matches both the audience and 'Show only to'")` |
| Connections | Social network: `plc`, `m = round(connections / 2)`, `p = friends_know`. Communities: `ws`, `k = 2 * round(connections / 2)`, `p = 1 - friends_know` |
| Connection change | 0, 0.01 or 0.05 a day, for both gaining and losing ties |
| Leaving | `churn_rate = 1 - (1 - monthly) ** (1 / 30)` |
| Harmful content | Default shares times 0.5, 1 or 2; an adjusted type uses its own share |
| US | Also turns on the FTC rules |
| No budgets | `ads_enabled = False` |

**Results.** For each of the user's campaigns: `views`, `clicks`, `ad_sales`, `spend_minor`, `sales_value_minor`, `return_on_spend` and `why_no_views`. For each product: `normal_sales`, which is weekly sales times the longest campaign's weeks. Clicks and sales use the sums from Task 4. Real figures are simulated figures times `people_scale * weeks / w`. `why_no_views` is `None`, `"no budget"`, `"budget below the price of one view"` or `"highest price below the market"`. `return_on_spend` is `None` without spending.

- [ ] **Step 1: Write the failing tests**

```python
KEYS = ("views", "clicks", "ad_sales")

def test_dollars_yen_and_dinars_give_the_same_decisions():
    usd, jpy, kwd = (run(money(code, rate)) for code, rate in (("USD", 1), ("JPY", 150), ("KWD", Decimal("0.5"))))
    for other in (jpy, kwd):
        assert [other[k] for k in KEYS] == pytest.approx([usd[k] for k in KEYS], rel=0.01)

def test_a_small_business_is_simulated_person_for_person():
    c = compile_scenario(scenario(people=200))
    assert (c.config.n_agents, c.people_scale) == (200, 1.0)

def test_a_bigger_audience_and_budget_scale_together():
    small, big = run(scenario(people=10_000, budget="100")), run(scenario(people=100_000, budget="1000"))
    assert big["views"] == pytest.approx(10 * small["views"], rel=0.01)

def test_per_day_and_total_budgets_agree():
    a, b = scenario(budget="280", budget_is="total", weeks=4), scenario(budget="10", budget_is="per_day", weeks=4)
    assert compile_scenario(a).campaign_specs == compile_scenario(b).campaign_specs

@pytest.mark.parametrize("change,why", [
    ({"budget": "0"}, "no budget"),
    ({"budget": "0.01", "people": 100_000}, "budget below the price of one view"),
    ({"max_cpm": "0.01"}, "highest price below the market")])
def test_no_views_is_explained(change, why):
    r = run(scenario(**{"people": 1000, "weeks": 1} | change))
    assert (r["views"], r["return_on_spend"], r["why_no_views"]) == (0, None, why)

def test_the_example_runs_from_the_command_line(tmp_path):
    out = subprocess.run([sys.executable, "run.py", "--scenario", "examples/scenario_trail_shoe.json",
                          "--out", str(tmp_path)], capture_output=True, text=True, timeout=300)
    assert out.returncode == 0 and "Ad sales" in out.stdout and "synthetic" in out.stdout.lower()
```

- [ ] **Step 2: Run them.** Expected: FAIL, no module `socio_sim.scenario.compile`.
- [ ] **Step 3: Implement.** The example is the design's trail shoe: $129.00, 40 sales a week, 50,000 US people, a $5,000 budget over 4 weeks.
- [ ] **Step 4: Run the example by hand** and read the output as a marketer would. Record the figures in the commit body.
- [ ] **Step 5: Run FULL CHECK, commit** `feat(scenario): run a business scenario at its real size`.

### Task 8: No dead controls

**Files:**
- Create: `tests/test_controls_live.py`

**Interfaces:**
- Consumes: `iter_controls`, `compile_scenario`, `real_size_results`, `summarize_run`.

Each case has a path, a low value, a high value, the conditions its label needs, the watched result and the expected direction. Base case: US, 400 simulated people, 1 week, one campaign with a budget that does not run out, and one equal rival. Three seeds, with the same seeds in both arms. Equal setups run once, in a pool of `min(8, cpu_count - 2)` processes. That is about 200 runs of 5 to 9 seconds each (measured 2026-12-23 at 300 and 600 people), so roughly 3 minutes on this computer.

| Control | Low, high | Watched result | Direction |
|---|---|---|---|
| `places` | US, EU | harmful views | down |
| `flag_recall` (EU) | 0.5, 0.99 | harmful views | down |
| `flag_precision` (EU) | 0.6, 0.99 | moderation precision | up |
| `reviewer_accuracy` (EU) | 0.5, 1 | harmful views | down |
| `review_delay_hours` (EU) | 0, 48 | harmful views | up |
| `harmful_level` | Low, High | harmful views | up |
| `harmful_shares`, each of 7 | 0, 4 times default | harmful views | up |
| `similarity` | 0, 0.8 | harmful views | up |
| `posts_per_visit` | 5, 50 | post views | up |
| `connections` | 4, 24 | median connections | up |
| `friends_know` | 0, 1 | clustering | up |
| `connection_style` | network, communities | median connections or clustering | any |
| `connection_change` | Never, Quickly | number of ties | any |
| `leaving_monthly` | 0, 0.8 | post views | down |
| `simulated_people` | 300, 900 | posts | up |
| `people` | 10,000, 100,000 | ad views | up |
| `ages`, `interests`, `only_ages`, `only_interests` | all, one | ad views | down |
| `daily_limit` | 1, 12 | ad views | up |
| `kept_ad_free` | 5%, 50% | ad views | down |
| `label_ads` (US) | on, off | disclosure figure | changes |
| `budget_minor` | tight, 4 times | ad views | up |
| `budget_is` (tight) | Total, Per day | spend | up |
| `weeks` | 1, 2 | normal sales in the period | up |
| `market_cpm_minor` (tight budget) | 8, 32 | ad views | down |
| `max_cpm_minor` | 4, 16 | ad views | up |
| `click_rate`, `purchase_rate`, `price_minor` | 1, 4 times | return on spend | up |
| `category` | two verticals | ad clicks | changes |
| `campaigns[].product` | cheap, dear | return on spend | up |
| `weekly_sales` | 0, 40 | normal sales | up |
| `rivals[].budget_minor` | 0, ample | your ad views | down |
| `rivals[].max_cpm_minor` | 4, 32 | your ad views | down |
| `random_seed` | 1, 2 | event fingerprint | changes |
| `ai_share` | 0, 0.5 | posts labelled AI-made | up |
| `appeals_reversed` (EU, High harmful content) | 0, 1 | share of appeals granted | up |
| `feed_order` | Personalized, Random | engagements | changes |
| `eu_opt_out` (EU) | 0, 0.9 | engagements | changes |

The three names and `currency` are the only exemptions. Names appear in the results, and Task 7 tests that currency changes nothing.

- [ ] **Step 1: Write the test that finds missing cases first**

```python
def test_every_control_has_a_case():
    exempt = {"name", "currency", "products[].name", "rivals[].name"}
    assert {p for p, _ in iter_controls()} - exempt == {c.path for c in CASES}

@pytest.mark.parametrize("case", CASES, ids=lambda c: c.id)
def test_moving_the_control_changes_what_the_user_sees(case, results):
    low, high = results[case.id]
    assert all(case.moved(a, b) for a, b in zip(low, high)), (case.watch, low, high)
```

`moved` compares each seed's pair: greater, less, or not equal.

- [ ] **Step 2: Run it.** `python -m pytest -q tests/test_controls_live.py`. The directions come from the audit, which used a slightly different network. **If one fails, find out why.** Fix the control, or take it out and tell the owner. Never change a direction or drop a case just to get a pass.
- [ ] **Step 3: Time it.** If it takes more than 4 minutes here, find the slow cases first. Do not drop seeds or cases to save time.
- [ ] **Step 4: Run FULL CHECK, commit** `test: fail the build when a control changes nothing`.

### Task 9: Records and handoff

**Files:**
- Modify: `README.md`, `CHANGELOG.md`, `HANDOFF.md`, `AUDIT_LOG.md`, `SOURCE_LEDGER.md`, `scripts/wheel_qa.py`, `.github/workflows/ci.yml`

- [ ] **Step 1: README.** Add "Run a scenario file", with the example's command and its real output. State that the results are simulated and not a forecast.
- [ ] **Step 2: SOURCE_LEDGER.** Add the price spread, sale delay and $8.00 market price as assumptions without a measured source.
- [ ] **Step 3: Packaging.** `wheel_qa.py` requires `socio_sim/scenario/definition.py`. CI runs the controls test as its own job, so it does not slow the others.
- [ ] **Step 4: Run everything.** FULL CHECK, `python -m pytest -q --cov=socio_sim --cov-fail-under=85`, and the wheel build. Quote the output in AUDIT_LOG.
- [ ] **Step 5: Commit** `docs: scenario files, new assumptions and handoff`, push the branch and open a pull request. The owner merges.
