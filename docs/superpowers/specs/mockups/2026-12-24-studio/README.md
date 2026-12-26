# SocioSim Studio: clickable mockup

This is what the finished product should look and feel like. It is for review
before any interface code is written. It is not the product, and none of its code
will ship.

**To open it,** open `index.html` in a browser. It needs no server and no internet.
What you type stays in that browser. **Preferences** has a button to reset it.

**Since 2026-12-25** the results, the runs list, Compare and all colors follow the
[new look](../2026-12-25-look/README.md). Setup and Preferences keep the layout and wording here.

**Built on 2026-12-25:** Runs, Compare, setup without Money, and Preferences. The rest comes with the plans named below.

## What to look at

| Page | What it shows | Built in plan |
|---|---|---|
| Runs, Compare | Start from an example, reopen or compare past runs, undo a delete | 3 |
| 1 Product | What you sell, with a live preview of the ad | 3, pictures in 4 |
| 2 Audience | Who could see it, with a crowd that changes as you choose | 3 |
| 3 Advertising | Budget, words, and low, expected and high guesses | 3 |
| 4 Money | Cash and costs; can be skipped | 6 |
| 5 Review and run | Every choice in plain words, run size, progress, stop | 3 |
| Summary | The verdict, five figures, and what would have to go wrong | 3 |
| Feed | What one simulated person saw, visit by visit | Simple in 3, full in 4 |
| Marketing | From audience to sales, how often people saw the ad, planning a real test | 3, the year ahead in 5 |
| Who to target, Positioning (in Marketing) | Which group to aim at, if any, and why buyers should choose you | 3b |
| Groups (in Audience), Positioning (in Product) | Who buys more, and the four sentences behind your position | 3b |
| Financials | Profit, balance and cash flow, by month or year | 6 |
| Evidence | Where each figure comes from, and the checks behind it | 3 |
| Preferences | Currency, theme and motion. Never changes a result | 3 |

Things worth trying: leave a price empty and press Next, change the currency after
entering a price, stop a run, drag the two rates on the Summary, select a figure
with a dotted underline, compare groups by income under Marketing, and make the window as narrow as a phone.

## Which numbers are real

**From real runs of the simulator.** The trail shoe example
(`examples/scenario_trail_shoe.json`, seed 42, 300 simulated people) gives every
figure on Summary, Marketing and Evidence that is not marked **Sample**. The crowd,
the three feed visits and the event list are that run's own people and events. The
other runs in the list and the seed comparison were run the same way.

**Worked out in the page.** The rate sliders and the test planner. Halving a click or
purchase rate halves ad sales, which extra runs confirmed, so they need no new run.

**Not real yet.** Anything marked **Sample**:

- Groups by gender, income, education, job, family and area. The simulator does not have these traits yet.
  The spending behind them is real (US Bureau of Labor Statistics). That buying follows
  it is our assumption. Groups by age and interest come from the real run.
- The ratings on the positioning map are made up.
- The audience over a year uses made-up rates, only to show the layout.
- The financial statements balance in every month, but their future months rest on
  those same made-up rates.
- The words of the posts in the feed. Who posted, the order and the likes are real.

Simulated results are not measurements of real people. The 5% purchase rate is our
own assumption and has no source.

## Files

| File | Holds |
|---|---|
| `index.html`, `style.css` | The page and its look, in light and dark |
| `app.js` | Moving between pages, preferences, menus, the crowd |
| `setup.js`, `results.js` | The setup steps; the results |
| `groups.js` | Who to target, and positioning |
| `model.js` | The sums. `node model.js` checks that every month balances |
| `data.js` | People, visits and events copied from the real run |

**Pictures** were drawn on the owner's computer on 2026-12-23 with FLUX.2 klein 4B
and Z-Image-Turbo (both Apache 2.0). They stand in for the pictures plan 4 will draw.

**Font:** Schibsted Grotesk, under the SIL Open Font License in
`assets/SchibstedGrotesk-OFL.txt`. This copy was changed: commas, points, colons,
semicolons and percent signs no longer take the full width of a digit in tables.

## Checks on 2026-12-24

All 13 pages passed the automated accessibility scan (axe) in light and dark, at
1440 and 390 pixels wide, and in light at 700. Nothing overflowed at 320 pixels or
with widened text spacing. The keyboard reached every control with a visible
outline, and 63 scripted interactions worked.

Not done: a review with a screen reader, or with people who use one. No claim of
ADA or full WCAG conformance is made.
