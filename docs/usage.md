# SocioSim Usage

SocioSim runs synthetic scenarios under explicit assumptions. Outputs are not
estimates of real-world performance.

## Run

```bash
python run.py
python run.py --web
python run.py --llm                     # bootstrap a free local Ollama model
python run.py --profile aggregate_matched_prototype
python run.py --classifier synthetic_template_classifier
python run.py --measure-classifier
python run.py --scenario examples/scenario_trail_shoe.json
```

### Run a scenario file

A scenario file describes a business: its products and prices, the audience, the
ad campaigns and any rivals. The run prints views, clicks, ad sales, spending
and sales value for the whole business, in its own currency, and saves them as
`results.json`. Every run gets a folder of its own, named after the file:
`out/scenario_trail_shoe`, then `out/scenario_trail_shoe-2`. The same
goes for a folder you name with `--out` if it already holds a run.

- Amounts are whole numbers in the currency's smallest unit: `12900` is $129.00.
- Only a name, a currency, one product with a price, the number of people and one
  campaign with a budget are needed. Everything else has a default, listed in
  `socio_sim/scenario/definition.py`.
- Outside US dollars, each campaign must state its market price per thousand
  views (`market_cpm_minor`). No default exists for other currencies.
- A campaign longer than 4 weeks is simulated for 4; the rest is taken to be the
  same, and the output says so.
- The click rate (`click_rate`) is the average person's before they tire. In a
  run it ends up lower, by about a sixth in the example; the output shows both
  the clicks and their share of views.
- **If you know your own numbers, enter them.** For a price, click rate or
  purchase rate you leave out, the tool assumes one and lists it under "What we
  assumed", and in `results.json` under `assumed`.
- Without a click rate, the product's `category` decides: `online_shop` 1.05%,
  `retail` 0.23%, `other` 0.76%. These are the middle rates of 15 large US
  Facebook campaigns from 2015 ([Gordon and others, 2019](https://doi.org/10.1287/mksc.2018.1135)).
  Single campaigns in that study ranged from 0.04% to 9.09%, and it does not say
  what counts as a click.
- `interests` and `only_interests` match a person's **main** interest only.
  Someone who likes sports second-most is not reached by an ad for sports fans.
- Each campaign keeps its own group of people from seeing it
  (`ads.kept_ad_free`), to compare against. Someone kept from one campaign can
  still see another.
- A share set in `platform.harmful_shares` replaces the overall `harmful_level`
  for that type. The level still applies to the types you leave out.
- Ad sales come on top of normal sales. They include sales shortly after the
  campaign ends. If your purchase rate counts people who would have bought
  anyway, so do the ad sales.
- `report.md`, in the same folder, covers harmful posts, moderation, engagement
  and the network, for the simulated people only.
- A mistake in the file is listed by its place, such as
  `campaigns.0.budget_minor: Field required`. Counting starts at 0.

### CLI flag reference

Authoritative source: `python run.py -h`.

| Flag | Meaning |
|------|---------|
| `--web` | Launch the local web console instead of a CLI run |
| `--port` | Web console port (default 8765) |
| `--bind` | Web bind address; non-loopback requires `SOCIOSIM_ACCESS_TOKEN` + `SOCIOSIM_ALLOWED_HOSTS` and sends the token over cleartext HTTP (see SECURITY.md) |
| `--no-open` | Do not auto-open the browser with `--web` |
| `--llm` | Bootstrap a free local Ollama server + model for content generation |
| `--profile` | Scale preset: `quick`, `test`, `standard`, `aggregate_matched_prototype` |
| `--jurisdictions` | Policy packs to apply (US, EU, CN) |
| `--benchmark` | Aggregate-target set name |
| `--classifier` | `synthetic_noise_classifier` or `synthetic_template_classifier` |
| `--dynamic-graph` | Enable follow/unfollow/churn dynamics |
| `--model` | LLM model name for `--llm` |
| `--host` | LLM server host |
| `--agents` / `--ticks` | Override profile scale |
| `--seed` | Root seed (same config+seed => identical event stream) |
| `--replicates` | Monte Carlo replicates (Research mode when > 1) |
| `--workers` | Parallel workers for replicates |
| `--validate` | Sensitivity + aggregate-fit diagnostics -> `VALIDATION_REPORT.md`, then exit |
| `--backtest` | Held-out aggregate-fit diagnostics -> `BACKTEST_REPORT.md`, then exit |
| `--measure-classifier` | Classifier-component benchmark (license/source: `docs/DATA_MANIFEST.md`) -> `BENCHMARK_REPORT.md`, then exit |
| `--sens-samples` | LHS samples for `--validate` |
| `--media` | Synthesize N deterministic PNG images (+1 APNG) |
| `--out` | Output folder. Default `out/run`; a scenario file gets a new folder for every run |
| `--scenario` | Run a business scenario file and print its results at real size |
| `--status` | Show saved runs, disk space and the state of the run-history database, then exit |
| `--cleanup` | Apply the retention rule to `out/`; a dry run unless `--yes` is given. Needs `--keep-last`, `--max-age-days` or both |
| `--keep-last` | Retention: keep the N most recent runs |
| `--max-age-days` | Retention: delete runs older than N days |
| `--yes` | Confirm a `--cleanup` deletion |
| `--vacuum-db` | Shrink the run-history database after deletions, then exit |
| `--export-all` | Copy every run in `out/` to a folder, with a checksum file for each, then exit |
| `--verify-export` | Check an exported run against its checksum file, then exit |

Classifier modes are synthetic mechanics modes:

- `synthetic_noise_classifier`
- `synthetic_template_classifier`

Notes on output honesty gates shared by the CLI and web UI:

- Observed-vs-target comparison tables are suppressed on both surfaces while
  the bundled targets' evidence records are `unsupported`
  (`socio_sim.evidence.targets_metadata_complete`).
- Replicate intervals are labeled "95%" only at 20+ replicates; below that
  the CLI prints "percentile range over N=<n> replicates".
- A web run with ads enabled requires `holdout_fraction > 0` (rejected with
  a 400 otherwise): lift/p-value output needs a control group.

## Evidence

Machine-readable evidence records live in:

- `socio_sim/data/evidence_registry.json`
- `socio_sim/data/scenario_assumptions.json`

Every metric exported by the web/API/report payload carries provenance metadata
with valid and invalid uses.

## Assets

The dashboard uses registered v4 assets under
`socio_sim/web/static/assets/v4/`. They are synthetic decorative artwork, not
visual evidence.

Run:

```bash
python scripts/asset_qa.py
```

## Verification

Use:

```bash
python -m ruff check socio_sim tests run.py
python -m pytest -q --cov=socio_sim --cov-report=term-missing --cov-fail-under=85
python scripts/evidence_gate.py
python scripts/claim_scan.py
python scripts/secret_scan.py
python scripts/asset_qa.py
python -m playwright install --with-deps chromium   # once, before the browser runs
python -m pytest -q tests/test_e2e_playwright.py
python -m pytest -q tests/test_a11y_axe.py          # axe-core accessibility gate
```

CI additionally runs `scripts/license_inventory.py`, `bandit`, `pip-audit`,
and a wheel build + packaged-data assertion (see
`.github/workflows/ci.yml`).
