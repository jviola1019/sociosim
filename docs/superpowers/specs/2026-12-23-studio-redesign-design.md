# SocioSim Studio redesign: design

Status: **approved by the owner on 2026-12-23, checked and corrected on 2026-12-24**
(section 16 lists every correction). Phases 0 to 2 are built and merged. Phases 3
to 7 are not.
Date: 2026-12-23. Baseline commit: `da45646` plus uncommitted UI fixes.

A clickable mockup of the finished product is in
[mockups/2026-12-24-studio](mockups/2026-12-24-studio/README.md).

## 1. Intent

Turn SocioSim from a simulation console into a planning studio. A marketing,
finance or quantitative user describes a product and an audience in plain
language, runs a simulation, and gets a realistic feed, marketing results and a
linked set of financial statements.

Users know their own field and have a little knowledge of the others. They are
not simulation experts. Expert detail belongs in the results, not in the setup.

**Goals**

- A first-time user completes a run without opening an advanced setting.
- Every product and service in the feed has its own picture, generated offline.
- The audience grows or shrinks in response to advertising and sales.
- Financial statements balance, and every line can be traced to its source.
- The codebase is easy for a new developer to understand and change.

**Non-goals:** multi-user accounts, cloud hosting, connecting to live ad
platforms, tax or legal advice.

**This fails, even if it works, when** it shows a precise-looking number nobody
can trace, presents an assumption as a measurement, or shows an output no
reader would act on.

## 2. What existed on 2026-12-23, before any work

Since then, phases 0 and 1 fixed the lint errors and split the server file. Phase 2
fixed ad pricing, ties and organic sales for scenario files. The web page still
shows the rest as described here.

| Area | Finding | Evidence |
|---|---|---|
| Lint | 9 errors in the uncommitted tests; CI runs this check | `ruff check` |
| Settings | 69 controls in six technical tabs; 2 inputs cut off by 24px | browser measurement at 1440px and 1280px |
| Settings | Several do nothing, or not what they say: ad spacing, a lone advertiser's bid, the text classifier, hours per step | 503-run audit, [control catalogue](2026-12-23-control-catalogue.md) |
| Results | 11 tabs; Audit and Log sit off-screen at 1440px | browser measurement |
| Feed | 9 of 9 preview posts are harmful, against a 3.4% harmful exposure rate | `_sample_feed` in `web/app.py` sorts harmful posts first |
| Images | Every card shows bundled abstract art, including text posts | `pickAsset` in `app.js` |
| Products | No product name, description, price or picture; ad text is fixed | `make_creative` in `ads/campaigns.py` |
| Ad economics | Default Quick run: $40 spent, 0 clicks, $0 revenue, cost per thousand views $122 to $1,052 | `run_and_analyze`, seed 42 |
| Ad economics | One realistic campaign, $129 product, seeds 1 to 6: $39 to $44 spent, 3 to 6 ad sales each | same, one campaign |
| Ad auction | Equal bids are settled by campaign ID: one campaign got 8,360 views, its twin 800 | same, two identical campaigns |
| Organic sales | About 250 to 310 purchases a week per 1,000 people with no ad involved | same |
| Audience | Fixed. Ad results never change who joins, leaves or buys again | `Simulation.run` in `engine.py` |
| Moderation | Classifier recall is set to 0.85 but the run reports 0.24, unexplained on screen | Quick run, EU preset |
| Formatting | Raw JSON targeting; ranges print as `-0.14--0.07` | Ads and Overview tabs |
| Structure | One 1,173-line server file, one 1,072-line script, one database table | `web/app.py`, `static/app.js`, `web/store.py` |

## 3. Decisions and approaches

| Question | Options considered | Chosen by owner | Trade-off accepted |
|---|---|---|---|
| Settings | Guided steps; role views; tidy six tabs | **Guided steps** | Experts need one more click |
| Images | Upload and layout; paid service; local model | **Local text-to-image**, photo optional | Needs a capable GPU; slower first run |
| Scale | Real audience; user rates; no scaling | **Real audience that grows and declines** | Needs a new growth model |
| Business types | Physical; subscription; digital or service | **All three** | Three sets of inputs and lines |
| Architecture | Split same stack; FastAPI + React; document only | **FastAPI + React** | Build step, new dependencies, security re-check |

**How to replace the interface.** Two ways were considered: rewrite everything
at once, or move the server first and the interface second. This design uses the
second. The 69 existing web and security tests describe the server's behaviour,
so they can catch regressions while the interface stays unchanged.

## 4. Architecture

```mermaid
flowchart LR
  subgraph Browser
    UI["React + TypeScript<br/>setup, feed, results, finance"]
  end
  subgraph Server["FastAPI (127.0.0.1)"]
    SEC["Security checks<br/>host, origin, token, rate, size"]
    API["Routers<br/>products, runs, images, finance"]
    JOBS["Job runner"]
  end
  subgraph Core["Python core, no web code"]
    ENG["Simulation engine<br/>(existing)"]
    GROW["growth: audience over time"]
    FIN["finance: linked statements"]
    IMG["imagery: prompt, generate, check"]
  end
  DB[("SQLite")]
  FILES[("Image files<br/>named by hash")]
  GPU["Local image model<br/>separate process"]
  UI --> SEC --> API --> JOBS
  JOBS --> ENG --> GROW --> FIN
  JOBS --> IMG --> GPU
  API --> DB
  JOBS --> DB
  IMG --> FILES
```

**Rules that keep it maintainable**

1. The core never imports web code. `growth` and `finance` are pure functions:
   inputs in, tables out, no files and no clock.
2. The engine's event stream and locked baselines do not change when no product
   is set. Growth, finance and images run after the engine, outside the hash.
3. The server's data models are the single definition of the API. TypeScript
   types are generated from them, never typed by hand.
4. The built interface ships inside the Python package, so users still install
   one thing and do not need Node.

| New location | Holds |
|---|---|
| `socio_sim/api/` | App factory, security checks, one router per resource, data models |
| `socio_sim/storage/` | Database schema, migrations, queries |
| `socio_sim/growth/` | Audience model |
| `socio_sim/finance/` | Statements, unit economics, scenarios |
| `socio_sim/imagery/` | Prompt builder, local model runner, quality check |
| `frontend/` | React source and its tests |

The studio is the home page since phase 3. The old page moved to `/old` and gets no
new features. It is deleted with its routes when the picture feed of phase 4 works, as the
owner decided on 2026-12-25. Section 17 lists what else differs from this section.

### Data model

```mermaid
erDiagram
  SCENARIO ||--o{ PRODUCT : sells
  PRODUCT ||--o{ CAMPAIGN : "is promoted by"
  PRODUCT ||--o{ IMAGE_ASSET : "is shown in"
  SCENARIO ||--o{ CAMPAIGN : contains
  SCENARIO ||--|| BUSINESS_INPUTS : "is funded by"
  SCENARIO ||--o{ RUN : "is executed as"
  RUN ||--o{ RUN_METRIC : reports
  RUN ||--o{ FEED_ITEM : samples
  RUN ||--o{ AUDIENCE_PERIOD : projects
  RUN ||--o{ STATEMENT_LINE : produces
  RUN ||--|| RUN_ARTIFACT : archives
  IMAGE_ASSET |o--o{ FEED_ITEM : illustrates
  CAMPAIGN |o--o{ FEED_ITEM : places

  PRODUCT {
    text id PK
    text scenario_id FK
    text name
    text kind "physical, subscription, digital_service"
    text description
    integer price_minor
    integer unit_cost_minor
    integer normal_weekly_units
    text economics_json "returns, fees, shipping, cancellations"
  }
  SCENARIO {
    text id PK
    text name
    text goal "sales, sign_ups, awareness"
    text currency "ISO 4217 code"
    integer audience_size
    text config_json
    text config_hash
  }
  BUSINESS_INPUTS {
    text scenario_id PK
    integer opening_cash_minor
    integer startup_costs_minor
    integer monthly_overhead_minor
    integer opening_inventory_units
    integer loan_minor
    real loan_rate
    integer loan_months
    integer customer_pay_days
    integer supplier_pay_days
    real tax_rate
    text season_json "12 monthly multipliers"
  }
  CAMPAIGN {
    text id PK
    text scenario_id FK
    text product_id FK
    integer budget_minor
    text budget_kind "total, per_day"
    integer cost_per_thousand_minor
    integer start_week
    integer weeks
    text headline
    text body
  }
  RUN {
    text id PK
    text scenario_id FK
    integer seed
    text stream_hash
    text status
  }
  RUN_METRIC {
    text run_id FK
    text name
    real value
    real low
    real high
    text provenance
  }
  AUDIENCE_PERIOD {
    text run_id FK
    integer month
    text state
    real people
    real low
    real high
  }
  STATEMENT_LINE {
    text run_id FK
    text statement
    text period
    text line
    integer amount_minor
    text source "simulated, entered, calculated"
  }
  FEED_ITEM {
    text id PK
    text run_id FK
    text image_id FK
    text campaign_id FK
    text kind
  }
  IMAGE_ASSET {
    text id PK "hash of prompt, model, seed, size"
    text product_id FK
    text prompt
    text status
  }
  RUN_ARTIFACT {
    text run_id PK
    blob payload_gz
  }
  PREFERENCE {
    text name PK
    text value_json
  }
  EXCHANGE_RATE {
    text base PK
    text quote PK
    text as_of PK
    text rate
    text source "typed, ECB"
  }
```

Money is stored as whole minor units (`_minor`) beside the scenario's currency
code: cents for dollars, whole yen for yen. Preferences and exchange rates have
no link to a run, because they only change how results are displayed. Products
belong to a scenario, so duplicating a scenario copies them and every run stays
self-contained.

**Changed on 2026-12-24, approved by the owner:** `SCENARIO`, `PRODUCT`, `CAMPAIGN` and
`BUSINESS_INPUTS` are one row holding the scenario file as JSON (section 16).

Existing saved runs are migrated, not dropped:
the old payload moves to `RUN_ARTIFACT` and stays readable. The migration backs
up the database file first.

## 5. Guided setup

Each step asks only what a non-expert can answer. Everything else sits under a
collapsed **Advanced** section with a working default. The full list, with the
measured effect and decision for each control, is in the
[control catalogue](2026-12-23-control-catalogue.md).

| Step | Shown | Under Advanced |
|---|---|---|
| **1 Product** | Goal; name; type; description; price and currency; cost per sale; normal weekly sales; photo (optional) | Returns, payment fee, shipping, stock, cancellations or repeat purchases (only those that fit the type) |
| **2 Audience** | Where they are (US, EU, China); how many people; ages; interests | How connected they are, joining and leaving, platform rules and moderation, harmful-content level, feed order |
| **3 Advertising** | Budget, total or per day; start month and length; headline, text and button; "worth it if" | Market price for views, highest price you'd pay, click and purchase rates, share held back for comparison, daily limit per person, ad disclosure, rivals |
| **4 Money** (can be skipped) | Cash now; start-up costs; monthly running costs | Payment timing, loan, tax rate, busy season, market growth |
| **5 Review and run** | Every choice in plain words, each with an Edit link; run size with estimated time; name | Random seed, repeat check, text generator, comparison targets |

**Until phase 6** setup has four steps, without Money, and the results have four tabs,
without Financials (section 16).

Skipping step 4 still gives marketing results and contribution per sale. The
Financials tab then lists exactly what to enter to get the full statements.

Starting points (today's presets) appear above step 1. Setup is saved as a draft
after every change. A run can be stopped. Any past run can be opened with **Edit
and run again**.

**Preferences, including currency, live outside setup** behind a gear button in
the header, because they change how results look and never what they are.
Catalogue section 4 covers them.

```text
+----------------------------------------------------------------+
| SocioSim   Trail Runner launch v   Saved      History   [gear] |
| 1 Product -- 2 Audience -- 3 Advertising -- 4 Money -- 5 Review|
+--------------------------------+-------------------------------+
| What are you selling?          |  LIVE PREVIEW                 |
| Goal   (Sell more)(Sign-ups).. |  +-------------------------+  |
| Name   [Trail Runner 2      ]  |  | Trail Co   Sponsored    |  |
| Type   (Physical)(Sub)(Digital)|  | Grip for wet rock.      |  |
| Describe [Light trail shoe  ]  |  | [ generated picture ]   |  |
| Price  [USD v][129.00       ]  |  | Trail Runner 2  $129.00 |  |
| Cost per sale [54.00        ]  |  |              [Shop now] |  |
| Normal weekly sales [40     ]  |  +-------------------------+  |
| > Advanced: returns, fees, ... |  AI-generated image           |
|               [Next: Audience] |  You keep $75.00 per sale     |
+--------------------------------+-------------------------------+
```

## 6. Results

> **Since 2026-12-25** the [new look](2026-12-25-new-look-design.md) decides what Summary, Feed, Marketing, Evidence,
> Compare and the runs list show. The table below stays true for what each tab answers.

Eleven tabs become five.

| Tab | Answers | Contains |
|---|---|---|
| **Summary** | Did it work? | Plain-language verdict, five headline numbers with ranges, main risks |
| **Feed** | What did people see? | Representative feed, filters, ad performance per card |
| **Marketing** | Did the ads cause sales? | Lift against the holdout, reach, frequency, cost per customer, ads shown beside harmful posts, audience over time, Plan a test, Compare a change |
| **Financials** | Is this a viable business? | Section 9 |
| **Evidence** | Can I trust this run? | Assumptions, charts, network, cascades, fairness, target comparison, audit log, replay check |

**Run sizes,** timed on the owner's computer for a four-week campaign:

| Choice | Simulated people | Time | Memory | Repeated to prove it gives the same result |
|---|---|---|---|---|
| Quick look | 300 | about 1 minute | 0.3 GB | Yes |
| Standard | 1,000 | about 2 minutes | 0.8 GB | Yes |
| Thorough | 3,000 | about 3 minutes | 1.5 GB | No |

Each number shows a range, a unit and a source tag. Too little data shows "Not
enough data", with what would fix it, instead of 0.000 or a dash. Where a
setting and its result share a name, as with recall, the screen explains why
they differ.

## 7. Feed

> **Since 2026-12-25** the [new look](2026-12-25-new-look-design.md) decides the Feed page of plan 3: a replay by day and
> three visits, without post wording. This section describes the feed of plan 4.
> The owner moved plan 4 ahead of 3b the same day, and the old page stays until this feed works.
> **Since 2026-12-26** section 18 changes some points below.

- **Representative by default.** Posts are sampled in proportion to what
  simulated people actually saw. "Show moderated posts" is a filter.
- **Every product and service gets its own picture,** including rivals. If one
  cannot be generated, the card shows a typeset product name and says so. It
  never falls back to unrelated abstract art.
- **Text posts are text posts.** Only posts simulated as image or video get one.
- **Card types:** product ad, subscription ad, service or app ad, multi-item
  card, photo post, text post, shared post.
- **Real counts only.** The engine already records likes and shares, so cards
  can show those. No invented engagement.
- **Ad copy limits** follow Meta's published feed guidance: 4:5 picture, about
  125 characters of text, 40-character headline.
- Post text comes from richer templates by default, or the local language model
  the project already supports.

## 8. Offline images

> **Since 2026-12-26** section 18 changes some points below.

**How it works:** product details become a prompt; a local model draws the
scene; prices, names and buttons are typeset in the page as real text; a local
vision model checks the picture; the file is saved under a hash of its inputs
and reused.

Typesetting matters: image models misspell words, and real text is also
readable by screen readers.

| Concern | Decision |
|---|---|
| Runner | `stable-diffusion.cpp` (MIT) as a separate process. Ollama lists image generation as macOS-only |
| Model | **Z-Image-Turbo** draws from text. **FLUX.2 klein 4B** is a second, optional download, used only when the user adds a product photo. Both Apache 2.0. Downloads: 6.7 GB for the first and 4.6 GB more for the second, plus the vision model below. Reasons in section 8.1 |
| Timing | Pictures are drawn one at a time, never while a simulation is running, because both need memory. Each shows progress and can be stopped |
| Install | Optional and explicit, with size shown and checksums checked. The simulator works without it |
| Repeatability | The saved file is the record. Different GPUs may draw different pixels, so images stay outside the run hash |
| App and website pictures | The screen is typeset by the product and placed into the scene. The model garbled small interface text in the test |
| Quality check | A local vision model reads the lettering back and the product compares it with the words requested. Planned model: Qwen3-VL 4B (Apache 2.0), still to be tested. Up to three attempts, then the typeset card. The user can always choose "Use this picture", "Try again" or "Use typeset card" |
| Licences | Every model must allow commercial use according to its publisher, not only the download site. A release check lists each model and its licence |
| Safety | No real people, and no brands other than the user's. Every picture is labelled AI-generated |
| Uploads | Type and size limits, decoded and re-encoded, location data stripped |
| CI | No GPU there. Tests use a small stand-in generator; quality is checked on a GPU machine |

### 8.1 Model test

Run on 2026-12-23 on the owner's PC (RTX 3070 Laptop, 8 GB). The same five
prompts went to both models at 1024 by 1024 pixels, with one seed each.

| | Z-Image-Turbo | FLUX.2 klein 4B |
|---|---|---|
| Pictures drawn | 5 of 5 | 5 of 5 |
| Average time | 40 seconds (36 to 46) | 32 seconds (26 to 42) |
| Requested words spelled correctly | 4 of 4 | 2 of 4: "WEEEKLY BOX" and "BIKE REPAR" |
| Unrequested marks | Garbled lettering on the shoe and in small app text | The same |
| New scene from a product photo | Not tested | Shoe design closely kept, 36 seconds |
| Same settings, same picture | Not tested | Identical file, one test on one PC |

**Reading the words back.** The vision model already on the PC (`qwen2.5vl:3b`) judged all eight worded pictures
correctly: it passed the six good ones and caught both misspellings. It took
about 2 seconds a picture once warm. Its first use took several minutes, so the
product needs a visible "getting ready" step. It also noticed stray marks on
both shoes, but missed the tiny garbled text on one app screen.

That model proves the method but **cannot ship**. Its publisher allows
non-commercial use only, although the Ollama copy shows Apache 2.0. Phase 4 must
repeat this check with Qwen3-VL 4B before relying on it.

**What this decides**

- Z-Image-Turbo is the default because it spelled every requested word.
- FLUX.2 klein is worth its download only for users with a product photo.
- App and website screens are typeset by the product, never drawn.

**What this does not show.** Five prompts and one seed are a small sample. People,
other graphics cards, and placing a typeset screen into a drawn scene were not
tested. FLUX.2 klein also failed once when another heavy job had left about
100 MB of memory free. Phase 4 repeats the test with at least 50 prompts across
all three business types and publishes the pass rate.

## 9. Audience growth and financials

### 9.1 Audience model

The existing engine covers days to weeks, hour by hour. A business plan needs
months to years. So the engine **measures** response (reach, frequency, clicks,
purchases, shares) and a monthly model **projects** from it.

Each month, people move between five states: **unreached, aware, customer,
lapsed, left**. For real audience size `M` and `n` simulated people, each
simulated person stands for `M / n` real ones.

| Movement | Driver |
|---|---|
| Unreached to aware | Advertising with carryover and diminishing returns, plus word of mouth from current customers. The engine does not show diminishing returns itself (section 16), so this model has to add them |
| Aware to customer | Purchase rate from the run, or entered |
| Customer to lapsed | Monthly cancellation, or no repeat purchase |
| Lapsed to customer | Win-back rate |
| Any to left | Ad fatigue above the frequency cap, plus normal turnover |
| New to unreached | Market growth, entered; 0 by default |

Good advertising lifts awareness and customers, which feeds word of mouth. Poor
or excessive advertising raises fatigue and exits. The audience can grow,
flatten or shrink.

**Sales are summed from known chances, not counted from coin flips.** In a test
the averages agreed within chance, with about 11 times less run-to-run noise (catalogue
section 7). It removes noise the simulator adds itself, and nothing else. So
ranges come from three honest sources: the user's low and high guesses for the
inputs that matter most, differences between simulated groups of people, and the
luck a business of that real size would face.

**Published reference points** (starting values and sanity limits, not facts
about the user's product):

| Quantity | Reference | Source |
|---|---|---|
| Spontaneous adoption `p` | 0.03 average | Sultan, Farley and Lehmann 1990, 213 applications, as quoted by Stremersch and Van den Bulte 2004 |
| Word-of-mouth adoption `q` | 0.38 average | same |
| Short-term ad elasticity | 0.12; later work reports 0.09 | Sethuraman, Tellis and Briesch 2011; Henningsen 2011 |
| Long-term ad elasticity | 0.24 | Sethuraman, Tellis and Briesch 2011 |
| Ad carryover | 0 to 0.8 per period | Robyn documentation |

**Ad pricing fix, needed first.** Bids are labelled per impression with a
default of 2, which is a $2,000 cost per thousand views, yet a lone advertiser
always pays the $5 floor. The studio asks for a market price per thousand views
and the most the user would pay. Each view then has a market price that varies
around that level, so paying more wins more views. Ties are settled by seeded
chance, and the budget is spread across the campaign. The hidden daily purchase
habit becomes a visible "normal weekly sales" input.

### 9.2 Financial statements

Monthly for year 1, then yearly to year 5, following US Small Business
Administration guidance for business plans.

| Statement | Lines |
|---|---|
| **Income statement** | Sales, returns, net revenue, product or service cost, gross profit, delivery and payment fees, contribution before ads, advertising, contribution after ads, overhead, interest, tax, net profit |
| **Balance sheet** | Cash, money owed by customers, inventory; money owed to suppliers, prepaid subscriptions, loan; owner funding, retained earnings |
| **Cash flow** | Operating, investing, financing, closing cash |
| **Viability** | Break-even point, months of cash left, cost per added customer, customer lifetime value, payback time |
| **Scenarios** | Low, expected and high case; the five inputs that move profit most |

| Business type | Adds | Leaves out |
|---|---|---|
| Physical | Inventory, shipping, returns | Prepaid subscriptions |
| Subscription | Prepaid subscriptions, cancellations, recurring revenue | Inventory |
| Digital or service | Delivery cost per sale | Inventory, shipping |

**A line appears only if it has an input or a value.** A business with no loan
never sees loan or interest rows.

**Accounting treatment** (US GAAP-informed management projections, not audited
statements): advertising is an expense when it runs, not an asset (ASC 720-35);
inventory is held at the lower of cost or net realizable value (ASC 330);
subscription revenue is recognized as it is delivered; ad spend is deducted
after delivery costs when reporting contribution.

**Two views of sales.** "All sales" drives the statements. "Sales caused by
ads", measured against the holdout group, drives advertising return and cost per
customer. Reporting the first as the second would overstate advertising.

## 10. How we will test the models

The product makes no claim that a model matches reality unless the relevant test
below passes. Failed tests are published too, as the project already does.

| Level | Test | Pass condition |
|---|---|---|
| Arithmetic | Assets equal liabilities plus equity; cash reconciles; no people lost | Exact, every month, across randomized inputs |
| Behaviour | No ads means organic sales only; more spend has diminishing returns; higher cancellation never adds customers | Holds across randomized inputs |
| Controls | Moving a run control from low to high, under the conditions its help text states, changes a result the user sees | Every run control; a failure blocks release |
| Currency | The same business entered in dollars, yen and dinars gives the same decisions; changing any preference leaves the result fingerprint identical | Exact, apart from rounding to each currency's smallest unit |
| Summed sales | Summed chances agree with counted sales over many runs | Difference within chance |
| Recovery | Generate data from known values, then estimate them | True value inside the stated range at the stated rate |
| Plausibility | Implied ad elasticity against the published figures above | Reported; warning when outside |
| History | Fit early quarters of public companies' disclosed customer counts, then predict later quarters | Beats a simple "same growth as last year" forecast; threshold fixed before looking |

The history test uses public SEC filings from one physical retailer, one
subscription business and one digital service, including at least one that
declined. The companies, periods and threshold are written down and committed
**before** any result is computed. It tests the growth model's shape. It cannot
show that a forecast for a new product is right, and the product will say so.

## 11. Accessibility and motion

**Target:** WCAG 2.2 AA, checked by automated scan and scripted keyboard tests
on every screen in both themes. No ADA certification is claimed: that needs
testing by people who use assistive technology, which has not been done.

> **Since 2026-12-25** the [new look](2026-12-25-new-look-design.md) decides motion on the result pages and all colors.

**Motion** follows Emil Kowalski's published design-engineering skill:

| Rule | Applied here |
|---|---|
| Every animation has a purpose | Remove the decorative orbit on the start screen |
| Never animate keyboard actions | Step and tab changes by keyboard are instant |
| Under 300ms, strong ease-out | Menus 150 to 250ms; drawers up to 500ms |
| Only move and fade | Transform and opacity; no layout animation |
| Buttons respond to a press | Scale to 0.97 over 160ms |
| Respect reduced motion | Fades only |

**Visual direction:** calm and precise, with depth from light and spacing rather
than glow. Tabular figures for money, dark and light themes.
Mockups come first for approval, before interface code.

## 12. Documentation deliverables

| File | Reader | Content |
|---|---|---|
| `README.md` | Anyone | What it is, screenshots, install, first run, limits |
| `docs/ARCHITECTURE.md` | Developers | Diagrams, data model, run lifecycle, design rules |
| `docs/DEVELOPER_FAQ.md` | Developers | Setup, "where do I change X", testing, common failures |
| `docs/MODELS.md` | Analysts | Equations, inputs, sources, limits, in business language |
| `docs/FINANCIALS.md` | Finance | Every line: definition, formula, source |

## 13. Delivery order

Each phase ends with the full test suite, lint and the project's checks passing,
then a commit and an updated handoff note.

| Phase | Outcome | Done when |
|---|---|---|
| 0 | Existing fixes committed on a branch | Lint clean, all tests pass |
| 1 | FastAPI server, same behaviour | The 69 web and security tests pass against it |
| 2 | Production fixes: ad pricing, ties, pacing, summed sales, normal weekly sales, dead controls | "No dead controls" test passes; locked baselines unchanged when the new inputs are absent |
| 3 | React interface: guided setup, results, preferences, currency, stop, drafts, edit and run again | A first-time path needs no advanced setting; accessibility and currency checks pass; old interface deleted |
| 4 | Products, images, feed | Every product card has a checked picture or a labelled typeset card |
| 5 | Audience growth | Behaviour and recovery tests pass; history test published either way |
| 6 | Financial statements | Arithmetic tests pass for all three business types |
| 7 | Documentation | A new developer can install, run and find their way from the docs alone |

## 14. Risks

| Risk | Response |
|---|---|
| Image model too slow, or misspells words, on 8 GB of video memory | Tested before approval (section 8.1); lettering is read back; typeset cards always work |
| Computer runs out of memory while drawing | Free memory is checked first; drawing waits until no simulation is running |
| Rewrite drops a security control | Each control in `SECURITY.md` keeps its test, run against the new server |
| Users read projections as promises | Ranges, source tags and a plain-language limits note on every financial view |
| History test fails | Publish it, keep the model labelled as a scenario tool |
| Growing scope | Phases ship separately, and each is useful alone |

## 15. Calls made by the author, open to correction

1. Five steps, not four: advertising and money each get their own, and money can
   be skipped.
2. A monthly model projects the business; the hourly engine is not run for years.
3. SQLite through Python's standard library, with no database framework.
4. US GAAP conventions in any currency. One currency per scenario, plus an
   optional display conversion at a dated rate.
5. Tax is one entered rate. Leaving it blank removes the line.
6. The image models are optional downloads, never bundled. Z-Image-Turbo is the
   default; FLUX.2 klein is added only for product photos.
7. Exchange rates are typed in or fetched on request, never automatically.
8. Fifteen of the 69 settings and two of the 11 campaign fields are retired. They
   still load from old saved runs.

## 16. Corrections made on 2026-12-24

Every figure, link and count in this design and the control catalogue was checked
again before the mockups were drawn.

### Facts corrected

| Was | Now | Why |
|---|---|---|
| Holiday sales 1.16 times the adjusted figure | 1.14 | Census, fourth quarter of 2025: $365.4 billion over $320.0 billion. Every fourth quarter from 2021 gives 1.14 or 1.15 |
| 3.27% of subscribers cancel each month (Recurly 2021) | No default | The page is gone. Its [replacement](https://recurly.com/research/churn-rate-benchmarks/) gives 3.60% overall and 4.25% for online shops, but not whether that is per month or per year |
| 25 controls kept, 8 redesigned, 4 moved, 12 retired | 26, 7, 1 and 15 | The first two were miscounted. Three "file only" controls were retired while planning phase 2 |
| Return rates are 15.8% and 19.3% | Same, with a caution | They are estimates by large US retailers about their own sales |

The other checked references stand: Stripe's 2.9% + $0.30, the ad elasticities of
0.12, 0.24 and 0.09, Meta's limits for pictures and text, and the 29 currencies of
the European Central Bank.

### Found while measuring

| Finding | Evidence | What it changes |
|---|---|---|
| **The engine shows no diminishing returns** | Doubling the budget of the trail shoe example from $5,000 to $10,000 raised ad sales by 113%. Tiredness fades by 5% an hour, so it never builds up over a campaign | Results for bigger budgets are a best case, and the screen has to say so until phase 5 |
| **Click and purchase rates scale ad sales exactly** | Halving either rate halves ad sales | Low and high guesses and the "what if" sliders need no extra run |
| **Runs of 300 people differ by up to 8%** | Eight runs of one plan, changing only the seed: $5.05 to $5.47 back per dollar | Compare must call a gap this small "about the same" |
| **`config_hash` cannot tell campaigns apart** | Three plans with other budgets and ages share one hash. Campaigns are recorded separately | A scenario needs a hash of its own file |
| **85% flagged and 31% removed can both be true** | Of 226 harmful posts, 178 were flagged, 61 were removed at once and reviewers removed 9 more. First written as 27%, because the engine's own figure leaves reviewers out | Evidence shows these steps one by one |
| **The 5% purchase rate has no source** | None found that fits a new product | It stays marked as our assumption, and the Summary says so first |

### Changes the owner approved on 2026-12-24

1. **Store a scenario as one file, not four tables.** Section 4 splits it into
   `SCENARIO`, `PRODUCT`, `CAMPAIGN` and `BUSINESS_INPUTS`. Phase 2 since gave every
   control one typed definition and a versioned file. Four tables would define each
   control a second time and need a database change for every new control.
   Instead: one `SCENARIO` row with the file as JSON, its version and hash, plus
   name, draft state and times for the Runs list. Run results keep their own tables.
2. **Money and Financials arrive together in phase 6.** Until then setup has four
   steps and results four tabs, so no screen asks for a number that nothing uses.
3. **Phase 3 needs a simple feed.** It deletes the old interface, while the full feed
   arrives in phase 4. So phase 3 shows posts in proportion to what people saw, with
   typeset cards and no pictures.

### Added on 2026-12-24

The owner asked for segmentation, positioning and more traits per person. They have
their own design:
[people, segments and positioning](2026-12-24-people-segments-positioning-design.md).
It adds "Who to target" and "Positioning" to Marketing and one line to the Summary.
The five tabs stay.

## 17. As built in phase 3, 2026-12-25

| This design says | Built | Why |
|---|---|---|
| A table for each of scenario, product, campaign, metric, statement and feed item | Two tables: `plans` (a draft or finished plan as one file) and `runs` (the plan as it was run, its results as one document, and the figures the list shows), plus `preferences` | Section 16, point 1. The result pages read one document, so splitting it would add work and no answer. Phase 5 and 6 add tables if they need them |
| `EXCHANGE_RATE` with a history | One rate for each currency, kept in the preferences with its date and source | Only the latest one is ever used |
| Photo of the product in step 1 | Not there yet | Nothing uses it before phase 4 |
| Headline, text and button in step 3 | Not there yet | They change nothing before the feed of phase 4 shows them |
| A live preview of the ad beside the setup | "You keep $75.00 per sale" and other facts that follow from the entries | Same reason |
| Five tabs | Four, without Financials | Section 16, point 2 |
| Sliders for the "what if" | Built into the Summary, with 50 possible launches | [New look](2026-12-25-new-look-design.md) |
| The old page is deleted in phase 3 | It stays at `/old` until phase 4 | It has the only feed with pictures |

## 18. Changes for phase 4, 2026-12-26

Proposed with [plan 4](../plans/2026-12-26-studio-04-pictures-and-feed.md) and its
[mockup](mockups/2026-12-26-feed/README.md), and approved by the owner on 2026-12-26.
The measurements are in [pictures and lettering](evidence/2026-12-26-pictures/README.md).

| This design says | Phase 4 does | Why |
|---|---|---|
| A local vision model of 3.3 GB reads the lettering back | PP-OCRv6 does, 31 MB, Apache 2.0 | It read all words asked for and stopped the readable fake names in the trial, in about 0.7 seconds a picture. It misses tiny lettering, so the page asks people to look themselves |
| A typeset app screen is placed into a drawn scene | A phone with real text, without a scene | A flat screen on a drawn table looks pasted, and drawn screens garble small text |
| Post text from templates, or from the local language model | SocioSim's own words only | A language model adds several GB and text nobody has checked, and the words change no result |
| A card with several products | Left out | One campaign advertises one product |
| Runs anywhere stable-diffusion.cpp does | Windows with an NVIDIA card of 8 GB | The only computer tested. Without NVIDIA's libraries one picture took 3 minutes there. Everyone else gets their own photo or the name set large |
| "Use typeset card" | "Name only" | Plain words |
| Data in `out/` under the start folder | One fixed folder, `SocioSim` in the user's folder | Owner's decision of 2026-12-26. Existing plans and runs are copied over once |

Not changed: FLUX.2 klein draws a new scene around the user's own photo, as an optional download of 4.6 GB
(the owner asked for it in this phase), products and rivals each get a picture, up to three tries, the person decides,
checksums, 50 counted prompts, and no picture enters a run's hash.

### As built, 2026-12-26

| Planned | Built | Why |
|---|---|---|
| A finished drawing appears in the feed by itself | It says "A picture is ready" and shows the name until someone presses "Use this picture" | [The count of 50](evidence/2026-12-26-pictures/trial.md) missed two of its three marks: 44 right instead of 45, and visible lettering on 14 instead of at most 5 |
| The ad preview beside the setup | In the step Advertising, beside the fields it shows, inside the form | The column beside the form keeps the sum of the costs, and both are needed while typing |
| Three people's visits under "Day by day" | Moved to "The posts" | Their posts now have words and photos |
| The old page is deleted | Deleted, with 178 MB of stock pictures | Owner's decision of 2026-12-26 |

## Sources

- [FLUX.2 klein 4B](https://huggingface.co/black-forest-labs/FLUX.2-klein-4B), [Z-Image-Turbo](https://huggingface.co/Tongyi-MAI/Z-Image-Turbo), [stable-diffusion.cpp](https://github.com/leejet/stable-diffusion.cpp), [Ollama image models](https://ollama.com/x/flux2-klein), [Qwen2.5-VL 3B licence](https://huggingface.co/Qwen/Qwen2.5-VL-3B-Instruct/blob/main/LICENSE), [Qwen3-VL 4B](https://huggingface.co/Qwen/Qwen3-VL-4B-Instruct)
- [Sultan, Farley and Lehmann 1990](https://business.columbia.edu/faculty/research/meta-analysis-applications-diffusion-models)
- [Sethuraman, Tellis and Briesch 2011](https://papers.ssrn.com/ab_id=1866002) (published in the Journal of Marketing Research 48(3)), [Henningsen 2011](https://link.springer.com/article/10.1007/BF03342755), [Robyn](https://arxiv.org/pdf/2403.14674)
- [Gordon et al. on ad measurement](https://www.kellogg.northwestern.edu/faculty/gordon_b/files/fb_comparison.pdf)
- [McCarthy, Fader and Hardie on customer-based valuation](https://journals.sagepub.com/doi/pdf/10.1177/0022243718802843)
- [SBA business plan guidance](https://www.sba.gov/business-guide/plan-your-business/write-your-business-plan)
- [Advertising costs, PwC](https://viewpoint.pwc.com/dt/us/en/pwc/accounting_guides/financial_statement_/financial_statement___18_US/chapter_8_other_asse_US/85_prepaid_assets_an_US.html), [Inventory, KPMG](https://kpmg.com/kpmg-us/content/dam/kpmg/frv/pdf/2026/inventory-handbook.pdf)
- [Meta feed ad specification](https://en-gb.facebook.com/business/ads-guide/update/image/instagram-feed)
- [Emil Kowalski's skills](https://github.com/emilkowalski/skills), [FastAPI frontend serving](https://fastapi.tiangolo.com/tutorial/frontend/)

These were first read as search extracts or public pages. On 2026-12-24 the
elasticities of Sethuraman, Tellis and Briesch were confirmed in the paper. The
adoption rates were only seen quoted in a later paper, and Lewis and Rao only in
their abstract. No FTC rule specific to AI-generated product
photos was confirmed, so the AI label in section 8 is a precaution, not a
statement of what the law requires.
