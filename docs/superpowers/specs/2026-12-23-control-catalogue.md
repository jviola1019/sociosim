# Control catalogue: every control, what it does, and what happens to it

Companion to the [studio redesign](2026-12-23-studio-redesign-design.md).
Status: **approved by the owner on 2026-12-23, corrected on 2026-12-24.** The 44
controls that already change a result are built and work from a scenario file. No
screen shows them yet. Corrections are listed in section 16 of the redesign.

## 1. How each control was tested

Each run setting was sent through the same server code the screen uses, at a low
and a high value, on 600 people for 5 days, with the same random seeds in both
arms. Including follow-ups, 503 runs. A control is:

- **Dead** if every simulated event is identical at both values.
- **Report-only** if events are identical but a displayed figure is recalculated.
- **Weak** if events differ but no headline or ad figure moves beyond chance.
- **Small** if a headline figure moves the same way on every seed, by 1 to 2
  times the ordinary seed-to-seed spread.
- **Real** if one moves by more than that, or an ad result changes directly.

Limits: one scale, two values per control, and 3 seeds (8 for six borderline
ones). With this many comparisons, a few "small" results will be chance.
"Weak" means not detected here. It does not mean proven to have no effect.

## 2. What the test found

| Finding | Evidence | Design response |
|---|---|---|
| **The bid does nothing for a lone advertiser** | Identical events at 0.006 and 2.00 per view; it always pays the 0.005 floor | Price views against a market price the user sees |
| **Equal bids are decided by the campaign's ID** | Two identical campaigns, average of six runs: "a" got 8,360 views, "b" got 800. A 10% higher bid by "b" reversed it | Ties broken by seeded chance; the budget is spread over the campaign |
| **Ad spacing does nothing** | No reported figure changes at 1 or 20 | Retire |
| **Hours per step changes the world** | The same two simulated days: 214 posts at 1 hour, 57 at 4 hours | Retire; always one hour |
| **The text classifier catches nothing** | 0 of 501 harmful posts in five runs across US, EU and China rules | Retire |
| **Two simulated attackers do nothing** | "Auction gamer" and "disclosure evader" give identical events. They only work in a separate script | Remove from the run settings |
| **A hidden purchase habit drives sales** | Each person has about a 3.8% chance of buying every day with no ads: some 250 to 310 sales a week per 1,000 people | Ask for normal weekly sales |
| **Counting rare sales is too noisy to plan with** | Six runs of one campaign (1,000 people, one week): 3 to 6 ad sales, spread 1.33. Adding up the known probabilities: 3.4 to 3.75, spread 0.12 | Use probabilities for money; section 7 |
| **Topics above eight repeat names** | Eight names exist; the box accepts 32 | Choose interests by name |
| **Social settings barely reach the ads** | With a campaign lasting the whole run, people leaving cut ad views 8% to 10% and longer feeds cut clicks 6% to 8%. Similarity and feed order changed clicks by at most one | Report ads shown beside harmful posts, below; growth uses the network for word of mouth |
| **Saved runs cannot be reused** | "Open" restores results, not settings | Edit and run again |

**A link worth adding: ads beside harmful posts.** The engine already records
where every ad appeared. In a test, 6.1% of ad views sat directly beside a
harmful post when moderation caught fewer of them, and 3.7% when it caught more.
The direction held on all four seeds. This brand-safety figure gives a
marketer a reason to care about the moderation settings. Today the product says
it cannot measure this.

### Every existing control

"Step" is the new location. **Adv** means under Advanced.

Of the 69 controls, 26 are kept with clearer names, 20 merge into fewer choices, 7 are redesigned, 1 moves out of setup and 15 are retired. Retired controls still load from old saved runs, so past results can be repeated.

| Today | Measured | Decision | Becomes | Step |
|---|---|---|---|---|
| Preset | Sets others | **Keep** | "Start from an example", above the steps | 1 |
| Run name | Name only | **Keep** | Scenario name, saved as you type | 5 |
| Profile: quick | Real | **Merge** | Run size: Quick look, Standard or Thorough, each with an estimated time | 5 |
| Profile: test | Real | **Merge** | Same choice | 5 |
| Profile: standard | Real | **Merge** | Same choice | 5 |
| Profile: seed-42 demo | Real | **Move** | A reference run in Evidence. It is a model check, not a planning choice | Evidence |
| Random seed | Real | **Keep** | Random seed | 5 Adv |
| Hours per step | Real, but wrong | **Retire** | Always one hour. At four, the same two days give 57 posts instead of 214 | - |
| Replay check | Check only | **Keep** | "Prove this run can be repeated" | 5 Adv |
| Replicates | Range only | **Merge** | Part of run size: one run, or a range from 20 | 5 |
| Compare: change | Real | **Redesign** | Compare any setting, or any two saved runs | Marketing |
| Compare: replicates | Range only | **Merge** | Uses the run-size choice | Marketing |
| Agents | Real | **Redesign** | Set by run size; exact number of simulated people under Advanced | 5 Adv |
| Ticks | Real | **Redesign** | "Runs for", in weeks | 3 |
| Topics | Real | **Redesign** | Pick interests by name. Today 9 to 32 repeat the first eight names | 2 |
| Network model | Real | **Redesign** | "How are people connected?" Like a social network, or Close communities | 2 Adv |
| Attachments | Small | **Merge** | "Typical connections per person" | 2 Adv |
| Neighbours | Small | **Merge** | Same field | 2 Adv |
| Minimum degree | Small | **Merge** | Same field | 2 Adv |
| Triad probability | Small | **Merge** | "Do friends know each other?" | 2 Adv |
| Triangle swaps | Weak | **Merge** | Same field | 2 Adv |
| Degree exponent | Weak | **Retire** | Neither connection style uses it | - |
| Rewire chance | Weak | **Retire** | "Do friends know each other?" sets it | - |
| Homophily | Weak: half a percentage point of harmful views, as expected in 19 of 24 pairs | **Retire** | Owner's decision of 2026-12-24; the engine keeps its default | - |
| Follow rate | Small | **Merge** | "How fast do connections change?" | 2 Adv |
| Unfollow rate | Weak | **Merge** | Same field | 2 Adv |
| Churn rate | Real | **Redesign** | "People leaving per month", which also feeds the audience model | 2 Adv |
| Benchmark | Comparison only | **Retire** | One sourced set. The three others are labelled unsupported by the project itself | - |
| Text generator | Not tested | **Keep**; plan 4 proposes to **retire** it | "Who writes the posts?" Built-in, or a local AI model. The words change no result | 5 Adv |
| Model name | Not tested | **Redesign** | List of models found on this computer | 5 Adv |
| Server address | Not tested | **Keep** | Shown only for a local AI model | 5 Adv |
| Moderation classifier | Broken | **Retire** | The text option caught none of 501 harmful posts across US, EU and China | - |
| Hate share | Real | **Merge** | "How much harmful content?" Low, Typical or High, with each type adjustable | 2 Adv |
| Harassment share | Real | **Merge** | Same choice | 2 Adv |
| Fraud share | Real | **Merge** | Same choice | 2 Adv |
| Misinformation share | Real | **Merge** | Same choice | 2 Adv |
| Adult share | Real | **Merge** | Same choice | 2 Adv |
| Illegal goods share | Real | **Merge** | Same choice | 2 Adv |
| Self-harm share | Real | **Merge** | Same choice | 2 Adv |
| AI-made share | Weak | **Keep** | "Posts made with AI"; changes labels in the feed | 2 Adv |
| US rules | Real | **Keep** | "Where are they?" | 2 |
| EU rules | Real | **Keep** | Same question | 2 |
| China rules | Real | **Keep** | Same question | 2 |
| FTC pack | Only if ads are unlabelled | **Merge** | On whenever the US is chosen | 2 |
| Classifier precision | Real | **Keep** | "Of posts flagged, how many deserve it?" | 2 Adv |
| Classifier recall | Real | **Keep** | "Of harmful posts, how many get flagged?" The screen explains why fewer are removed | 2 Adv |
| Reviewer accuracy | Real | **Keep** | "How often are reviewers right?" | 2 Adv |
| Review delay | Real | **Keep** | Hours or days. From 0 to 48 hours, harmful views rise from 2.4% to 4.7% | 2 Adv |
| Appeal grant rate | Weak | **Keep** | "Wrong removals reversed on appeal"; too few appeals in short runs, and the screen says so | 2 Adv |
| Feed ranking | Weak | **Keep** | "What order do posts appear in?" | 2 Adv |
| EU opt-out | Weak; dead outside EU | **Keep** | Shown only when the EU is chosen | 2 Adv |
| Exploration | Weak | **Retire** | Its effect was too weak to detect | - |
| Feed size | Real | **Keep** | "Posts seen per visit" | 2 Adv |
| Ads on | Real | **Retire** | A budget of 0 means no ads. "Without ads" becomes a standard comparison | - |
| Ad disclosure | Label only | **Keep** | "Label ads as ads"; on by default | 3 Adv |
| Holdout share | Real | **Keep** | "People kept from seeing each campaign, to compare against" | 3 Adv |
| Frequency cap | Real | **Keep** | "Most ads per person per day" | 3 Adv |
| Ad slot interval | Position only | **Retire** | Its help text is wrong: a visit never shows more than one ad | - |
| Baseline conversion | Calculator | **Keep** | Filled in from the run | Marketing |
| Smallest lift to detect | Calculator | **Keep** | Plan a test | Marketing |
| Audience size | Calculator | **Keep** | Filled in from step 2 | Marketing |
| Holdout | Calculator | **Keep** | Filled in from step 3 | Marketing |
| Ad spend | Calculator | **Retire** | The Financials tab already has it | - |
| Attributed revenue | Calculator | **Retire** | Same | - |
| Conversions | Calculator | **Retire** | Same | - |
| Customer lifetime value | Calculator | **Retire** | Calculated from cancellations or repeat purchases | - |
| Impressions | Calculator | **Retire** | The run reports it | - |
| Unique reach | Calculator | **Retire** | The run reports it | - |
| Target frequency | Calculator | **Keep** | "Views needed before an ad works"; marked as disputed research | Marketing |

### Fields on each ad campaign

| Today | Measured | Decision | Becomes | Step |
|---|---|---|---|---|
| Advertiser | Name only | **Keep** | Business name | 1 |
| Vertical | Sets click rate | **Redesign** | Product category: online shop, retail or other, with click rates from a 2015 Facebook study (owner's decision of 2026-12-24) | 1 |
| Segment | Real | **Keep** | "Show only to" these ages | 3 Adv |
| Market | Real | **Keep** | "Show only to" these interests, by name | 3 Adv |
| Bid | Dead alone; all-or-nothing against a rival | **Redesign** | Market price and highest price per thousand views | 3 Adv |
| Budget | Real | **Redesign** | Amount plus total or per day, spent evenly | 3 |
| Click rate | Real | **Keep** | Percent | 3 Adv |
| Purchase rate | Real | **Keep** | Percent | 3 Adv |
| Conversion value | Real | **Merge** | The price from step 1 | 1 |
| LTV multiplier | Report-only | **Retire** | Calculated from cancellations or repeat purchases | - |
| Attribution window | Report-only | **Retire** | 99.9% of ad sales land within a day, so 1 day and 30 days give the same answer | - |

## 3. Controls to add

Each one either feeds a financial line, changes what the simulation does, or
decides how the result is judged. References are starting points shown beside the
field, never silent facts about the user's product.

### Product and business inputs

| New control | Input | Why it is needed | Starting reference |
|---|---|---|---|
| **Goal** | Sell more / Get sign-ups / Get known | Decides which number leads the Summary | Ad planners start from an objective |
| **Worth it if** | "Ads pay for themselves" or a target cost per customer | A verdict needs a stated pass mark | Owner's choice |
| **Normal weekly sales** | Units per week without ads | Replaces a hidden purchase chance (section 2) | None: the user knows this, or enters 0 |
| **Returns** (physical) | Percent of sales | Without it, sales are overstated | 15.8% of all US retail sales, 19.3% online (NRF 2025, estimates by large US retailers) |
| **Payment fee** | Percent plus a fixed amount | Paid on every card sale | 2.9% + $0.30 (Stripe US list price) |
| **Shipping cost** (physical) | Amount per order | Part of the cost of each sale | None |
| **Cancellations** (subscription) | Percent per month | Drives lifetime value and payback | None yet. Recurly gives 3.60% but not the period it covers |
| **Buys again** (physical, digital) | Average purchases per customer per year | Same role for non-subscriptions | None |
| **Start-up costs, monthly running costs** | Amounts | Needed for break-even and cash runway | SCORE templates include both |
| **Customers pay after / you pay suppliers after** | Days | Without them, money owed never appears | 0 days for card sales |
| **Stock to hold** (physical) | Weeks of sales | Ties up cash before a sale | None |
| **Busy season** | Even / Holiday peak / Own 12 months | A yearly plan is wrong without it | US online sales in Q4 2025 were 1.14 times the seasonally adjusted figure (Census) |

### Campaign inputs

| New control | Input | Why it is needed |
|---|---|---|
| **Budget is** | Total, or per day | Ad platforms offer both. Today the engine spends as fast as it can |
| **Starts, runs for** | Month and number of weeks | Seasonality and cash both depend on it |
| **Market price for views** | Cost per thousand views | Today a lone advertiser always pays the $5 floor, whatever it bids |
| **Headline, text, button** | Text with a live character count | Ads currently share one fixed sentence |

### Actions the product lacks today

| Action | Today | Design |
|---|---|---|
| **Stop a run** | Not possible | Stop button; partial work is discarded, setup is kept |
| **Keep my setup** | Lost on reload | Saved automatically as a draft |
| **Reuse a past run's settings** | "Open" shows results only | **Edit and run again** |
| **Duplicate, rename, export, import a scenario** | Not possible | Scenario menu; the file format is versioned |
| **Compare** | Six fixed changes | Any setting, or any two saved runs, with a list of what differs |
| **Undo a delete** | Browser confirmation box | Deletes at once, with Undo for 10 seconds |
| **Check before running** | Not possible | One review page: every choice in plain words, an Edit link each, estimated time |
| **Explain this number** | Hover text on some | A button on every figure: what it means, formula, inputs, sample, source |
| **Report** | Markdown and JSON | Adds a print-ready report and a spreadsheet file |
| **Picture actions** | None | Use this picture, try again, use typeset card, use my photo |

### Considered and left out

| Idea | Reason |
|---|---|
| Selling in several currencies at once | Needs exchange-gain accounting; no user need shown yet |
| Placement choice (feed, stories, video) | The engine has one feed. A choice that changes nothing is a loose end |
| Automatic exchange-rate updates | The product works offline; a changing rate would alter saved reports |
| Discounts and price tests | Duplicate the scenario and change the price; Compare shows the effect |
| Accounts, roles, sharing links | One person, one computer |

## 4. Preferences: a separate place, including currency

A gear button in the header opens **Preferences**. These settings change how
things look, never what the simulation does. A test enforces that: change every
preference, rerun, and the result fingerprint must be identical.

| Group | Controls |
|---|---|
| **Currency and numbers** | Default currency for new scenarios; also show amounts in; exchange rate; number and date style; compact or full amounts |
| **Appearance** | Theme (match system, light, dark); motion (match system, reduced) |
| **Pictures** | Install or remove each image model, disk space used, clear saved pictures |
| **Your data** | Where files are stored, back up, delete everything |

### Two currencies with different jobs

| | **Scenario currency** | **Also show in** |
|---|---|---|
| Answers | "What are my prices in?" | "What is that in my boss's currency?" |
| Set in | Step 1, beside the price; the default comes from Preferences | Preferences, or the switch above any financial table |
| Saved with the run | Yes | No |
| Changes the simulation | No (tested) | No (tested) |

**Rules**

1. **Changing the scenario currency never guesses.** If amounts exist, the
   product asks: keep the numbers and change the currency, or convert at a
   stated rate.
2. **A converted figure always shows its rate, date and source,** and the
   original stays one click away. Exports contain both.
3. **One rate for the whole table.** This is a reading aid. It is not the
   accounting translation companies use, which applies period-average rates to
   income and closing rates to the balance sheet (IAS 21, ASC 830). The page
   says so.
4. **The rate is typed in, or fetched when the user presses "Get today's
   rate".** That button makes one request to the European Central Bank's public
   file: 29 currencies against the euro, updated about 16:00 CET on working
   days, published "for information purposes only". It sends nothing about the
   user, and nothing is fetched automatically.
5. **Amounts are stored as whole minor units plus a currency code.** Yen has no
   decimals and the Kuwaiti dinar has three, so nothing may assume "cents".
6. **The browser's own formatter writes every amount** (`Intl.NumberFormat`),
   so symbols, separators and decimals follow the reader's locale. Tables show
   the code (USD, CAD) once in the heading, because "$" alone is ambiguous.
7. **Totals are the sum of the rounded lines,** so every statement adds up on
   screen.
8. **References quoted in dollars stay in dollars** until a rate exists. The
   product never shows a US price with a yen sign.

The engine's fixed price floor of 0.005 per view also has to go. In yen it would
be worth a two-hundredth of its dollar value. Prices become relative to the
market price the user enters, so the same business gives the same result in any
currency.

```text
+--------------------------------------------------------------+
| Preferences                                            Close |
|                                                              |
| CURRENCY AND NUMBERS                                         |
| New scenarios use    [ US dollar (USD)            v ]        |
| Also show amounts in [ Euro (EUR)                 v ] [Off]  |
| Rate                 1 USD = [ 0.9365 ] EUR                  |
|                      ECB, 23 December 2026  [Get today's rate]|
| Example              $5,000.00  (about EUR 4,683)            |
|                                                              |
| APPEARANCE                                                   |
| Theme   (Match system) (Light) (Dark)                        |
| Motion  (Match system) (Reduced)                             |
+--------------------------------------------------------------+
```

## 5. How inputs are produced

**One definition per control.** Today a default can live in the server, the page
and a preset, and they can disagree: the server falls back to a `default` target
set while the screen offers `sourced_aggregates_v1`. In the new design each
control is declared once, in the server's data model, with its label, help,
unit, limits, default, source, step and the results it affects. The form, the
checks, the review page and the documentation are generated from that.

**Input types follow the answer, not the variable.**

| Answer | Control | Rule |
|---|---|---|
| Money | Text field with the currency beside it | Accepts "1,200.50" and "1.200,50" by locale |
| Share or rate | Slider **and** a percent field, linked | Always percent. Nobody types 0.012 to mean 1.2% |
| Two to four choices | Visible buttons | No hidden menu |
| Many choices | Searchable list | Currency, topics |
| Length of time | Number plus hours, days or weeks | Never "ticks" |
| On or off | Switch | Takes effect at once |

**Every control has seven designed states:** empty, default, edited, checking,
problem, unavailable (with the reason), and saved. Errors appear when the user
leaves the field, say what to do, and never clear what was typed.

**The "no dead controls" test.** For each run control, the test suite sets up the
conditions its help text states (the EU for the EU opt-out, for example), moves
it from low to high, and checks that a result shown to the user changes. A
control that fails must be fixed or removed before release. This audit becomes a permanent
check.

## 6. How outputs are produced

| Problem found today | New rule |
|---|---|
| Rates print as `0.0120`; amounts have no unit; calculators print `$` | One formatter for every number: value, unit, range, source |
| Ranges print as `-0.14--0.07` | "between -14% and -7%" |
| Targeting prints as raw JSON | "Ages 18 to 24, interested in technology" |
| Feed time assumes one hour per step | Times come from the simulated clock |
| 17 columns in the ads table | Five by default; the rest under **More detail** |
| Ad sales are counted from random draws | Summed from known probabilities (section 7) |
| The report opens as raw text | Formatted, printable, with a contents list |

| Low and high guesses would each need a run | Ad sales follow the click and purchase rates exactly, so one run answers every guess |
| Small gaps look like findings | "About the same" when a gap is inside the spread between seeds |

A figure earns its place on a main tab only if it can change a decision. The
rest moves to **Evidence**.

## 7. A better way to count sales

The simulator knows the exact chance that each person clicks and buys after each
ad view. Today it flips a coin for each one and counts the results. With a
handful of sales per run, that count is mostly luck.

**The redesign adds up the chances instead.** The feed and event log keep the
coin flips, because a feed needs actual events. Money uses the sums.

| One campaign, six seeds | Average ad sales | Spread between runs |
|---|---|---|
| Counted | 3.83 | 1.33 |
| Summed chances | 3.55 | 0.12 |

The two averages agree within chance. The spread is about 11 times smaller,
which would otherwise take over 100 times as many runs.

**This does not make the forecast more certain about the real world.** It
removes noise the simulator adds itself. The remaining uncertainty is in the
inputs: nobody knows their true click or purchase rate before launch. So the
product asks for a low and a high guess for the inputs that matter most, and
ranges come from those. It then adds back the luck a real business would see at
its real size, which matters most for small ones.

This is why real advertisers struggle too: across 25 large field experiments,
the typical (median) margin around the return was over 100 percentage
points wide
(Lewis and Rao 2015).

Ads still have to be compared with a group that saw none. That comparison stays,
as a check that the summed figure and the experiment agree.

## Sources

- Currency: [ISO 4217](https://www.iso.org/iso-4217-currency-codes.html), [ECB reference rates](https://www.ecb.europa.eu/stats/policy_and_exchange_rates/euro_reference_exchange_rates/html/index.en.html), [Intl.NumberFormat](https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Global_Objects/Intl/NumberFormat/NumberFormat), [IAS 21](https://www.ifrs.org/content/dam/ifrs/publications/html-standards/english/2026/issued/ias21.html), [ASC 830, Deloitte](https://dart.deloitte.com/USDART/home/codification/broad-transactions/asc830-10/roadmap-foreign-currency-transactions-translations/chapter-5-foreign-currency-translations)
- Campaign inputs: [Meta ad sets](https://www.facebook.com/business/help/621956575422138), [Google Performance Planner](https://support.google.com/google-ads/answer/9230124)
- Business inputs: [NRF returns 2025](https://nrf.com/media-center/press-releases/consumers-expected-to-return-nearly-850-billion-in-merchandise-in-2025), [Stripe pricing](https://stripe.com/pricing), [Recurly churn](https://recurly.com/research/churn-rate-benchmarks/), [Census e-commerce](https://www.census.gov/retail/ecommerce.html), [SCORE projections template](https://www.score.org/resource/template/financial-projections-template)
- Measurement: [Lewis and Rao 2015](https://ideas.repec.org/a/oup/qjecon/v130y2015i4p1941-1973.html)
- Forms: [GOV.UK check answers](https://design-system.service.gov.uk/patterns/check-answers/), [WCAG error prevention](https://www.w3.org/WAI/WCAG22/Understanding/error-prevention-legal-financial-data.html), [WCAG dragging](https://www.w3.org/WAI/WCAG22/Understanding/dragging-movements.html)

The ECB, Stripe, GOV.UK, WCAG, NRF, Census and Recurly pages were read directly.
The rest were read as search extracts, and should be opened before a figure ships
in the product.
