# People, segments and positioning: design

**Status:** 2026-12-24. The owner decided the traits, how buying differences get in, the
four checks and positioning (section 9). The document as a whole still needs approval, and
nothing here is built. The [mockup](mockups/2026-12-24-studio/README.md) shows it under Marketing, Audience and
Product.

**Adds to** the [studio redesign](2026-12-23-studio-redesign-design.md). **Order:** its own
plan, 3b, after the interface ([roadmap](../plans/2026-12-23-studio-roadmap.md)).

## 1. What the owner asked

1. Put segmentation and positioning in the results, say which segment to target, and
   back it with proper testing.
2. Do the simulated people have other traits that matter in marketing, such as gender,
   job and interests?

**Short answers**

- Each person has an age and interests today, but no gender, job, income, education or
  family. No earlier plan had them either.
- Age and interests decide only who can be shown an ad and what fills their feed. They
  do not change who clicks or buys. So any "best segment" shown today would be luck.
- **All six traits the owner asked to test qualify:** income, family, education, job, area
  and gender. They matter for different products, and not equally (section 3).
- The simulator should therefore copy those traits from real households, let each one
  change buying only where it passed, and name a segment only after four checks.

## 2. What each person carries today

| Trait | Changes who sees an ad | Changes who clicks | Changes who buys |
|---|---|---|---|
| Age group | Yes, if you limit ages | No | No |
| Interests (8 topics) | Yes, if you limit interests | No | No |
| Personal response to ads | No | **Yes** | Through clicks only |
| Activity | Yes, active people see more | No | No |
| Buying habit | No | No | Normal sales only |
| Political leaning, trust, connections, view of moderation | Feed and moderation only | No | No |

Every trait is drawn separately, so none goes with another
(`socio_sim/agents/personas.py`; clicks in `socio_sim/ads/auction.py`).

**Measured on 5,919 simulated people in 19 runs:** age explains 0.07% of the
differences in click chance and interest 0.10%, both within chance (p = 0.38 and 0.57).
Personal response to ads explains 89.6%, and no advertiser can see that trait.

## 3. Which traits matter in real spending

**The owner's bar (2026-12-24):** test all six traits with ANOVA, Tukey and similar tests,
and include each one that differs, matters for decisions and separates clusters.

**The test:** 19,560 US households, eight measures of spending, every trait tested with the
others held equal. A trait passes if the difference survives correction for 64 tests,
repeats in both halves of the households, is at least 1.2 times, and improves predictions
for households not seen before. The rule was written down first. On 320 shuffled copies of
the data it passed nothing. Four sets of real marketing data were tested the same way.
[Method, data, limits and full output](evidence/2026-12-24-traits/README.md).

| Trait | Passes for | Highest group against lowest, total spending | Clusters (0 to 1) | In the plan |
|---|---|---|---|---|
| Income | Total, food, housing, health, footwear | 2.41 times | 0.23 | Add |
| Family | The same, and tobacco; response to a bank's campaign | 1.72 | 0.16 | Add |
| Education | Total, food, housing, health, tobacco; the bank's campaign | 1.54 | 0.15 | Add |
| Job | Total, food, housing, health, tobacco | 1.48 | 0.19 | Add |
| Age | Total, housing, health, footwear, tobacco; the bank's campaign; ad clicks | 1.26 | 0.18 | Have |
| Area | Housing, tobacco; visits to a shop's website | 1.13 | 0.11 | Add, but see below |
| Gender | Footwear among people living alone (women 1.33 times as likely to buy); ad clicks | 1.02 | 0.12 | Add |

Every trait separates the spending clusters with the others held equal. The clusters
themselves overlap too much to name customer types after them.

**What this changes in the design**

- **The traits are used together, never multiplied.** Couples with top incomes, advanced
  degrees and managers' jobs spend 2.2 times the average. Multiplying their separate gaps
  would say 5.5 times.
- **A trait moves buying only for the kinds of spending where it passed.** For footwear
  that is income, family and age, plus gender for people living alone. Job, education and
  area add nothing dependable there.
- **Area is carried but does not move buying yet.** The records are from 2015. The pattern
  still fits the 2025 tables for age, income, education, family and job (24 of 25
  comparisons), but not for area (1 of 5). The Bureau changed what counts as rural in
  between, so a newer file has to settle it.
- **Judge groups by sales, not clicks.** In the ad data women clicked 1.43 times as often,
  and men enquired 1.28 times as often.

**What this can't show**

- They are households, not people, except for those living alone. Traits are those of the
  main earner, so men, and people in work, are slightly over-represented.
- It shows who buys a **kind** of product, not who prefers a **brand**. Published studies
  find traits predict the first and seldom the second (Fennell and others 2003; Uncles and
  others 2012).
- It shows who buys, not whom an ad would move. The one randomized test found the e-mail
  worked about equally well in cities, suburbs and rural areas.

**Against the 2025 tables,** one trait at a time, for nine kinds of spending (footwear,
clothing, eating out, tickets, pets, personal care, furnishings, reading, TV and audio):
groups differ by income and education in 9 of 9, family 9, job 8, age 7, area 5. Personal
care is the clearest case for gender. Women living alone spend 2.1 to 3.1 times as much as
men at each income level below $70,000, though those tables give no margin of error.

**Interests** have no official spending data. Bought audience data named the interest
correctly for 73% to 87% of people, and gender about as often as a coin flip (Neumann,
Tucker and Whitfield 2019). So interests stay, with no built-in buying difference.

## 4. Approaches

| | Approach | For | Against |
|---|---|---|---|
| A | Report the best group from today's runs | No new work | It is noise. In 16 runs it named 11 different winners, and those did 2% **worse** than average in the other runs |
| B | Multiply results by the published tables, outside the simulation | Quick | Ignores who gets reached and how often. Traits would not go together, giving retired 20-year-olds |
| **C** | **Give simulated people real household traits and buying differences, then name a group only if it passes a tested rule** | Traits go together; reach, repeats and cost are simulated; the rule keeps luck out | A small engine change; the free records are from 2015 |
| D | Buy audience data | Large | Right 59% of the time on average in the study above; costs money; privacy duties |

**Recommended: C.**

## 5. Design

### 5.1 Traits

Each simulated adult keeps the age group the engine already drew, then copies gender,
income, education, job, family and area **from one real household record of that age
group**, picked with the survey's weights. So the traits go together, and ages do not change.

- Drawn from a separate seeded stream, so every existing draw and the three locked
  hashes stay as they are.
- Under 18: no new traits, and never offered as a target.
- US audiences only. Elsewhere people keep age and interests until a source for that
  place is added.
- Never offered as groups: political leaning, race, religion, health.

### 5.2 Buying differences

One question in Audience: **Do some groups buy more than others?**

| Choice | Effect |
|---|---|
| Follow US spending (starting value for US audiences) | Each person's purchase chance follows what households like theirs spend on the chosen kind of product, from **one model of all traits together** |
| Enter my own | Percent of average for each group of one trait, from the user's own sales |
| Everyone the same | Today's behaviour |

- It moves purchases between people. On average the total for an untargeted campaign
  stays what the user's purchase rate gives.
- It changes purchases only, not clicks. The one source on clicks covers a single company
  whose ad platform chose who saw what.
- The screen lists which traits count for the chosen kind of product.
- **"Buying follows spending" is our assumption** and is listed with the results. Richer
  households may buy dearer things rather than more of them.

### 5.3 Who to target

A group is named only after four checks. All groups of all traits are tested **together**,
so looking through more tabs can't turn luck into a finding.

| Check | Passes when |
|---|---|
| 1. Bigger than luck | Its lead is larger than the largest lead of any group in 95% of 4,999 random shuffles of the same people. Groups with fewer than 10 people who saw the ad show "Too few to say" |
| 2. Still ahead at the low end | It still beats the average at the low end of the survey's margin of error. With the user's own figures the margin is unknown, so the verdict can't go beyond "Worth testing" |
| 3. Big enough for the budget | The budget can be spent on it within the daily limit. "Only just" when that takes more than half of the views the limit allows |
| 4. Wins again in a fresh run | A new run aimed only at the group beats a new run for everyone, both with a new seed, by more than runs of the same plan differ among themselves (8% at 300 people; to be measured for the larger sizes) |

| Verdict | When |
|---|---|
| **Aim at (group)** | All four pass |
| **Worth testing: (group)** | 1 and 2 pass |
| **Everyone in your ages** | Anything else |

The Summary carries the verdict in one line. Marketing shows each group's size, sales for
each $1 with its range, the four checks, and a button for the fresh run.

**Check 1, tried on real runs of the simulator**

| Question | Result |
|---|---|
| False alarms with no difference planted | 4.5% of 400 tries (95% interval 2.7% to 7.0%). Aim: 5% |
| False alarms in the 19 real runs | 0 |
| Same, testing 13 groups one by one without correction | 48% |

| Planted: this group buys more | 300 people | About 1,000 people |
|---|---|---|
| Ages 25 to 34, 1.10 times | found in 0 of 16 | 6 of 7 |
| Ages 25 to 34, 1.25 times | 13 of 16 | 7 of 7 |
| Ages 25 to 34, 1.5 times | 16 of 16 | 7 of 7 |
| Ages 65 and over, 1.25 times | 4 of 16 | 7 of 7 |
| Ages 65 and over, 1.5 times | 10 of 16 | 7 of 7 |
| Ages 65 and over, 2 times | 14 of 16 | 7 of 7 |

Small groups need the 1,000-person size, and the screen should say so. Limits of this
trial: one plan (the trail shoe), and four of the seven larger sets were pooled from
300-person runs.

**In the run the mockup shows** (seed 42), ages 50 to 64 came out highest: $5.38 for each
$1 against $5.05. A lead that size appears in 94% of shuffles. Verdict: everyone.

**Passing is not proof about real customers.** It shows that the group stands out given
the inputs. "Plan a real test" covers the rest. To compare the rise in two equal groups it
asks for about four times as many people as one overall test, because each half is
smaller and two uncertain numbers are subtracted.

### 5.4 Positioning

Perceptual maps, best-worst scaling and brand-anchored conjoint all start from answers by
real people. Simulated people have no opinion of a brand, so the product never invents one.

| Part | What it does | Where it comes from |
|---|---|---|
| Statement | "For (whom), (product) gives (benefit). Unlike (rival), it has (proof)." | Four optional fields in Product |
| Ad check | Says if the headline and text leave out the benefit or the proof | Word match. It does not judge whether the claim is believable |
| Map | Places you and your rivals on two qualities | Only ratings the user enters. Empty until then |
| Ask customers | A short rating question and how many people to ask | About 100 to spot a gap of 1 point in 10, if ratings vary by about 2.5 points (our assumption) |

These fields change words, never numbers. They are tested as content, not as run controls.

### 5.5 Limits by law and platform

- **Housing, jobs and credit:** Product asks whether the ad is about one of them. If so,
  targeting by age, gender and all the new traits is switched off, with the reason. For
  these ads Meta generally fixes ages at 18 to 65+, requires all genders, and bars ZIP
  codes, demographic targeting and some interests.
- **EU:** ads may not be aimed using sensitive personal data, or by profiling minors
  (Digital Services Act, read in secondary sources only). The new traits are off there.
- Ad platforms differ in what they let you aim at. Plan 3b checks each trait
  against current Meta and Google options before offering "Aim at".
- This is product behaviour, not legal advice.

## 6. Data

**Enough to start:** the household records in the R package
[rpms](https://cran.r-project.org/package=rpms), prepared from the Bureau's interviews.
They hold all six traits and spending for the same households, and may be used freely
(CC0). The repository gets a script, the file's checksum and one small table. Kinds of spending: total, food, housing, health and
footwear. Tobacco was tested but is not offered.

**Better, from the owner:** the Bureau's *Interview* file for 2024, CSV, from
[its download page](https://www.bls.gov/cex/pumd_data.htm). It would bring current records,
clothing, eating out, personal care and home goods, and an answer on area. The Bureau
refuses downloads by script, so it has to be saved from a browser. It stays off GitHub. The
2025 file lacks October and November because of the government shutdown.

Until then a product outside the kinds above uses total spending, and the results say so.

## 7. Engine and interface changes

| Part | Change |
|---|---|
| `socio_sim/agents/` | Traits drawn after existing people, from their own stream |
| `socio_sim/ads/` | One optional purchase multiplier per person. Absent means today's path |
| `socio_sim/scenario/` | Controls for buying differences and target groups, each with a case in `tests/test_controls_live.py`; positioning fields |
| New: `socio_sim/ads/segments.py` | The four checks |
| Interface | Marketing, Summary, Audience and Product, as in the mockup |

No new `RunConfig` fields. The old web page, other commands and saved runs do not change.

## 8. Tests before release

| Test | Pass condition |
|---|---|
| Unchanged results | Three locked hashes identical; a scenario without groups gives the same events as before |
| Traits go together | Simulated shares match the household file within chance, for each trait and each pair |
| Which traits move buying | Only those that passed for that kind of spending, by the rule in section 3. Done for the 2015 records; repeated on the 2024 file if it arrives |
| Traits used together | For groups that combine two or more traits, the model lands closer to real spending than separate gaps multiplied |
| Newer data | The model describes newer group spending better than "everyone the same". Done against the 2025 tables: 24 of 25 without area |
| Totals | With differences on and no targeting, sales match the user's purchase rate within chance |
| False alarms | At most 7% over at least 1,000 shuffled sets, for each run size and three different plans |
| Finding planted groups | Rates published for each run size, as in 5.3 |
| Blocked targeting | A housing, jobs or credit ad can't be aimed by a blocked trait, from the screen or a file |

If a trait or a kind of spending fails on newer data, that part is dropped and the failure
is published.

**Not in 3b:** groups that combine two traits. They can hold up (top incomes with advanced
degrees: 2.3 times average footwear spending where found, 2.0 in fresh households), but
nobody has measured how often the four checks find them, or raise a false alarm.

## 9. Decisions

| # | Question | Answer |
|---|---|---|
| 1 | Which traits? | **Owner:** test all six, include those that qualify. Result: all six (section 3) |
| 2 | How do buying differences get in? | **Owner:** US spending as the starting value, replaceable by the user's own figures |
| 3 | How strict is "Aim at"? | **Owner:** all four checks |
| 4 | How much positioning? | **Owner:** statement, ad check, map from real ratings, and how many customers to ask |
| 5 | When? | Open. Recommended: plan 3b, right after the interface |
| 6 | Can you download the 2024 household file? | Open. Helps, but nothing waits for it |

## Sources

- [Household records, marketing data and full test output](evidence/2026-12-24-traits/README.md), with terms and checksums
- [Consumer Expenditure Survey tables with standard errors](https://www.bls.gov/cex/tables/calendar-year/mean-item-share-average-standard-error.htm); single [women](https://www.bls.gov/cex/tables/cross-tab/mean/cu-singles-by-income-single-females-2023-2024.xlsx) and [men](https://www.bls.gov/cex/tables/cross-tab/mean/cu-singles-by-income-single-males-2023-2024.xlsx) by income
- [Fennell, Allenby, Yang and Edwards 2003](https://ideas.repec.org/a/kap/qmktec/v1y2003i2p223-244.html): traits predict category use, not brand preference
- [Neumann, Tucker and Whitfield 2019](https://ideas.repec.org/a/inm/ormksc/v38y2019i6p918-926.html): how often bought audience data is right
- Uncles and others 2012, Journal of Advertising Research 52(2), and [Anesbury and others 2017](https://doi.org/10.1007/S11002-017-9437-2): buyers of competing brands seldom differ
- [Assmann and others 2000](https://pmc.ncbi.nlm.nih.gov/articles/PMC1120143) on subgroup claims, and [Gelman 2018](https://statmodeling.stat.columbia.edu/2018/03/15/need16/) on the sample sizes they need
- [Meta special ad categories](https://developers.facebook.com/docs/marketing-api/audiences/special-ad-category)

The papers were read as abstracts or summaries, not in full. The spending tables were read
directly, and the tests in section 3 are our own calculation, checked in both Python and R.
