# SocioSim Usage

SocioSim runs synthetic scenarios under explicit assumptions. Outputs are not
estimates of real-world performance.

## The studio

```bash
python run.py --web
```

This opens SocioSim Studio in your browser, at <http://127.0.0.1:8765>. Press
Ctrl+C in the terminal to stop it. If another program uses that port, add
`--port 8766`.

### Make a plan

Start from an example, a blank plan or a saved file. A plan has four steps. Each
one asks only what you know about your business; everything else has a starting
value under **Advanced**.

| Step | You enter |
|---|---|
| Product | What you sell, its price and what one sale costs you |
| Audience | How many people could see your ads, their ages and interests |
| Advertising | The budget, how long it runs, and low, expected and high guesses for clicks and purchases |
| Review and run | Nothing new: every choice in plain words, the size of the run and how long it takes |

Your plan is saved after every change. You can stop a run, and you can close the
page while it goes on: it continues as long as SocioSim runs. If SocioSim itself is closed,
the run is lost and the plan is kept.

**Enter your own click and purchase rates if you know them.** They move the result
more than anything else. Choose the low and high guess so that you'd expect the real rate
to land between them about half the time.

### Read the results

| Page | Answers |
|---|---|
| Summary | Is it worth it? Fifty possible launches, five figures, and sliders for what you are unsure about |
| Feed | What did people see? Scroll the posts and ads, see what was removed, and replay the run day by day |
| Marketing | Who saw it, how often, and how many people would a real test need? |
| Evidence | Where does each number come from, and how much is luck? |

**Compare** puts two runs side by side. Choose them in the list of runs. If their currencies
differ, it compares sales and leaves money out.

**Save report** offers three files: a report to print or save as PDF, a spreadsheet
of every figure (comma-separated), and everything for a check, which **Open a file** can
read again.

The people are simulated. Results follow from your numbers and from the ones
SocioSim assumed, which Evidence lists. They are not a forecast.

### Your data

Plans, runs and preferences are in one file, `sociosim.db`, in the folder `SocioSim` in your user folder
(on Windows `C:\Users\you\SocioSim`), however you start SocioSim. To use another folder, set the environment
variable `SOCIOSIM_DATA`. **Preferences** shows the full path. SocioSim sends your plans, runs and pictures nowhere.
Only two things fetch something from the internet, and only when you press them: **Get today's rate** asks the
European Central Bank for exchange rates, and the downloads under **Pictures** get the parts that draw.

- **Back up:** Preferences, "Back up plans and runs". It saves one file, with your pictures in it.
- **Go back to a backup:** close SocioSim, then put the file in that folder as `sociosim.db`.
- **From an earlier version:** plans and runs used to be in `out/sociosim.db`, in the folder you started SocioSim
  from. Start it once from there: it copies them over and leaves the old file as it is. "Delete everything" does
  not delete that old file, but tells you where it is.
- **After an update:** if an update changes the file's format, SocioSim first makes a
  copy beside it, named `sociosim.db.before-studio.bak`.

### Pictures of your products

Every ad in the feed shows its product. Until you choose something else, that is the product's name, set large; the
example plans come with a photo. An app or website is shown as a phone with your own words. To choose
another picture, press **Change picture** beside a product in the plan or on any ad in the feed, a rival's too.
A picture never changes a result.

| You can | You need |
|---|---|
| Use your own photo: JPEG, PNG or WebP, up to 40 megapixels | Nothing else |
| Draw a picture of the product | Windows, an NVIDIA card with 8 GB of memory, and a download of 7.7 GB |
| Draw a new scene around your own photo | The same, and another 4.6 GB |

**Preferences, Pictures** starts the downloads. You can stop one and carry on later, or remove the parts again; your
pictures stay. A picture takes about half a minute on a laptop with an RTX 3070. If you start a run, the drawing makes
way for it and is taken up again afterwards.

**Look closely before you press "Use this picture".** In a count of 50 drawn pictures, 6 showed something wrong and 14
had lettering that nobody had asked for, mostly small. In a new scene around your photo, small print changes.
SocioSim checks for lettering, but it can miss some, and it can't notice a shape that looks like a known brand.

Your photo is stored without the place and time your phone may have written into it. It stays in `sociosim.db`, with
your plans. Once you have deleted every plan and run that uses it, SocioSim deletes its copy too, a minute later at the
earliest. Your own file is never touched.

### Change the interface

The interface is written in React and TypeScript, in `frontend/`. The built page is committed
to `socio_sim/web/static/app/`, so only people who change it need Node (22.18 or later).

```bash
cd frontend
npm ci
npm run dev        # with `python run.py --web --no-open` running beside it
npm test
npm run build      # writes socio_sim/web/static/app; commit it with the source
```

After a change to the server's data models, run `python scripts/build_types.py`. It writes
`frontend/src/api.gen.ts`. Never edit that file by hand.

## Command line

```bash
python run.py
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
| `--web` | Start the studio in your browser instead of a command-line run |
| `--port` | The studio's port (default 8765) |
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

Notes on the command line's output honesty gates:

- Observed-vs-target comparison tables are suppressed while the bundled
  targets' evidence records are `unsupported`
  (`socio_sim.evidence.targets_metadata_complete`).
- Replicate intervals are labeled "95%" only at 20+ replicates; below that
  the CLI prints "percentile range over N=<n> replicates".

## Evidence

Machine-readable evidence records live in:

- `socio_sim/data/evidence_registry.json`
- `socio_sim/data/scenario_assumptions.json`

Every metric exported by the web/API/report payload carries provenance metadata
with valid and invalid uses.

## Verification

Use:

```bash
python -m ruff check socio_sim tests run.py
python -m playwright install --with-deps chromium   # once: the studio is tested in a browser
python -m pytest -q --cov=socio_sim --cov-report=term-missing --cov-fail-under=85
python scripts/evidence_gate.py
python scripts/claim_scan.py
python scripts/secret_scan.py
python scripts/numeric_provenance_scan.py
```

CI additionally runs `scripts/license_inventory.py`, `bandit`, `pip-audit`,
and a wheel build + packaged-data assertion (see
`.github/workflows/ci.yml`).
