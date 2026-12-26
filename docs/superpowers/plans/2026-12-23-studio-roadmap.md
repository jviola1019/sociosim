# SocioSim Studio roadmap

**Spec:** [studio redesign](../specs/2026-12-23-studio-redesign-design.md) and its
[control catalogue](../specs/2026-12-23-control-catalogue.md), approved 2026-12-23.

The spec covers seven parts that can each ship alone, so each gets its own plan,
branch and pull request. Plans 1, 2, 2b, 3 and 4 are written in full. The others are
written when the plan before them lands, because their exact interfaces depend
on it.

| Plan | Delivers | Spec phase | Status |
|---|---|---|---|
| [1 Foundation](2026-12-23-studio-01-foundation.md) | Existing fixes committed; FastAPI server with today's behaviour | 0, 1 | Merged 2026-12-24 (PR #11) |
| [2 Engine and scenarios](2026-12-23-studio-02-engine-and-scenarios.md) | Fair ad pricing, even spending, summed sales, a scenario file you can run, the "no dead controls" test | 2 | Merged 2026-12-24 (PR #13) |
| [2b Owner decisions](2026-12-24-studio-02b-owner-decisions.md) | Licence, sourced click rates, assumed numbers listed, stricter files, a folder and a time estimate per run | 2 | Merged 2026-12-24 (PR #14) |
| [3 Interface](2026-12-24-studio-03-interface.md) | React guided setup, result tabs, a simple feed, Preferences and currency, stop, drafts, edit and run again, storage migration | 3 | [Mockup](../specs/mockups/2026-12-24-studio/README.md) approved 2026-12-24, [new look](../specs/2026-12-25-new-look-design.md) approved 2026-12-25. Merged 2026-12-26 (PR #16) |
| [4 Pictures and feed](2026-12-26-studio-04-pictures-and-feed.md) | One fixed data folder first. Then a scrolling feed of post cards with text, a generated picture for every product and rival, a lettering check, ad cards | 4 | [Mockup](../specs/mockups/2026-12-26-feed/README.md) and plan approved 2026-12-26, being built on `feat/studio-04-build`; the old page at `/old` and its routes are deleted once this feed works |
| 3b People, segments and positioning | Gender, income, education, job, family and area for each person; who buys more; "Who to target" with four checks; positioning | [Its own design](../specs/2026-12-24-people-segments-positioning-design.md) | Design approved 2026-12-24; plan written after 4 lands |
| 5 Audience growth | Monthly model, behaviour and recovery tests, pre-registered history test | 5 | After 3b |
| 6 Financials | Linked statements, viability, low, expected and high cases, spreadsheet export | 6 | After 5 |
| 7 Documentation | README, architecture, developer questions, models, financials | 7 | After 6 |

## What each plan hands to the next

| From | Hands over | Used by |
|---|---|---|
| 1 | `create_app(state)` and its routers; `tests/live_server.py` | 3, 4 |
| 2 | `Scenario` (one definition per control), `compile_scenario`, `real_size_results` | 3 builds the form from it; 5 projects from it |
| 3 | TypeScript types from the server's models; scenario, draft and preference storage | 4, 5, 6 |
| 4 | The feed in the report; pictures for each product and rival; the data folder | 3b fits posts to each person's traits |
| 3b | One purchase multiplier per person; the four checks | 5 grows the audience by group |
| 5 | Monthly people and sales per product | 6 |

**A control is added to `Scenario` in the same commit as the result it changes.**
So product cost, the goal, "Worth it if", run sizes and the repeat check arrive
with the screens that show them (plan 3), campaign text
with the feed (plan 4), start month and season with the
monthly model (plan 5), and start-up costs, loans, tax and payment days with the
statements (plan 6). This keeps the "no dead controls" test true at every step.

## Decisions due at the start of later plans

| Plan | Decide with the owner |
|---|---|
| 3b | Nothing is open. A newer household file from the owner helps, but nothing waits for it |
| 5 | How ads wear out, because today's engine gives a doubled budget slightly more than double the sales |
| 5 | The three public companies, periods and pass threshold, committed before any result is computed |

**Decided on 2026-12-26 for plan 4:** the small lettering check of 31 MB; the old page and its 178 MB of stock
pictures are deleted at the end of plan 4; a new scene around the user's own photo is part of plan 4.

**Decided on 2026-12-24 for plans 3 and 3b:** the mockup and the design for people,
segments and positioning are approved. Run sizes are 300, 1,000 and 3,000 people, with
1,000 as the default. All three changes in section 16 of the design are accepted. Plan 3b
was to come right after the interface; on 2026-12-25 the owner put plan 4 before it.

## What plan 3 must add on the server

Done in plan 3: the server lists the controls, checks a plan, runs it, stops it and
reports progress. Runs saved before plan 3 open as one read-only page of text, because
they hold results and no plan. The old page still shows them in full.

## Spec coverage

| Spec section | Plan |
|---|---|
| 4 Architecture | 1 (server), 3 (interface, storage), 4 to 6 (core modules) |
| 5 Guided setup; catalogue 2, 3 and 5 | 2 (definitions), 3 (screens) |
| 6 Results; catalogue 6 | 2 (new figures), 3 (tabs) |
| 7 Feed, 8 Images | 4 |
| 9.1 Audience: ad pricing and summed sales | 2 |
| 9.1 Audience: monthly model | 5 |
| 9.2 Statements | 6 |
| 10 Tests: Controls, Currency (engine part), Summed sales | 2 |
| 10 Tests: Currency (display), Arithmetic, Behaviour, Recovery, Plausibility, History | 3, 6, 5 |
| 11 Accessibility and motion | 3, then every screen after it |
| 12 Documentation | 7; each plan keeps CHANGELOG, HANDOFF and SECURITY current |

## Changes from the approved catalogue

Found while planning. Each needs the owner's agreement, given by approving plan 2.

| Control | Catalogue | Plan | Reason |
|---|---|---|---|
| Attribution window | Keep, in days | **Retire** | The simulator has 99.9% of ad sales land within a day, so 1 day and 30 days give the same answer |
| Degree exponent, rewire chance | Scenario file only | **Retire** | The two connection styles do not use the first, and "Do friends know each other?" sets the second |
| "How alike are connected people?" | Keep | **Retire** | Moved harmful views by half a percentage point; owner's decision of 2026-12-24 |
| Exploration | Scenario file only | **Retire** | Its effect was too weak to detect, so it would fail the "no dead controls" test |
| "Custom" connection style | One of three choices | **Drop** | The connection fields can be changed under either of the other two styles |

All of them still load from old saved runs.
