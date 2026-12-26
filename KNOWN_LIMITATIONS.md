# Known Limitations

This file tracks the evidence-first operating limits after the v4 remediation.

## Evidence Status

- SocioSim is a synthetic scenario simulator. Outputs are not predictions,
  empirical estimates, legal advice, compliance seals, or operational
  recommendations.
- Behaviour, personas, graph/profile defaults, policy timings, ad assumptions,
  benchmark targets, and UI presets are scenario assumptions unless a registry
  record says otherwise.
- Legacy aggregate targets have incomplete source metadata. They support only
  aggregate-fit diagnostics and synthetic mechanism checks.
- No real-deployable runtime moderation classifier is present.
  `synthetic_noise_classifier` and `synthetic_template_classifier` are the only
  public modes.

## Measurement Limits

- Single-run intervals are descriptive resampling intervals under an
  agent-independence approximation, or analytic diagnostics for a synthetic run.
- Replicate-level Monte Carlo intervals are separate from parameter, source, and
  structural uncertainty.
- Current ad lift outputs are synthetic diagnostics. The former CUPED-style
  field is now `oracle_covariate_adjusted_simulation_diagnostic`.
- ROAS, CAC, LTV, conversion value, and frequency assumptions are scenario
  inputs, not measured business returns.

## The Studio

- **A bigger budget is shown at its best.** SocioSim does not yet tire people of an ad
  over the weeks, so doubling a budget about doubles the sales. Real campaigns usually gain less.
- **Age and interests change who sees an ad, not who buys.** Everyone has the same chance to
  click and buy before they tire of the ad. A group that looks best in a run got there by
  chance, and the studio names no best group.
- **Three starting numbers are ours, without a measured source:** 5% of clicks lead to a
  sale, 1,000 views cost $8.00, and a real rate lands between the low and the high
  guess half the time. The last was tried on 15 real campaigns; see
  `docs/superpowers/specs/evidence/2026-12-25-launches/`.
- **The 50 possible launches cover two things:** the click and purchase rate, and luck in the number of
  sales. They leave out a wrong price for views, returns, season and what competitors do.
- **"Left after product and ads" is not profit.** Returns, card fees, shipping and running
  costs are not taken off yet.
- The spreadsheet is separated by commas. Where Excel expects semicolons, open it with
  Data, From Text/CSV.
- The studio's feed describes posts but shows no pictures or post text yet. The old page, at
  `/old`, still does; its pictures are patterns, not products.
- Shown times come from one computer. Yours may be faster or slower.
- Nobody who uses a screen reader has reviewed the studio. See `docs/ACCESSIBILITY.md`.

## Scenario Files

- Results follow from the entered numbers and from defaults for the rest. They
  are not forecasts. The purchase rate, market price and price spread have no
  measured source. The click rate comes from 15 large US Facebook campaigns of
  2015, whose own rates ran from 0.04% to 9.09%.
- Only the first 4 weeks of a longer campaign are simulated. The rest is assumed
  to go the same way, so ad fatigue beyond week 4 is not shown.
- The audience is a sample. A budget that buys less than one view for the
  sampled people shows no views, and the result says so.
- Rivals pay the market price of your longest campaign and advertise to your
  whole audience.
- "Wrong removals reversed on appeal" changes little unless many posts are
  removed wrongly. At the default settings, 400 people file about 5 appeals.
- The run report counts normal sales only among people a campaign is aimed at.
  With the default ages, that leaves out under-18s, about 8% of people. The
  printed normal sales are the number entered, for the whole business.
- The report compares each campaign with normal sales of its own. Two campaigns
  for the same product both count that product's normal sales, so do not add
  their figures together.
- Expected time and memory come from runs timed on one computer. The largest run
  timed was 10,000 people for 1 week (3.3 minutes, 1.2 GB); 10,000 people for 4
  weeks is worked out from it, not timed.

## Assets

- v4 assets are deterministic project-owned synthetic decorative PNGs with
  registry records, SHA-256 hashes, perceptual hashes, QA status, and alt
  templates.
- v4 visuals are not evidence, do not depict real people or brands, and are not
  human-reviewed unless a reviewer/date/scope/defect record is added.

## Aggregate Fit (measured, 2026-07-13)

- Every benchmark target VALUE was checked against its cited primary source.
  Most did not survive: the old `degree_tail_exponent` 2.5 appears nowhere in
  Barabasi & Albert 1999 (which reports 2.3 +/- 0.1); the old `clustering` 0.2
  matches no network Mislove et al. 2007 measured; a Twitter clustering value
  was attributed to a paper that reports no clustering coefficient at all; the
  ad-CTR and appeal-rate targets were off by roughly an order of magnitude and
  a factor of two respectively. Corrected values, each quoting the sentence or
  table cell it came from, are in
  `socio_sim/data/benchmarks/sourced_aggregates_v1.json`. The unverifiable sets
  are retired to `legacy_unsupported_*.json`.
- **The BASE model does not reproduce the corrected targets: I = 6.03**, far
  outside the 3-sigma history-matching cutoff (degree tail 2.90 vs 2.30+/-0.10;
  diurnal peak 17h vs 20h). Published, not tuned away. The
  `aggregate_matched_prototype` profile was history-matched to the
  source-checked targets by moving model parameters only (a
  configuration-model graph for the ~2.3 tail, triadic closure for
  clustering, a diurnal shift to the source-checked evening peak, an ad-CTR
  multiplier toward the source-checked display measurement) -- no target or
  tolerance was touched -- reaching I = 2.50 ON ITS FITTING SEED (42).
- **The seed-42 result does not generalize across seeds.** Under the locked
  seed-generalization protocol (20 fitting / 20 validation / 20 holdout
  seeds, replay-verified; `socio_sim/data/seed_protocol_results_v1.json`)
  the holdout pass rate is 60% (needs >=80%), with p95 I = 4.64 and max
  5.08, dominated by the small-count appeal-rate and ad-CTR terms. Per
  protocol no tolerance was widened; the profile's honest label is the
  **seed-42 aggregate demonstration profile**. A below-cutoff score there
  is NOT validation/calibration/prediction; it is one labelled
  configuration reproducing seven aggregates on one seed. Full write-up:
  `docs/AGGREGATE_FIT_FINDINGS.md`.
- Even a good fit would not license validation/calibration/prediction claims:
  the sources measure different populations, metric definitions (Mislove's
  clustering is directed; the simulator's is undirected) and periods. Each
  target carries its own `applicability_limits`.

## Security And Reproducibility

- The Docker base is pinned by digest and runs as a non-root user.
- SBOM generation guidance is in the Dockerfile comment; dependency audit,
  Bandit, secret scan, evidence gate, claim scan, asset QA, and wheel asset
  checks are CI gates.
- The GPU/CuPy path and optional external image/LLM backends are not validated by
  default local CI.
- The SSRF guard on `llm_base_url` checks the allow-list on every transport
  call and TCP-connects to the exact IP it checked (hostname kept for the
  Host header and TLS SNI), so there is no second DNS lookup for a
  rebinding server to exploit; redirects are refused outright (audit
  finding E-05, closed). The remaining trust boundary is the resolver at
  the moment of the check itself.
- Ad conversions whose latency crosses the end of the run are dropped while
  organic conversions have zero latency, so impressions in the final few
  ticks lose credit only in the exposed arm: lift is biased toward zero
  near the horizon (conservative, never inflating). Standard campaign-end
  censoring; audit finding F5.
- For the old page, CI runs an automated axe-core scan (`tests/test_a11y_axe.py`) that fails on
  any serious/critical violation of the machine-checkable WCAG **2.2** A+AA
  rules, on the initial and rendered views, in both themes (0 violations as of
  2026-07-13), plus scripted keyboard, skip-link, target-size, 320px-reflow and
  200%-zoom checks. Automated scanning still covers only part of WCAG, **no
  screen-reader user testing has been done, and ADA certification is NOT
  claimed** — see `docs/ACCESSIBILITY.md` for the criterion-by-criterion
  self-audit and its stated gaps.
