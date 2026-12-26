# Data Manifest And Governance

Every shipped dataset or generated asset must have source, license/provenance,
PII status, source hash where applicable, and valid-use limits recorded before it
can support a claim.

## Governance Rules

1. No individual-level platform data is bundled.
2. No scraping is used for bundled data.
3. Licenses and redistribution basis must be recorded.
4. Real platform microdata would require a formal data-use agreement or vetted
   researcher access and must not be added ad hoc.
5. Outputs may not claim more than the dataset or asset evidence metadata allows.

## Bundled Aggregate Targets

| Dataset | Path | Status | Valid Use |
|---|---|---|---|
| Default targets | `socio_sim/data/benchmarks/default_targets.json` | legacy aggregate target manifest with incomplete evidence metadata | `aggregate_fit_check` only |
| Twitter-like targets | `socio_sim/data/benchmarks/twitter_like.json` | legacy aggregate target manifest with incomplete evidence metadata | `aggregate_fit_check` only |
| Facebook-like targets | `socio_sim/data/benchmarks/facebook_like.json` | legacy aggregate target manifest with incomplete evidence metadata | `aggregate_fit_check` only |

Invalid uses for these target files: empirical validation, calibration seals,
backtest seals, operational decisions, or real-platform prediction.

## Bundled Classifier Benchmark Samples

| Dataset | Path | Status | Valid Use |
|---|---|---|---|
| Civil Comments subset | `socio_sim/data/benchmarks/moderation/civil_comments.jsonl.gz` | bundled licensed benchmark sample with PII-like text scrubbed | `component_benchmark` diagnostics |
| Spam detection subset | `socio_sim/data/benchmarks/moderation/spam_detection.jsonl.gz` | bundled licensed benchmark sample with PII-like text scrubbed | `component_benchmark` diagnostics |

These samples diagnose benchmark algorithms and protocols. They do not make any
runtime classifier mode real-deployable and do not validate SocioSim outputs.

## Words And Photos Of The Posts

| Data | Path | Source | Valid Use |
|---|---|---|---|
| 208 short lines for posts, 26 for each of the 8 topics | `socio_sim/data/post_words.json` | written for SocioSim by Claude, the AI that wrote this software; no person, brand, place or number is named | what a simulated post says on the page |
| 51 photos: 48 for the topics, 3 for the example plans | `socio_sim/web/static/photos/` | drawn with Z-Image-Turbo (Apache 2.0) on one computer by `scripts/draw_photos.py`; the request and the seed of each are in `post_words.json` | pictures beside simulated posts and ads |

The words and photos change no result: the simulation decides who sees which
topic before either is chosen. Claude looked at every photo at full size; those
with a face, readable lettering or an odd object were drawn again. The photos
show no real person, product or place. They are not evidence of how real posts
look or perform.

## Downloaded Only On Request

Nothing below comes with SocioSim. Preferences, Pictures downloads it after a person asks, from the fixed addresses and
with the checksums in `socio_sim/data/picture_parts.json`. What it is and how well it works: `docs/MODELS.md`.

| Parts | Size | Licenses |
|---|---|---|
| To draw pictures: stable-diffusion.cpp, CUDA runtime, Z-Image-Turbo, Qwen3 4B, Z-Image autoencoder, PP-OCRv6 | 7.7 GB | MIT, NVIDIA CUDA, Apache 2.0 |
| To draw scenes around a photo: FLUX.2 klein 4B, FLUX.2 image decoder | 4.6 GB | Apache 2.0 |

## Active Validation-Ladder Labels

- `synthetic_mechanism_check`
- `aggregate_fit_check`
- `external_temporal_holdout`
- `external_platform_holdout`
- `component_benchmark`
- `operational_validation`

Current bundled artifacts support only `synthetic_mechanism_check`,
`aggregate_fit_check`, and `component_benchmark` in the limited senses above.
