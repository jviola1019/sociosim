# People, segments and positioning: design

**Status:** draft for the owner, 2026-12-24. Nothing here is built. The
[mockup](mockups/2026-12-24-studio/README.md) shows it under Marketing, Audience and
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
- In US household data, income, education, family, age and job all go with large
  differences in spending. Gender does for some products. Area hardly does.
- The simulator should therefore get those traits from real data, and name a segment
  only when it passes four checks.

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

**Source:** US Bureau of Labor Statistics, Consumer Expenditure Survey, 2025 tables with
standard errors. **Test:** do the groups differ by more than sampling error? Nine kinds
of spending, six traits, 54 tests, corrected together (Holm, 5%). Figures the Bureau
marks unreliable were left out.

| Trait | Kinds of spending where groups differ | Highest group spends, against the lowest (middle of nine) | In the plan |
|---|---|---|---|
| Income, in fifths | 9 of 9 | 5.2 times | Add |
| Education | 9 of 9 | 3.0 times | Only if it adds something beyond income and job |
| Family | 9 of 9 | 2.7 times | Add |
| Age | 7 of 9 | 2.3 times | Have |
| Job | 8 of 9 | 2.2 times | Add |
| Area: city, other urban, rural | 5 of 9 | 1.3 times | Leave out |
| Gender | Not testable from these tables | See below | Add |

The nine: footwear, clothing, eating out, tickets and memberships, pets and hobbies,
personal care, home furnishings, reading, TV and audio.

**Gender** is published only for people living alone (2023 to 2024) and without standard
errors. At each of the five income levels below $70,000, women spend more on personal
care (2.1 to 3.1 times) and pets, and less on eating out. For footwear and clothing the
answer flips from one income level to the next.

**What these tables can't show**

- They describe households, not people.
- The ratio runs a little high for traits with more groups or fewer interviews, and the
  test treats the groups' errors as independent.
- Each trait is looked at alone. Part of what looks like education may be income. The
  household-level file is needed to separate them (section 6).
- They show who buys a **kind** of product, not who prefers a **brand**. Published
  studies find traits predict the first and seldom the second (Fennell and others 2003;
  Uncles and others 2012).

**Interests** have no official spending data. Bought audience data named the interest
correctly for 73% to 87% of people, and gender about as often as a coin flip (Neumann,
Tucker and Whitfield 2019). So interests stay, with no built-in buying difference.

## 4. Approaches

| | Approach | For | Against |
|---|---|---|---|
| A | Report the best group from today's runs | No new work | It is noise. In 16 runs it named 11 different winners, and those did 2% **worse** than average in the other runs |
| B | Multiply results by the published tables, outside the simulation | Quick | Ignores who gets reached and how often. Traits would not go together, giving retired 20-year-olds |
| **C** | **Give simulated people real household traits and buying differences, then name a group only if it passes a tested rule** | Traits go together; reach, repeats and cost are simulated; the rule keeps luck out | Needs one data file and a small engine change |
| D | Buy audience data | Large | Right 59% of the time on average in the study above; costs money; privacy duties |

**Recommended: C.**

## 5. Design

### 5.1 Traits

Each simulated adult keeps the age group the engine already drew, then copies gender,
income, job and family **from one real household record of that age group**, picked with
the survey's weights. So the traits go together, and ages do not change.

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
| Follow US spending (starting value for US audiences, if the owner agrees) | Each person's purchase chance follows what households like theirs spend on the chosen kind of product |
| Enter my own | Percent of average for each group of one trait, from the user's own sales |
| Everyone the same | Today's behaviour |

- It moves purchases between people. On average the total for an untargeted campaign
  stays what the user's purchase rate gives.
- It changes purchases only, not clicks. No sourced click differences were found.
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
  targeting by age, gender, income, job and family is switched off, with the reason. For
  these ads Meta generally fixes ages at 18 to 65+, requires all genders, and bars ZIP
  codes, demographic targeting and some interests.
- **EU:** ads may not be aimed using sensitive personal data, or by profiling minors
  (Digital Services Act, read in secondary sources only). The new traits are off there.
- Ad platforms differ in what they let you aim at. Plan 3b checks income, job and family
  against current Meta and Google options before offering "Aim at".
- This is product behaviour, not legal advice.

## 6. Data

**One file is needed from the owner:** the Bureau's *Interview* file for 2024, CSV, from
[its download page](https://www.bls.gov/cex/pumd_data.htm). The Bureau refuses downloads by
script, so it has to be saved from a browser. The 2025 file lacks October and November
because of the government shutdown.

It holds traits **and** spending for the same households, which makes both the joint test
and matched traits possible. The file stays off GitHub. The repository gets a script, the
file's checksum and one small table. Its terms and column names are checked first.

**Without the file,** 5.1 can't be done properly. Ages, interests and the user's own figures
would still work with the rule in 5.3.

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
| Joint test | Each trait is kept only if it still differs with the others held fixed (Holm, 5%) |
| Next year's data | Rates fitted on the 2023 file describe 2024 group spending better than "everyone the same". The bar is written down before looking |
| Totals | With differences on and no targeting, sales match the user's purchase rate within chance |
| False alarms | At most 7% over at least 1,000 shuffled sets, for each run size and three different plans |
| Finding planted groups | Rates published for each run size, as in 5.3 |
| Blocked targeting | A housing, jobs or credit ad can't be aimed by a blocked trait, from the screen or a file |

If the joint test or next year's data fails for a trait or a kind of spending, that part
is dropped and the failure is published.

## 9. Questions for the owner

| # | Question | Recommended |
|---|---|---|
| 1 | Which traits? | Gender, income, job and family. Education only if the joint test supports it |
| 2 | How do buying differences get in? | US spending as the starting value, replaceable by the user's own figures |
| 3 | How strict is "Aim at"? | All four checks |
| 4 | How much positioning? | Statement, ad check, map from real ratings, and how many customers to ask |
| 5 | When? | Plan 3b, right after the interface |
| 6 | Can you download the household file? | Yes, before plan 3b |

## Sources

- [Consumer Expenditure Survey tables with standard errors](https://www.bls.gov/cex/tables/calendar-year/mean-item-share-average-standard-error.htm); single [women](https://www.bls.gov/cex/tables/cross-tab/mean/cu-singles-by-income-single-females-2023-2024.xlsx) and [men](https://www.bls.gov/cex/tables/cross-tab/mean/cu-singles-by-income-single-males-2023-2024.xlsx) by income
- [Fennell, Allenby, Yang and Edwards 2003](https://ideas.repec.org/a/kap/qmktec/v1y2003i2p223-244.html): traits predict category use, not brand preference
- [Neumann, Tucker and Whitfield 2019](https://ideas.repec.org/a/inm/ormksc/v38y2019i6p918-926.html): how often bought audience data is right
- Uncles and others 2012, Journal of Advertising Research 52(2), and [Anesbury and others 2017](https://doi.org/10.1007/S11002-017-9437-2): buyers of competing brands seldom differ
- [Assmann and others 2000](https://pmc.ncbi.nlm.nih.gov/articles/PMC1120143) on subgroup claims, and [Gelman 2018](https://statmodeling.stat.columbia.edu/2018/03/15/need16/) on the sample sizes they need
- [Meta special ad categories](https://developers.facebook.com/docs/marketing-api/audiences/special-ad-category)

The papers were read as abstracts or summaries, not in full. The spending tables were read
directly, and the tests in section 3 are our own calculation.
