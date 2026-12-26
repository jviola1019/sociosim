# SocioSim

SocioSim is a deterministic synthetic scenario simulator for policy, moderation,
feed, advertising, and audit-workflow experiments.

The non-negotiable boundary is simple: synthetic assumptions must never be
presented as measured evidence. Outputs are scenario diagnostics, not estimates
of real-world performance.

## Install

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows
source .venv/bin/activate       # macOS/Linux
pip install -e .
pip install -e .[dev,e2e,security,asset]
```

## Run

```bash
python run.py --web                     # SocioSim Studio, in your browser
python run.py                           # a run from the command line
python run.py --llm                     # bootstrap a free local Ollama model for post text
python run.py --profile aggregate_matched_prototype
python run.py --classifier synthetic_template_classifier
python run.py --measure-classifier
python run.py --validate                # sensitivity + aggregate-fit diagnostics
python run.py --backtest                # held-out aggregate-fit diagnostics
```

### SocioSim Studio

`python run.py --web` opens the studio. You describe a product, an audience and an ad
budget in four short steps. A simulation then shows what could come of it: whether the
ads pay for themselves, who saw them, how often, and where every number comes from. It
is made for people in marketing, finance and analysis who are not simulation experts.

Everything stays on your computer. The guide is in [docs/usage.md](docs/usage.md); what the
studio cannot tell you is in [KNOWN_LIMITATIONS.md](KNOWN_LIMITATIONS.md#the-studio).

All options are documented in `docs/usage.md` (or `python run.py -h`).
Determinism contract: the same config + seed produces a bit-identical event
stream, with deterministic replay verified by SHA-256 comparison.

### Run a scenario file

A scenario file describes a business, its audience and its ads. This one sells a
trail shoe for $129.00 to 50,000 people in the US, with $5,000 of ads over four
weeks:

```bash
python run.py --scenario examples/scenario_trail_shoe.json
```

```text
Campaign 1: Trail shoe, 4 weeks
  Spent            USD 4,999.23 of USD 5,000.00
  Views            620,000
  Clicks           3,917 (0.63% of views)
  Ad sales         196, on top of normal sales
  Sales value      USD 25,265.12
  Return on spend  5.05 times the spend

Normal sales in 4 weeks, without ads
  Trail shoe: 160
```

These are simulated results, not a forecast. They follow from the numbers in the
file and from three the file leaves out, which every run lists under "What we
assumed":

- a click rate of 0.76%, the middle of 15 large US Facebook campaigns from 2015
  ([Gordon and others, 2019](https://doi.org/10.1287/mksc.2018.1135)). The result
  is a little lower, because people tire of ads;
- a price of $8.00 per thousand ad views and a purchase rate of 5%, which are our
  assumptions, not measurements.

Put in your own numbers before drawing conclusions. How to write a file:
`docs/usage.md`.

### Security model

The studio is a React page served by a FastAPI application on Uvicorn (`socio_sim/api/`). It
binds `127.0.0.1` and is a single-user research tool. Mutating
requests require a per-session token; Host/Origin allow-lists guard DNS
rebinding. Binding beyond loopback (`--bind`) requires
`SOCIOSIM_ACCESS_TOKEN` and `SOCIOSIM_ALLOWED_HOSTS`, and the token then
travels as cleartext HTTP — front with a TLS-terminating reverse proxy on
untrusted networks. A private/RFC1918 `llm_base_url` requires
`SOCIOSIM_LLM_ALLOWED_HOSTS`. Details: `SECURITY.md`;
residual limitations: `KNOWN_LIMITATIONS.md`.

### Aggregate fit: the honest number

Benchmark target values were verified against their primary sources; most of
the previous ones were contradicted by the papers they cited and are retired
to `legacy_unsupported_*`. The **base model does not reproduce the corrected
targets (I = 6.03, cutoff 3.0)** — published, not tuned away. The separate
`aggregate_matched_prototype` profile was history-matched to those
source-checked targets by moving model parameters only (no target/tolerance
touched), reaching **I = 2.50 on its fitting seed (42)**. Under the locked
seed-generalization protocol (20 fitting / 20 validation / 20 holdout
seeds, all replay-verified) it passes on only **60% of the holdout seeds**
(median I 2.50, p95 4.64, max 5.08) — below the ≥80% acceptance bar — so
its honest label is the **seed-42 aggregate demonstration profile**: a
demonstration on one seed, NOT a distributional match, and NOT validation,
calibration, or prediction. Full distributions:
[docs/AGGREGATE_FIT_FINDINGS.md](docs/AGGREGATE_FIT_FINDINGS.md); artifact:
`socio_sim/data/seed_protocol_results_v1.json`.

### Output honesty gates

These apply to the command line and the old page at `/old`. The studio shows no
comparison with targets.

- Observed-vs-target comparisons are suppressed on both
  while the bundled targets' evidence is `unsupported`
  (`socio_sim.evidence.targets_metadata_complete`).
- Replicate intervals are labeled "95%" only at 20+ replicates.
- A run from the old page with ads enabled requires `holdout_fraction > 0` (HTTP 400
  otherwise) — lift/p-value output needs a control group.
- Campaign-editor economics echo per-field `economics_provenance`
  (`user_supplied` vs `scenario_assumption_default`), and `/api/meta`
  labels its defaults `scenario_assumption`.

Classifier modes are synthetic mechanics modes:

- `synthetic_noise_classifier`
- `synthetic_template_classifier`

No runtime classifier mode is a real deployable classifier. Component benchmark
diagnostics apply only to the benchmark artifact generated by
`python run.py --measure-classifier`.

## Evidence Contract

Machine-readable evidence records live in:

- `socio_sim/data/evidence_registry.json`
- `socio_sim/data/scenario_assumptions.json`

Metric payloads include provenance metadata: evidence ID, evidence kind,
verification status, valid uses, invalid uses, and limitations.

Current built-in behavior, persona, advertising, profile, policy-timing, content
rate, and classifier operating-point defaults are scenario assumptions unless a
user supplies evidence. Legacy aggregate target files are aggregate-fit
diagnostics only because their source metadata is incomplete.

## Assets

The old page uses v4 direct-use assets under:

`socio_sim/web/static/assets/v4/`

These are project-owned synthetic decorative PNGs. They are not documentary
images, screenshots, testimonials, product claims, KPIs, or evidence.

Run asset QA with:

```bash
python scripts/asset_qa.py
```

## Verification

```bash
python -m ruff check socio_sim tests run.py
python -m pytest -q --cov=socio_sim --cov-report=term-missing --cov-fail-under=85
python -m playwright install --with-deps chromium   # once, before the browser runs
python -m pytest -q tests/test_e2e_playwright.py
python -m pytest -q tests/test_a11y_axe.py          # axe-core accessibility gate
python scripts/evidence_gate.py
python scripts/claim_scan.py
python scripts/secret_scan.py
python scripts/asset_qa.py
python scripts/numeric_provenance_scan.py
(cd frontend && npm ci && npm test && npm run build)   # the interface; needs Node
python run.py --measure-classifier
python run.py --backtest
```

`python -m build --wheel` requires the `build` package and should be run from an
environment where the package is installed. `python scripts/wheel_qa.py`
then deep-verifies the wheel (packaged data parses, every registered asset
present with matching SHA-256, one PNG per role fully decoded), and CI
additionally installs the wheel into a clean venv and runs a
replay-verified simulation from it.

On POSIX/CI, `make verify` runs the whole suite in CI order (see
`Makefile`; on Windows run the same commands directly). Release/rollback/
retention notes: `docs/RELEASE.md`. Optional env vars: `.env.example`.

## Use Boundaries

Do not use SocioSim outputs to target, rank, enforce against, or predict real
people, organizations, platforms, campaigns, or public events. Policy mappings
are research approximations and are not legal advice.

## Licence

MIT, see `LICENSE`. The bundled benchmark samples keep their own licences,
listed in `docs/DATA_MANIFEST.md`.
