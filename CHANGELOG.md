# Changelog

All notable changes to SocioSim. Format: Keep a Changelog. Branch: `feat/audit-p0-p1`.

## [Unreleased] — audit P0/P1 remediation

### Added (2026-12-26 pictures and feed, plan 4)
- **A feed you can scroll.** Feed, "The posts" shows what simulated people saw in this run: posts with words
  and photos, your ads, rivals' ads, and what was removed, with real counts from the run. "Day by day" is still there.
- **Your ad, as people see it.** A plan has a business name, and a headline, text and button for each campaign, with a preview.
- **A picture for every product and rival:** your own photo, one drawn on your computer, a new scene drawn around your
  photo, or the name set large. Drawing is an optional download of 7.7 GB, scenes 4.6 GB more. It needs Windows and an
  NVIDIA card with 8 GB. A picture drawn on your computer is shown only after you press "Use this picture".
- **Preferences, Pictures:** download, stop, carry on, remove the parts, delete the pictures. Backups include pictures.
- 208 short lines and 51 photos for the posts, made for SocioSim. The photos were drawn with the same model; Claude
  looked at each one before it went in.

### Removed (2026-12-26 pictures and feed, plan 4)
- **BREAKING: the old page at `/old` is gone,** with its requests `/api/run`, `/api/compare`, `/api/creative` and
  `/api/runs/{id}/export`, and 178 MB of abstract stock pictures. Runs saved there stay in the list and open as text. A
  comparison with published targets is still in the command line (`--validate`, `--backtest`); the stress settings are still in
  `socio_sim/presets.py`.
- `/api/meta` names only the version, the commit and the access token. The `asset` extra is gone.

### Changed (2026-12-26 pictures and feed, plan 4)
- **Plans and runs are in one fixed folder**, `SocioSim` in your user folder, however you start SocioSim.
  `SOCIOSIM_DATA` names another one. What is in `out/sociosim.db` of the start folder is copied over
  once; the old file stays as it is.
- `run.py --cleanup` forgets only the runs it has just deleted. It used to drop the history of every run whose
  folder it could not find, which with one history would include runs made from another folder.

### Added (2026-12-25 SocioSim Studio, plan 3)
- **A new home page.** `python run.py --web` opens the studio: a plan in four short steps, then
  the results. The guide is in `docs/usage.md`.
- **Plans** are saved after every change, and can be copied, exported, opened from a file, deleted
  and brought back. A plan that is open twice is never overwritten without asking.
- **Runs** show progress and time left, can be stopped, and can be edited and run again. Two runs can
  be compared.
- **Summary**: whether the ads are worth it, with 50 possible launches, sliders for the rates, price
  and cost, and what moves the result most.
- **Feed**: a replay of the run day by day, and what three people saw, visit by visit.
- **Marketing**: every simulated person as a dot, grouped by the question you ask, and how many
  people a real test needs.
- **Evidence**: where each number comes from, how much is luck, what was removed from the feed, and
  the figures for a check.
- **Reports**: a page to print, a spreadsheet, and a file with everything.
- **Preferences**: a currency for new plans, a second one to show beside it with today's rate from the
  European Central Bank, theme, motion, backup and delete everything.
- New for scenario files too: what one sale costs, the goal, "Worth it if", low and high
  guesses, a target cost per sale, product actions, and a run without the repeat check.

### Changed (2026-12-25 SocioSim Studio, plan 3)
- **BREAKING**: the page from before the studio moved from `/` to `/old`. Preferences has a link
  to it, and it links back. It stays until the studio's feed shows posts with pictures.
- `out/sociosim.db` gets a new format the first time it is opened. A copy of the old file is
  made first. An older SocioSim still opens the new one, but shows no plans and only the names of
  studio runs.
- Pages may no longer use inline styles, except `/old`.
- The check for unexplained numbers also reads the interface's source.

### Fixed (2026-12-25)
- **The same plan and seed now give the same fingerprint on Windows and on Linux.** Ad prices differed in
  their last digit, too little to change any figure. The random part of a price now has 6 decimals, so
  fingerprints of earlier runs of a scenario file change once. The locked baselines do not.

### Added (2026-12-25 new look, documents only)
- Design and mockup, approved by the owner, for a new look of the studio's results: one moving
  picture per page, 50 possible launches, a day-by-day replay and a crowd that regroups. None
  of it ships yet.
- A test of how low and high guesses should be read, against 15 real campaigns.
- Plan 3 rewritten from task 11 on for the new look. It now has 20 tasks.

### Added (2026-12-24 studio mockup and segment design, documents only)
- A clickable mockup of the whole studio for review:
  `docs/superpowers/specs/mockups/2026-12-24-studio/index.html`. None of its code ships.
- Draft design for people's traits, segments and positioning, with the tests behind it.
- Joint tests of gender, income, education, job, family and area on 19,560 real households
  and four marketing data sets. All six qualify for the design.
- The studio design, control catalogue and roadmap were checked again and corrected.
- The owner approved the mockup and the segment design. Plan 3, the interface, is written.
- Mockup corrected: 31% of harmful posts were removed in the example run, not 27%. The first
  count left out posts removed by reviewers.

### Changed (2026-12-24 owner's decisions on scenario files)
- Without an entered click rate, a scenario uses 0.76%, the middle rate of 15 large
  US Facebook campaigns from 2015. Before, it was 1.2% without a source, so results
  with the default rate are lower now.
- Product categories are online shop (1.05%), retail (0.23%) and other (0.76%),
  from the same study. The old names, with rates from Chinese display ads in
  2013, are refused. The web page keeps them.
- Every result lists the numbers the tool assumed, on screen and in
  `results.json` under `assumed`.
- A file must name its currency. It used to be read as US dollars.
- Typical connections must be an even number. An odd one used to be rounded.
- "How alike are connected people?" (`audience.similarity`) is gone: it changed
  almost nothing.
- Every scenario run gets its own folder, also with `--out`. It used to replace
  the last run's results.
- Large audiences are written out ("10,000" instead of "1e+04").
- A run expected to take two minutes or more says how long, and how much memory.

### Added (2026-12-24 owner's decisions)
- `LICENSE` (MIT). The wheel check fails without it.
- Merges into `main` now need the `controls` and `windows` checks as well as `test`.

### Added (2026-12-24 studio plan 2: scenarios at real size)
- `python run.py --scenario FILE` runs a business described in a file: products,
  prices, audience, ad campaigns and rivals. Results are for the whole business,
  in any of 35 currencies. A campaign with no views says why. Example:
  `examples/scenario_trail_shoe.json`; format: `docs/usage.md`.
- Ads can be priced around a market price per thousand views, with a highest
  price per campaign. Equal offers are settled by seeded chance, so the first
  campaign in the list no longer wins every tie.
- A campaign can spread its budget evenly over its length.
- Normal weekly sales can be entered instead of simulated.
- Clicks and ad sales are also reported as summed chances, which stay steady
  where counted sales are only a handful.
- The report shows how often ads appear beside harmful posts.
- A test moves every scenario control from low to high and fails if no result
  changes. It has its own CI job. Ad controls move the printed results; the
  others move the run report, or the posts themselves.
- `pydantic` is a direct requirement (FastAPI already installed it).

Ad prices, spending and normal sales change only for scenario files. The web
page, the other commands and saved runs otherwise behave as before.

### Fixed (2026-12-24 deferred maintenance)
- `--bind` to a public address without its token or host list prints the reason
  instead of a traceback. The exit code is 1.
- `--bind ::1` works.
- The licence inventory names a licence for packages that use the newer metadata
  field. It left 46 of 69 blank.
- The package states its licence in the current format; the old one stops
  working in builds after 2027-02-18. Building now needs setuptools 77 or later.
- The example command names a model with an open licence (`qwen2.5:1.5b`).

### Changed (2026-12-24 deferred maintenance)
- CI also tests on Windows, and its actions run on Node 24.
- The security layer refuses websocket requests. Nothing used them.

### Changed (2026-12-23 studio plan 1: new server foundation)
- **BREAKING**: `socio_sim.web.app` is gone. `python run.py --web` now runs a
  FastAPI application on Uvicorn, started by `socio_sim.api.server.serve`. The
  addresses, answers, access rules and page are unchanged. FastAPI and Uvicorn
  are new required packages: run `pip install -e .` once after updating.
- The server is split into small modules under `socio_sim/api/`: request
  building, jobs, results, metadata, static files, routes and the security layer.
- A port that is already taken is explained in one line, with the option to use,
  instead of a traceback. The exit code is then 1.
- Addresses that do not exist now answer in JSON, like every other error.

### Security (2026-12-23)
- **Static files on Windows**: a web page could request
  `/static///host/share/x` and make Windows sign in to that host with the user's
  credentials. File names are now checked before the disk is touched. Earlier
  versions are affected too.
- Uploads without a stated size are refused (411).

### Fixed (2026-12-23 studio plan 1: server and checks)
- **Refused uploads sometimes looked like a dropped connection** on Windows
  instead of showing the reason. The server now takes in the rest of the upload
  before it answers.
- **Run button**: its spoken name now matches its visible text, so voice control
  finds it (WCAG 2.5.3). Newer axe-core versions made CI fail on this.
- **Installed-wheel check**: it imported the checkout instead of the installed
  wheel. It now runs isolated, and also builds the web application.
- CI and release no longer install Pillow, which has an open advisory without a
  fixed release (CVE-2026-137940). Only an optional contact sheet used it.

### Fixed (2026-12-23 studio plan 1, task 1: interface repairs)
- **A preset could block every run**: resetting to a preset sent the retired
  benchmark name `default`. The page now uses `sourced_aggregates_v1`, the
  same default as the engine.
- **Narrow windows**: the settings panel no longer overlaps the results, and
  the report header stacks instead of being squeezed.
- **Keyboard**: moving through the result tabs scrolls the focused tab into
  view.
- **Dark theme contrast**: the perspective badges and the replay seal now pass
  the automated contrast check (they measured 1.73:1 to 3.00:1).
- **Comparison table**: a missing interval reads "unavailable" instead of
  "includes 0".
- **Claim scan**: a "not" in a neighbouring sentence no longer excuses an
  unsupported claim.

### Added (2026-07-17 sprint 13: fail-closed evidence + protocol integrity — audit of main @ e7ca1f9)
- **Fail-closed source verification** (`scripts/verify_sources.py` rewrite):
  six explicit verification levels (artifact_retrieved → hash_matched →
  text_extracted → statistic_quote_matched → derivation_reproduced →
  fully_verified); missing pypdf, empty extraction, or a missing quote is
  now a FAILURE (the old script warned and exited 0); a matching hash alone
  is never statistic verification; a mutable-source hash mismatch passes
  only while every quote matches and is never fully_verified; success
  output reports exact counts per level. Derivations are now EXECUTED from
  recorded specs (mean/sd, midpoint, weighted mean, ratio, percent), never
  asserted — all 5 reproduce the committed values. New `[evidence]` extra
  (pypdf). Live run: 7/7 targets at required level, 6/7 fully verified.
- **Hardened retrieval** for the verifier: HTTPS-only; credentials-in-URL
  rejected; IDNA hostname normalization; DNS resolved pre-connect with all
  non-public destinations refused (stricter than the app's LLM policy);
  manual redirects (max 3, every hop re-validated, final URL recorded);
  identity-encoding only; Content-Length pre-check + streamed download
  under a 25 MB cap; separate connect/read timeouts; deterministic offline
  modes (`--derivations-only` for CI; `--offline DIR` for archives).
  20 new tests, all network faked.
- **Fail-closed seed-protocol acceptance**: the structural criterion no
  longer accepts a missing/non-finite failure rate; every record that ran
  must carry every structural metric with finite observed value and finite
  z; records are schema-validated; `verify_committed()` +
  `seed_protocol_eval.py --verify-committed` re-verify the committed
  artifact against hash pins (target values/tolerances, profile config,
  locked holdout order) and reproduce its summaries/verdict. The committed
  v1 verdict is untouched: recomputed accepted remains **false**.
- **Event-support accounting** (`socio_sim/validation/support.py`):
  measured on fitting/validation seeds only — appeals filed per run 3–12
  vs ~195 needed; ad impressions 119–451 vs ~3,838 needed — so both rates
  are not statistically estimable at profile scale. Every run now carries
  per-rate support records (numerator/denominator/ESS/zero-denominator/
  Wilson-95 interval/minimum-support/acceptance inclusion + rationale),
  surfaced in the web payload and Target Comparison tab as
  "insufficient event support" statuses. **Protocol v2 PREDECLARED, not
  evaluated**: acceptance on structural metrics only, sparse rates
  descriptive, new hash-pinned holdout seeds (17001–17020) disjoint from
  every v1 list. v1's committed results are not rewritten.
- **Release gate**: exact ref in the run name + step summary; offline
  evidence-derivation check and committed-artifact verification as release
  steps (fail closed); machine-readable `release_verdict.json` derived
  from the artifact (holdout accepted: false; seed-42 demonstration label;
  enterprise readiness false; ADA not claimed; tenant isolation absent;
  RLS n/a); generated release notes scanned with the claim vocabulary;
  deterministic double-build wheel hash comparison.
- **UI**: holdout-FAILED chip now names the dominant failure metrics and
  replay status; rate targets without adequate support show the
  insufficient-support status inline (never hidden in a drawer) plus full
  support records in the provenance details.

### Added (2026-07-16 sprint 12: markets, UX navigability, coherence sweep — from main @ e7ca1f9)
- **Named markets in the campaign editor** (`socio_sim/ads/markets.py`): the
  opaque "Topic 0..7" selector now shows the 8 named content markets, and a
  new advertiser-vertical selector offers 9 verticals whose base-CTR anchors
  are the ONLY auditable per-vertical measurements in the project (iPinYou
  2014 Tables 2+3, the same hash-verified artifact behind the ad_ctr target;
  applicability limits stated — 2013 China display RTB, not a forecast).
  Adopting an anchor is recorded as `sourced_vertical_anchor:<id>` in the
  per-field economics provenance; an explicit user CTR always wins.
- **Campaign editor redesign**: the misaligned header-row grid (the
  "spacing is off" defect) is replaced by per-field labeled cards that wrap
  responsively; every field carries a plain-language tooltip readable by
  both marketing and government users. Found+fixed: the wrapper labels
  initially reused the inputs' class names, breaking field lookup.
- **Settings sweep** (`scripts/settings_sweep.py` → docs/SETTINGS_SWEEP.md):
  all 76 knob cases run the engine and pass coherence checks (finite
  outputs, rates in [0,1], NaN only with a genuinely zero denominator) plus
  5 directional relations under common random numbers (ads off → 0
  impressions; 3x harmful rates never decrease exposure; etc.). The sweep
  found and fixed 2 real defects: a float `exploration_pool_size` crashed
  numpy inside the engine, and one campaign's undefined lift NaN-poisoned
  the exposure-weighted ITT mean (now excludes undefined strata; NaN only
  when NO stratum is defined). CI holds a fast subset
  (tests/test_settings_sweep.py).
- **Persona sandbox flows** (tests/test_persona_flows.py): a first-time
  marketing user (2 Business presets: configure a named-vertical campaign,
  run, read the Ads tab with its honest footnotes) and a first-time
  government analyst (EU-DSA and CN-label sandboxes: fairness table, audit
  log, transparency export, honesty chips) drive the real console
  end-to-end under Playwright.
- **Tooltips everywhere**: 34 controls that lacked hovers now explain
  themselves in one or two plain sentences (dual-audience wording).
- **POST rate limiting**: token-bucket (60/min, burst 20 → HTTP 429) on
  state-changing requests — a local DoS guard, documented in SECURITY.md
  as NOT authentication; row-level security restated as NOT APPLICABLE
  (single-user tool, no tenant rows).
- **Feed cards** show the real simulated timestamp (Day d · HH:00 from the
  event tick) and @agent handles; ad cards carry a "Sponsored" chip. No
  fabricated engagement counts — decorative numbers would be fake data.
- **Repo pruning** (286 tracked files audited): removed the orphaned
  `scripts/asset_contactsheet_review.py` (superseded by asset_qa.py's
  contact sheet) and unreferenced `docs/ASSET_MANIFEST.md`; gate-coupled
  historical records retained deliberately.
- docs/RELEASE.md exact-SHA ledger row for merge e7ca1f9 (run 29548709876).

### Added (2026-07-16 material-audit remediation, from main @ 86bb4b7)
- **Seed-generalization protocol** (`socio_sim/validation/seed_protocol.py`,
  `scripts/seed_protocol_eval.py`): 20 fitting / 20 validation / 20 LOCKED
  holdout seeds (hash-pinned), per-seed implausibility + component z-scores +
  replay verification, distribution summaries (median/mean/p5/p25/p75/p95/max,
  pass proportion with Wilson + bootstrap 95% intervals, dominant-failing-metric
  frequencies), and distributional acceptance criteria. Committed artifact:
  `socio_sim/data/seed_protocol_results_v1.json` (ships in the wheel).
  **Outcome: holdout acceptance FAILED (60% pass vs >=80% required)** — the
  profile label is downgraded to **seed-42 aggregate demonstration profile**
  everywhere (config docstring, README, KNOWN_LIMITATIONS, findings doc, web
  UI); no tolerance was widened and no parameter retuned on holdout results.
  Tests pin list disjointness, holdout immutability, target value/tolerance
  immutability, only-seed-42-good acceptance failure, artifact/label coupling,
  and live cross-session replay of protocol seeds.
- **Reproducible source verification:** every `sourced_aggregates_v1` target
  now records a `source_artifact` block (SHA-256, byte size, retrieval time,
  version-pinned URL, stability class, quote patterns mechanically re-located
  in the hashed bytes) plus `scripts/verify_sources.py` to re-verify;
  `scripts/evidence_gate.py` rejects source-verified claims lacking a
  statistic location, transformation, or hashed artifact.
- **Supply-chain pinning:** Syft pinned to v1.48.0 with published-checksum
  verification (fail closed) replacing `curl .../main/install.sh | sh`; all
  GitHub Actions pinned by full commit SHA; release `workflow_dispatch` fails
  when checkout does not resolve to the requested SHA; provenance now records
  the workflow-file hash and python/pip/setuptools/build/wheel/syft versions;
  CI tests fail any workflow that downloads executables from mutable refs or
  pipes downloads into a shell. Exact-SHA CI ledger added to docs/RELEASE.md
  (86bb4b7 -> run 29398446514).
- **Cache concurrency gap tests:** ClaudeAdapter blocked-branch adoption of a
  concurrent writer's accepted winner; byte-identical cache after a losing
  same-key update; lock sidecar holds no cache content; win32 msvcrt lock
  blocking test (documented CI gap: GitHub CI is ubuntu-only).
- **Web console honesty + fidelity:** the web "aggregate" profile now builds
  the REAL profile config (cm graph + homophily 0 — it previously built a plc
  approximation with homophily 0.15 under the profile's label); cm graph
  configurable in the form; Target Comparison tab shows the status hierarchy
  (Synthetic -> source-linked/unsupported targets -> fitting/validation/
  holdout seed group -> multi-seed holdout verdict -> "Not empirically
  validated") and a per-target provenance drawer (source, population, period,
  definition limits, transformation, tolerance origin, artifact hash, seed +
  replicates, valid/invalid uses); `/api/meta` and run payloads carry the
  seed-protocol status. A11y: fixed heading order (fairness h4->h3), export
  menu aria-expanded/Escape/focus-return, radiogroup labelling, run-phase
  aria-live, error stage role=alert.

### Added
- **Audit-4 black-box remediation:** ad auctions now enforce hard campaign
  budgets, reports render undefined metrics as `n/a` instead of literal `nan`,
  minor-ad language is jurisdiction-aware, moderation/fairness outputs include
  sufficiency denominators, calibration exports include per-target z-scores and
  the dominant metric, transparency exports carry research/legal/no-real-person
  caveats, and determinism baselines were intentionally re-locked for the budget
  behavior change.
- **Audit-3 web/corporate remediation:** realistic v2 feed/ad PNG assets plus
  split 3:2 feed covers and 2:1 ad creatives; `/api/creative` now serves
  deterministic realistic dashboard creatives for 2:1 requests. Added
  `ad_opportunity` events so campaign lift uses eligible-opportunity ITT
  denominators while paid impressions/spend remain priced-auction only. MC
  intervals are persisted into `report.md`, behavior params are validated, and
  compare includes ad/disclosure headline deltas. Determinism baselines were
  intentionally re-locked because the event stream now includes the new audit
  events.
- **Audit-3 UI/security readiness:** preset switching resets all run-affecting
  form state, trained classifier mode disables precision/recall target sliders,
  compare mode clears stale tabs, exports use header-authenticated fetches
  instead of query-token URLs, remote `/api/creative` is token-protected, and the
  history drawer has dialog/focus handling.
- **Audit-2 quant/marketing strengthening:** CUPED-adjusted lift (covariate =
  each agent's latent baseline propensity; Deng et al. 2013), a two-proportion
  lift p-value, and Benjamini-Hochberg FDR across campaigns (`lift_significant`)
  so many-campaign runs don't manufacture false "significant lift". Added
  synthetic marketing economics on the now-valid incrementality — ROAS, iROAS,
  CAC, LTV, incremental_ltv (clearly labelled synthetic). New
  `stats.benjamini_hochberg` / `stats.two_proportion_p`; surfaced in the report.
- **Tooling:** ruff lint gate (config + dev dep) and a GitHub Actions CI
  workflow (ruff + pytest); all pre-existing lint findings cleared.
- **P6 UI (partial):** preset selection now resets to documented defaults before
  applying overrides (S1, no stale carryover); a Monte Carlo Replicates control
  reaches Research mode (S4) and the run header shows preview/research provenance;
  MC intervals + transparency report surface in the Log tab; `tick_hours` is a
  divisor-of-24 select (S5); charts get role=img/aria-label; the CSS header
  comment now matches what's implemented (Q-CSS). Multi-route studio + force-graph
  + campaign editor (S3) deferred (HANDOFF.md).
- **P4 validation study (closes Q-PARAM sweep):** `validation/study.py` runs a
  first-order (Sobol-style) sensitivity sweep of headline outputs over
  BehaviorParams (LHS) and a calibration/implausibility check vs the published
  targets, rendered to `VALIDATION_REPORT.md` via `run.py --validate`. The
  generated report honestly flags out-of-tolerance targets (degree-tail,
  diurnal peak) even at I<3. Adds `KNOWN_LIMITATIONS.md`, `SOURCE_LEDGER.md`.
- **P1d BehaviorParams (Q-PARAM extract):** the engine's ~12 hardcoded
  behaviour constants (posting/share/flag probabilities, fatigue, recency
  window, exploration pool, engagement base, red-team intensities) are now a
  cited, frozen `socio_sim/behavior.py::BehaviorParams` on `RunConfig.behavior`,
  serialized in the manifest and reproduced on replay. Defaults are byte-for-
  byte behaviour-preserving (determinism guard unchanged). Sensitivity sweep
  over them lands in P4.
- **P3 policy-as-code hardening (closes Q-PACK):** every rule now carries
  `source_citation` (required) plus `legal_uncertainty`, `user_rights`,
  `transparency_category`, `human_review_required`; packs cite DSA Arts
  16/17/20/26/28/34-35, §230(c)(1)/(c)(2)/(e), CN 2025 AI-label Measures +
  Deep Synthesis Provisions, 16 CFR Part 255. EU "24h" reframed via
  `legal_uncertainty` as a modeling assumption (DSA requires "timely", not 24h).
  New `policy/transparency.py` + `Analysis.transparency`; CLI prints it, web
  returns it and exports `?fmt=transparency`. Pack versions bumped to 1.1.
- **P1e Monte Carlo modes (closes Q-MC P0):** `run_and_analyze(cfg, n_replicates=N)`.
  `N=1` = Preview (single run, within-run/analytic intervals only); `N>1` =
  Research run, attaching an `mc` bundle of Monte Carlo percentile intervals
  (provenance `mc-replicated`) for headline metrics via `run_replicates`.
  CLI `--replicates N`; web accepts `n_replicates` and returns `mc`/`mode`.
- **P2 incrementality:** organic (non-ad) conversion channel. Agents carry a
  latent `base_conversion` propensity (Personas); a daily `simulate_baseline`
  pass (dedicated `"conversion"` RNG stream) emits `organic_conversion` events
  for every agent, so holdout agents have a measurable baseline rate. New
  `socio_sim/stats.py` (Wilson, Newcombe difference CI, Beta `P(lift>0)`).
- `graph.metrics.summary` now reports `degree_tail_exponent` (Hill estimator);
  `validation.targets.compute_observed` surfaces it so the published target is
  actually compared in implausibility (was silently dropped). (P1b)
- `analytics.metrics.wilson_interval` — analytic 95% interval for proportions;
  applied to moderation precision/recall and appeal-grant rate. (P1c)
- Run report now has an **Uncertainty provenance** section stating that
  single-run intervals are within-run / analytic, NOT Monte Carlo. (P1c)
- `web.app.safe_static_path` contains `/static/` requests within STATIC_DIR. (P5a)
- Tooling/docs: `AUDIT_LOG.md` (issue ledger), `HANDOFF.md` (resume state),
  `tests/test_determinism_regression.py` (locked EU/US/CN stream-hash guard).

### Fixed
- **Distribution bug (would crash every installed/Docker run):** the benchmark
  targets JSON loaded via a repo-relative path and was not packaged, so an
  installed wheel / the Docker image would `FileNotFoundError` at `load_targets()`
  on every run. Moved `default_targets.json` inside the package
  (`socio_sim/data/benchmarks/`), fixed the loader to a package-relative path,
  added it to package-data, and a CI build step that asserts the wheel ships the
  targets JSON + 4 policy packs. Verified by loading from an extracted wheel with
  the source tree off `sys.path`. Regression test added.
- **P5b S2:** web SBM graph now sizes its blocks to the agent count (was a
  hardcoded [500,500] that crashed at any n_agents != 1000). Q-KINDS: removed
  declared-but-never-emitted `follow`/`unfollow`/`policy_gap` event kinds and
  corrected the spec (static graph in v1). Hot-loop perf + LLM token/cost
  accounting deferred (determinism constraints — see HANDOFF.md).
- **P2 (P0):** the incremental-lift / holdout metric was a tautology — holdout
  agents never converted, so `lift == exposed conversion rate`. Now
  `lift = exposed_rate - holdout_rate` over the targeted population, with a
  Newcombe difference CI and `prob_lift_positive`. Tests prove lift~0 under a
  null ad effect (CI brackets 0) and lift>0 only when the ad adds conversions.
- **Security:** directory traversal in the web static file handler. (P5a)
- **Docs:** corrected overclaims — "Monte Carlo replication is built in" and
  "every aggregate has a 95% CI" now accurately describe single-run vs
  multi-replicate provenance; `content_mode` doc lists all four backends. (P1c, Q-DOC)

### Determinism
- P1b/P1c/P5a were outside the event stream (hashes unchanged). P2 intentionally
  appends `organic_conversion` events, so the three locked baseline stream
  hashes were regenerated in the same commit (pre-P2 values in git history).
  Replay + same-seed determinism tests still pass.

### Status
- **Both P0s closed:** Q-LIFT (P2) and Q-MC (P1e). Q-HILL, Q-CI, Q-TRAV, Q-DOC done.

### Pending (see HANDOFF.md / AUDIT_LOG.md)
- P5b perf/SBM/follow-unfollow/LLM accounting · P6 multi-route studio +
  force-graph + a11y. (All P0s + the quant/policy P1s are closed.)
