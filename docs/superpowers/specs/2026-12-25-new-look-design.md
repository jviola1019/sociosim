# SocioSim Studio: the new look

Date: 2026-12-25. Status: **approved by the owner on 2026-12-25,** with the reading of the
guesses in section 4. It takes the place of the result pages, motion and visual direction in
sections 6, 7 and 11 of [the studio design](2026-12-23-studio-redesign-design.md). Tasks 11 to
18 of [plan 3](../plans/2026-12-24-studio-03-interface.md) build it.

Mockup: [mockups/2026-12-25-look](mockups/2026-12-25-look/README.md), on real runs.

## 1. Intent

The owner, in the middle of building plan 3: "revamp the UI fully to make it more
fustristic, include more animated graphs, tables and concepts without overcrowd and
non-statistically related concepts and use Emil Kowalski skills".

What that asks for: results that feel alive and new, more moving charts and tables, and
nothing on screen that is only decoration.

**The rule that follows: everything that moves is a person, a day or a possible outcome.**

| Goals | Not goals | A failure even if it works |
|---|---|---|
| Each page has one picture people remember | A new engine or new settings | Motion that hides or delays a number |
| Every movement shows a change in the data | 3D, glow, particles, sound | A guess that looks like a forecast |
| Someone in marketing understands each page alone | Personalized dashboards | A page that needs a mouse or color sight |

## 2. What the owner decided on 2026-12-25

1. **One big picture per page.** Summary moves the levers, Marketing asks the crowd, Feed replays the days.
2. **Deep indigo,** bright dots, amber for clicks. The typeface stays.
3. **Motion when asked, plus one opening** for each page's main picture. Reduced motion shows changes without movement.
4. **Add "50 possible launches",** labeled as guesses. Low, expected and high stay beside it.

## 3. Approaches

Three clickable versions were built on the same real run and shown to the owner.

| Approach | Best at | Weak at | Outcome |
|---|---|---|---|
| **Crowd:** 1,000 dots regroup for each question | Who saw it, how often | Money and time | Marketing |
| **Replay:** four weeks, day by day | When it happened | "Should I do this?" | Feed |
| **What if:** 50 launches and levers | The decision | Who and when | Summary |

One of them everywhere would answer two of the three questions badly. A dashboard with all
three on one page was rejected: three moving pictures compete, and the owner asked for no
overcrowding.

## 4. How the low and high guesses are read: a correction

The question the owner answered said both rates "land somewhere between your low and high
guesses", and that none of the 50 launches loses money. **That was too optimistic.** The
test is [evidence/2026-12-25-launches](evidence/2026-12-25-launches/run.py), its output beside it.

| How the guesses are read | Trail shoe launches that lose money, at $129, $100, $84 | 10th and 90th percentile click rate |
|---|---|---|
| Never outside the guesses (what the question said) | 0, 5, 19 of 50 | 0.46%, 1.06% |
| Each guess missed 1 time in 10 | 3, 10, 22 of 50 | 0.38%, 1.14% |
| **Between the guesses half of the time (approved)** | **10, 17, 25 of 50** | **0.20%, 1.64%** |
| The 15 real campaigns' own click rates | 11, 17, 24 of 50 | 0.16%, 2.51% |

Why half of the time:

- Our own click guesses, 0.38% and 1.14%, are where the middle half of 15 large US Facebook
  campaigns starts and ends. A real campaign falls outside them half of the time.
- People name ranges that are too narrow. Of more than 13,300 forecasts by financial
  executives, 36% landed inside the range meant to hold 80%
  ([Ben-David, Graham and Harvey](https://www.nber.org/papers/w16215)). So "half" may still be kind.
- It is one plain sentence, and setup can ask for it: "Pick a low and a high that the real
  rate is as likely to land between as outside."

Beyond a guess the rate keeps growing or shrinking by the same factor, so it never reaches
zero. Equal steps instead would give 14 of 50 at $129 and rates of zero, which no campaign had.
Setup allows a guess of 0%, and no factor leads to or from zero. On that side equal steps are
used, so a low guess of 0% means that one launch in four gets no clicks. No rate goes above 100%.

This is an assumption, not a measurement. It goes into `scenario_assumptions.json`, onto the
Evidence page and beside the guess fields. The purchase range, 0.6 to 1.4 times, stays our own
choice without a source.

## 5. The pages

Every heading is a sentence worked out from the run. Every picture has the same numbers as text or a table.

### Summary: should I do this?

- **Heading:** "About $10,000 left after product and ads", from the expected rates. Then the verdict
  sentence, then "10 of 50 possible launches lose money."
- **Five figures.** The last three follow the levers and show both rates at the low guess, and both at the high guess.
- **Main picture: 50 launches** on one money line, red left of break even, blue right of it. Piles
  start at break even, so a loss never sits on the wrong side. The line ends where 9 in 10 fit;
  the rest pile up at "$40,000 or more". A bracket marks where 8 in 10 land.
- **Play them one by one:** one launch every 0.8 seconds, with its rates and sales, until stopped.
- **Four levers:** click rate, purchase rate, price, cost of one sale. The two rates show the low
  to high part. "Back to your plan" undoes them. Nothing is saved.
- **What moves the result most:** each lever a fifth lower and higher, the largest first. Rows change places when the order changes.
- **Before you spend:** only risks that apply, as in plan 3.

| Case | What changes |
|---|---|
| Goal is to be known | Heading is people reached; the money comes second |
| Each sale must cost less than a target | Heading is the cost per sale; the line is cost per sale with the target marked |
| No cost of one sale entered | Launches show sales; no break-even line; a link to enter the cost |
| Sign-ups instead of sales | The same page in sign-ups |
| No views | "The ads did not run", why, and what to change. No picture |
| No red dot, but some of the 5,000 launches lose | "Fewer than 1 in 50 possible launches lose money" |
| Several campaigns | "All ads" first, then one button each. Levers appear for one campaign |

### Feed: what happened, day by day

- **Heading:** "Three in four people who saw the ad had seen it by day 8".
- **Main picture: replay.** Play, pause and a day slider move everything together: people reached
  against everyone who could be, first views against repeats, a table by age, and views, spend
  and expected sales so far. Seven seconds for four weeks. The run does not record the chance
  behind each view, so expected sales are spread evenly over the views, and the page says so.
- **Three visits** from the run. Choosing one moves the slider to its day. Harmful posts stay
  covered. The page says that wording is not simulated.
- A run longer than four weeks says that four were simulated and the rest is scaled up.

### Marketing: who saw it, how often, who acted

- **Main picture: the crowd.** Every simulated person is one dot. Four questions regroup the same
  dots: who saw the ads, how often, which ages, who acted. The answer is written above. One
  person can be followed through all four.
- "Did the ads cause the sales?", "Plan a real test" and "Beside harmful posts" stay as in plan 3.
  Where the ad-free group and those who had a chance to see an ad differ (88 and 87), both are named.

### Evidence: how far can I trust this?

- **Heading** names what matters most, here "Your guesses matter far more than luck in the simulation".
- **Main picture:** the 50 launches above the saved runs of the same plan with other seeds. With
  fewer than three it says so and offers another run. The page says that steady is not the same as right.
- Inputs with their sources, moderation steps and what the run can't tell you, as in plan 3.

### Compare: which plan leaves more, and how often?

- The same 50 launches under both plans, one row each, on one scale. "Play them one by one" joins
  each launch to its partner. The heading counts them: "Twice the budget leaves more in 40 of 50".
- The table of differences stays. A larger budget is called a best case until ad fatigue exists (plan 5).

### Runs, setup, progress, Preferences

- **Runs** gets one bar per run on a shared money scale: where 8 in 10 launches land, the expected
  result, and how many of 50 lose money. Runs saved before this say "Not worked out".
- **Setup, review, progress and Preferences** keep their layout and take the new colors. Setup says
  beside the guesses how they are read.

## 6. Look

| Token | Light | Dark | Used for |
|---|---|---|---|
| `--bg` | `#f4f6fd` | `#0d1030` | Page |
| `--surface` | `#ffffff` | `#151a42` | Fields, player, cards in a visit |
| `--well` | `#e4e9fa` | `#1c2250` | Hover, empty cells |
| `--line`, `--edge` | `#ccd4ee`, `#68729e` | `#2b3266`, `#727dba` | Dividers; borders of controls |
| `--ink`, `--soft` | `#11163a`, `#4d567f` | `#eef1ff`, `#abb4dc` | Text, and "now" in charts |
| `--accent`, `--on-accent` | `#2a4fc4`, `#ffffff` | `#9bb8ff`, `#0d1030` | Main button, links, focus |
| `--s0` | `#7680aa` | `#7a86bf` | Saw no ads |
| `--s1` to `--s4` | `#93adf0` `#5479e0` `#2a4fc4` `#10256e` | `#3a55b4` `#5f82ec` `#9bb8ff` `#e0e9ff` | Fewer to more ads |
| `--gain`, `--loss` | `#3a62d6`, `#c42a3c` | `#5f82ec`, `#f0566a` | Launches that make or lose money |
| `--ck` | `#d9600a` | `#f0a04b` | Clicks, and "our assumption" |

- Red means a loss and nothing else in a chart. Amber means a click or an assumption of ours. Color is never the only sign.
- Schibsted Grotesk stays, larger in headings. Numbers have equal widths. Sentence case.
- No cards around sections: space and thin lines group them. The app follows the computer's theme.

## 7. Motion

Rules from Emil Kowalski's design-engineering skill, applied to what is on screen:

| What moves | Why | How |
|---|---|---|
| Dots regroup (Marketing) | Shows the same people in a new order | 850 ms, `cubic-bezier(.77,0,.175,1)`, settling left to right within 200 ms. A new question redirects them at once |
| Launches shift (levers) | Shows what the lever did | 200 ms, `cubic-bezier(.23,1,.32,1)` |
| Rows change places | Keeps track of a row | 260 ms |
| Replay | Time is the data | 260 ms a day, even speed |
| One by one | Shows chance as separate outcomes | 800 ms each; 1 second on Compare |
| Main picture opens | Draws the eye once | Once per page and visit: 500 ms at most on Summary and Evidence, 1.6 s on Marketing, 7 s on Feed with a pause button |
| Buttons, menus, drawers | Feedback | As already built: press to 97%, under 300 ms |

- **Never:** counting-up numbers, loops, motion on scroll, hover effects without a purpose.
- Changes made by keyboard are instant. With reduced motion everything is instant, the replay
  still steps day by day when asked, and nothing starts by itself.
- Dots that move help people follow a change ([Heer and Robertson 2007](https://idl.uw.edu/papers/animated-transitions)).
  Showing chance as single outcomes helps them judge it ([Hullman and others 2015](https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0142444),
  [Fernandes and others 2018](https://mucollective.northwestern.edu/project/uncertainty-bus)).
  Those studies tested other charts, not these.

## 8. What the server adds

The engine and `RunConfig` do not change. The browser formats and lays out; it works out no result.

| Part | Change |
|---|---|
| `socio_sim/scenario/launches.py` (new) | 5,000 fixed, evenly spread launches: click rate, purchase rate, luck in the number of sales. No random numbers, so the same plan always gives the same 50. Several campaigns share a launch's luck |
| `GET /api/runs/{id}/what-if` | Takes `price` and `cost` as well. Returns the 50 launches with their rates and sales, where 8 in 10 land, the share that loses, and what each lever does a fifth lower and higher |
| `Report.people`, `CampaignReport.exposure` (new) | Everyone simulated (up to 3,000) instead of 300, with ads seen, clicks and purchases for each campaign. Replaces `Report.crowd` |
| The same, by day | Views, first views and spending, and by age how many had seen it and views so far |
| `Headline` | Where 8 in 10 launches land and how many of 50 lose money, for Runs |
| `GET /api/runs/{id}/against/{other}` (new) | Both plans' launches in the same order, and in how many the other plan leaves more |

`Report.version` stays 1: no release has written one. The page asks at most once per drawn
frame, and only the latest answer counts.

## 9. Accessibility, speed and checks

- WCAG 2.2 AA, by automated scan in both themes at 1440 and 320 pixels, and by scripted keyboard
  use. Every canvas and chart has a text summary and a table. The replay can be paused.
- Screen readers hear the answer to a question and the result when a lever is let go, not every step.
- 3,000 dots move at 60 frames a second on the owner's computer. If not, they jump.
- Python tests hold the launches to the evidence: 24.96% below low and 25.02% above high for the
  trail shoe, and 10, 17 and 25 of 50. They also cover a low guess of 0%, three equal guesses and
  guesses near 100%.
- The mockup passed 63 checks: 27 of use, and 36 of fit and accessibility over six pages, three
  widths and two themes. No one using assistive technology has tried it, and no user has been
  observed with it.

## 10. My calls, open to correction

1. The dots show money left, not sales, whenever the cost is known.
2. Click and purchase rate are drawn independently. If both were always good or bad together, 13 instead of 10 would lose money.
3. "How often" leaves Feed: it is Marketing's question.
4. Repeat runs move from Summary to Evidence.
5. Lever ranges: rates from 0 to 1.75 times the high guess, price and cost from half to one and a half times what was entered.
6. The mockup's theme button does not ship. Preferences has it.
7. Finished pages are recolored first, then the remaining ones are built in the new look.

## 11. Not in this design

Traits, segments and positioning (plan 3b), pictures (plan 4), ad fatigue and audience growth
(plan 5), Money and Financials (plan 6), and a feed with post wording.
