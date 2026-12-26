# Source Ledger

This ledger records current source status. It does not create validation or
operational-use claims.

## Policy Packs

- EU DSA, US Section 230, CN AI-labeling/synthetic-content rules, and US FTC
  endorsement guidance are represented as research approximations in
  `socio_sim/policy/packs/*.yaml`.
- Policy packs are not legal advice and contain modelling assumptions where
  source requirements do not map cleanly to simulation events.

## Evidence Registry

- Machine-readable evidence-kind records (source metadata: title, URL,
  revision, retrieval date, license, population, limitations, valid/invalid
  uses) live in `socio_sim/data/evidence_registry.json`.
- Individual decision-facing numeric defaults live in
  `socio_sim/data/scenario_assumptions.json`: **78 entries, one per default**
  (13 BehaviorParams fields, 9 category base rates, 2 classifier operating
  points, 16 RunConfig/graph/auction defaults, 3 appeal rates, 4 profile-scale presets, 12
  persona distributions, 5 Campaign defaults, 3 demo-campaign entries, 1 web
  campaign-editor defaults entry, 2 ad-market mechanics, 8 scenario defaults), each
  with its own `path`, current `value`, `units`, and `rationale` — not one
  record standing in for a whole module. Most share the single
  `ev.scenario_assumption.default_parameters` evidence-kind record, which is
  legitimate (it describes the *kind* of source — "no external empirical
  source" — common to all of them; the per-default identity is in the
  assumption entry, not the evidence record).
- The click rate of scenario files comes from a published table: views and clicks
  of 15 US Facebook campaigns, January to September 2015 (Gordon, Zettelmeyer,
  Bhargava and Chapsky, Marketing Science 38(2), 2019, Table 1, read from the
  authors' version of 2018-04-12). Record: `ev.external_aggregate.gordon_2019`;
  counts: `socio_sim/scenario/click_rates.py`. The medians are 0.76% (all 15),
  1.05% (7 online shops) and 0.23% (5 retailers). Using them for any other
  business, platform or year is an assumption (`assumption.scenario.click_rate`).
- Scenario files rest on these assumptions **without a measured source**:
  - $8.00 per thousand ad views (`assumption.scenario.market_cpm_usd`), kept by
    the owner's decision of 2026-12-24 and named as an assumption in every result
    that uses it. No price that anyone can check was found. Marketing firms'
    averages ran from $1.25 (Metricool, 2023, worldwide) to $18.20 (Birch, October
    2026, US, quoted by Shopify); they do not share their data. The Markup's 2020
    figures ($23 to $26) are checkable but cover two presidential campaigns.
    Dollars only; other currencies must state their own price.
  - How much the price varies between views (`assumption.ads.market_price_spread`).
  - How soon a sale follows a click (`assumption.ads.sale_delay_p`).
  - The 5% purchase rate, `Campaign.base_cvr`.
  - What "low" and "high" harmful content and "slowly" and "quickly" changing
    connections mean, and the starting network (6 entries).
- `socio_sim/evidence.py::missing_numeric_default_provenance()` mechanically
  cross-checks BehaviorParams/Campaign/category_base_rates/classifier_targets
  fields against the registry and fails `validate_registry()` (wired into
  `scripts/evidence_gate.py`, a required CI step) if a new numeric default is
  added without a provenance entry. It does not (yet) cover bare module-level
  constants or inline literals outside those four structures — those are
  tracked by hand; see `AUDIT_LOG.md` R6-EVIDENCEGRAIN for the full inventory
  method and `HANDOFF.md` for what's still unmapped.
- Every decision-facing metric is expected to carry evidence metadata in JSON/web
  payloads and rendered reports.

## Sourced Aggregate Targets (default set)

- `socio_sim/data/benchmarks/sourced_aggregates_v1.json` is the DEFAULT
  target set: every value was read out of its primary source (verification
  pass 2026-07-13) and quoted in `statistic_location`.
- As of 2026-07-16 every target also carries a `source_artifact` block:
  the exact reviewed artifact's SHA-256, byte size, retrieval timestamp,
  canonical (version-pinned where possible) URL, stability class, and the
  quote patterns mechanically re-located in the hashed bytes. Artifacts are
  NOT committed (licensing); `python scripts/verify_sources.py` re-downloads
  and re-verifies hash + quotes (network-dependent, not a default CI step).
  Status ladder: `citation_identifier_verified` < `artifact_hash_recorded`
  (current) with `value_reproduced_from_artifact: true` where the quoted
  statistic was mechanically re-found.
- `scripts/evidence_gate.py` (CI) rejects any target claiming
  `value_verified_against_source` / `value_derived_from_verified_source`
  without a statistic_location, transformation statement, and hashed
  source artifact.
- Multi-seed status of the aggregate profile: see
  `socio_sim/data/seed_protocol_results_v1.json` (holdout acceptance
  FAILED — the profile label is "seed-42 aggregate demonstration profile").

## Legacy Aggregate Targets (retired)

- `socio_sim/data/benchmarks/legacy_unsupported_{default,twitter_like,facebook_like}.json`
  are the retired pre-verification target sets, kept loadable by explicit
  name only for reproducing older runs. Each carries an `evidence_id`
  pointing at `ev.unsupported.aggregate_targets_legacy`.
- Their numbers could NOT be verified against the sources they cited
  (several are contradicted by them — see docs/AGGREGATE_FIT_FINDINGS.md),
  so their evidence kind stays `unsupported`.
- Valid use: reproducing older runs; synthetic mechanism checks.
- Invalid use: empirical validation, calibration seals, backtest seals,
  operational decisions, or real-platform prediction.
- The command line enforces this: `targets_metadata_complete()` in `socio_sim/evidence.py`
  checks each target's evidence-record kind, and no comparison is printed
  whenever any loaded target is `kind=unsupported`. The studio shows none at all.

## Classifier Benchmarks

- Bundled moderation benchmark samples are used for component diagnostics of the
  benchmark algorithm, protocol, and leakage checks.
- The benchmark does not validate `synthetic_template_classifier` as a real-world
  deployable moderation model and does not validate any SocioSim run output.

## Words, Photos And Models Of The Feed

- The 208 lines and 51 photos of the posts were written and drawn for SocioSim; the request and
  seed of every photo are in `socio_sim/data/post_words.json`.
- The parts that draw are downloaded on request from the addresses in
  `socio_sim/data/picture_parts.json`, each with its license, source and SHA-256.
- The trials behind the picture feature, with every picture counted:
  `docs/superpowers/specs/evidence/2026-12-26-pictures/`.
