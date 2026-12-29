# Model and Evidence Boundaries

SocioSim is an evidence-first synthetic scenario simulator. It can test software
mechanics, deterministic replay, policy workflow logic, and synthetic scenario
comparisons. It cannot present synthetic assumptions as measured evidence.

## Classifier Modes

- `synthetic_noise_classifier`: scores are generated from configured scenario
  operating points and category base-rate assumptions.
- `synthetic_template_classifier`: a deterministic logistic-regression artifact
  is fitted during runtime on synthetic template text with category signal
  tokens.

Neither runtime mode is a real deployable classifier. Component benchmark
diagnostics from `validation/benchmark_eval.py` apply only to the benchmark
artifact produced by that command.

## Validation Ladder

The ladder defines six labels; only the three marked "exercised" are
currently produced by code (`validation/stylized.py`,
`validation/backtest.py`, `validation/benchmark_eval.py`) — the other three
are defined rungs with no supporting artifact yet:

- `synthetic_mechanism_check` (exercised)
- `aggregate_fit_check` (exercised)
- `external_temporal_holdout` (defined only)
- `external_platform_holdout` (defined only)
- `component_benchmark` (exercised)
- `operational_validation` (defined only)

Current built-in aggregate target files have incomplete metadata for external
validation claims. They may be used only as synthetic aggregate-fit diagnostics
until source version, source hash, date range, population, unit, tolerance
rationale, and disjoint train/evaluation target metadata are complete.

## Uncertainty

Within-run resampling is labeled:

`descriptive resampling interval under agent-independence approximation`

Replicate-level simulation uncertainty, parameter uncertainty, source
measurement uncertainty, and structural model uncertainty are separate and must
not be merged into one confidence claim.

## Advertising Measurement

Ad outputs are synthetic scenario diagnostics. The latent-propensity adjustment
is named `oracle_covariate_adjusted_simulation_diagnostic` because it uses a
simulated covariate unavailable in real experiments. ROAS, iROAS, CAC, LTV, CTR,
CVR, bids, conversion values, and attribution windows are scenario assumptions
unless supplied and evidenced by the user.

## Pictures

SocioSim can draw a picture of a product on the user's own computer. Nothing is included in
the installation. Preferences, Pictures downloads the parts after a person asks, each from a
fixed address and with a checksum (`socio_sim/data/picture_parts.json`).

| Model | Does | License | Size |
|---|---|---|---|
| [Z-Image-Turbo](https://huggingface.co/Tongyi-MAI/Z-Image-Turbo), 4 bit, with its autoencoder | draws a product from words | Apache 2.0 | 4.2 GB |
| [Qwen3 4B](https://huggingface.co/Qwen/Qwen3-4B), 4 bit | reads the words for both drawing models | Apache 2.0 | 2.5 GB |
| [PP-OCRv6](https://github.com/RapidAI/RapidOCR), small | looks for lettering in a drawn picture | Apache 2.0 | 0.03 GB |
| [FLUX.2 klein 4B](https://huggingface.co/black-forest-labs/FLUX.2-klein-4B), 8 bit, with its decoder. Optional | draws a new scene around the user's own photo | Apache 2.0 | 4.6 GB |

[stable-diffusion.cpp](https://github.com/leejet/stable-diffusion.cpp) (MIT) runs them, with
NVIDIA's CUDA runtime (NVIDIA's own license), 1 GB together.

**How often it gets it wrong.** One computer (Windows 11, RTX 3070 Laptop, 8 GB). The marks
were set before the first picture was drawn. Claude, the AI that wrote this software, looked at
every picture at full size. No person has counted them.

| 50 products and services | Mark | Result |
|---|---|---|
| Right subject, no flaw a customer would notice | 45 | 44, missed |
| Lettering or a brand's shape that can be seen | at most 5 | 14, missed |
| Requested words spelled correctly, 10 of the 50 | 9 | 10, met |
| Time for one picture | none | 34.3 seconds on average |

| 20 scenes around 10 real photos | Mark | Result |
|---|---|---|
| The same product, no difference a customer would notice | 17 | 17, met with nothing to spare |
| The same, if every readable letter must be right | none | 14 |

Because two marks were missed, no picture drawn on your computer appears in the feed before a person has pressed "Use
this picture". The 51 photos that come with SocioSim were drawn with the same model, and Claude looked at each one
before it went in; no person has. Every picture and the reasons: [50 products](superpowers/specs/evidence/2026-12-26-pictures/trial.md),
[20 scenes](superpowers/specs/evidence/2026-12-26-pictures/own-photos.md).

**Limits.** The lettering check misses small letters and can't notice a shape that looks like a known brand.
Apps and websites are never drawn, because drawn screens garble small text. The same request and seed gave the same
picture on this computer (a picture and a scene, each drawn twice on 2026-12-26); another graphics card may draw something else. Pictures therefore stay out of a
run's fingerprint, and they change no result.
