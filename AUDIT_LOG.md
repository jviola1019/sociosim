# SocioSim Audit Log & Issue Ledger

Branch: `feat/audit-p0-p1`. Severity: P0 blocking · P1 serious · P2 important · P3 polish.
Status: OPEN / IN-PROGRESS / DONE (with commit) / DEFERRED (-> HANDOFF.md).

## Session 2026-12-26: pictures and feed, plan 4

Branch `feat/studio-04-build`. Decisions made on the way are listed in the pull request.

| ID | Sev | Issue | Fix | Status |
|----|-----|-------|-----|--------|
| ST4-01 | P2 | Started from another folder, the studio showed no plans or runs (ST3-13 only explained it) | One fixed folder; what is in `out/` of the start folder is copied over once | **DONE** |
| ST4-02 | P1 | Found while planning ST4-01: `--cleanup` dropped the history of every run whose folder it did not find. With one history for all start folders it would have dropped runs that still exist | It forgets only the folders it has just deleted, tested | **DONE** |
| ST4-03 | P2 | Drawn pictures missed two of three marks set before the trial: 44 of 50 show the product rightly (45 needed), 14 of 50 have visible lettering (5 allowed), 10 of 10 requested words are right | No picture drawn on the person's computer is shown before they have looked at it and pressed "Use this picture" | **DONE**, the marks stay missed |
| ST4-04 | P2 | Found in the first browser run: "Use this picture", pressed while a photo was still being prepared, dropped the photo without a word | The button waits, tested | **DONE** |
| ST4-05 | P3 | On a phone, the dialog's close button lay half on the picture; in the dark theme the dialog had no edge | A background and an edge, tested in both themes | **DONE** |
| ST4-06 | P2 | Found in review: a scene waiting to be drawn, whose photo was deleted meanwhile, stayed first in the line forever, so nothing after it was drawn. One already being drawn was saved without its photo | It leaves the line and is not saved; two tests failed before the fix | **DONE** |
| ST4-07 | P3 | Found in review: the documents said no drawn picture shows without a click. The 51 photos that come with SocioSim were drawn too, and they do show | The documents say which pictures wait for a person, and where the 51 come from | **DONE** |
| ST4-08 | P3 | Found in review: nothing said that SocioSim's copy of a person's photo is deleted with the last plan or run that uses it | Said in `docs/usage.md` | **DONE** |
| ST4-09 | P3 | Found in review: the drawing program is checked when it arrives, not before every drawing | Stays, and `SECURITY.md` says so: whoever can swap that file can change SocioSim itself | **ACCEPTED** |
| ST4-10 | P3 | Found by the whole suite: two tests still asked the old page, one failed | One now tests the same on the studio, the other went with the page | **DONE** |
| ST4-11 | P3 | GitHub's `test` failed twice on `7cf95a8`, a commit of documents only: `test_every_page_prints_dark_on_white` looked before the browser had told the page about print view. It was also too weak: it passed with the redraw for print taken out, because the picture's width changes too. A real print was right all along | It waits for the redraw and looks at the color of the ink. It fails when the redraw is taken out | **DONE** |

**The owner's own data file, copied into a scratch folder:** 11 runs came over in 0.07 seconds, a second start copied
nothing, and the original and its earlier copy kept their SHA-256.

**The real drawing program, 2026-12-26** (RTX 3070 Laptop, 8 GB; a bottle and a rival's bottle, 300 people, two weeks):

| | Measured |
|---|---|
| The run alone | 20.9 s |
| Both products drawn, by themselves, after the run | 88 s, three drawings: lettering was found on the first |
| A run started while a picture was at 3 of 8 steps: first progress after | 0.21 s |
| That run | 18.1 s |
| The interrupted picture begun again by itself, and done after | 27 s |
| "Remove" right after a drawing | 0.1 s; Windows refused nothing, and the four pictures stayed |

**Final checks, 2026-12-26:**

| Check | Result |
|---|---|
| Every test, on commit `a618526` | 1,616 passed, 2 skipped, 2 failed (ST4-10); 95% of the code covered |
| Every test again, after the review's fixes, `42cb7c3` | 1,619 passed, 2 skipped, none failed; 95% covered |
| GitHub on `42cb7c3` | `test`, `controls`, `windows` and `interface` passed |
| GitHub on `7cf95a8` (documents only) | `test` failed on one test that looked too early (ST4-11); the other three passed |
| ruff, bandit, and the evidence, claim, secret and number scans | nothing found |
| `seed_protocol_eval.py --verify-committed`; the three locked fingerprints | unchanged |
| Known weaknesses in 22 packages | one, in a part of Pillow that SocioSim does not use; no release fixes it yet |
| Package built from the commit, installed into an empty environment | 5.4 MB, 51 photos |
| The installed studio, empty data folder, from the first click to the feed | first page after 0.4 s; no error; nothing asked from another address |
| The same with the drawing program: draw, look, "Use this picture", run | drawn in 31 s; the run gave the same figures as the one without |
| The same request and seed, drawn twice | the same picture, also for a scene around a photo |
| The lettering check and the drawing tests with the real models | 33 passed |

**The old page is deleted.** 178 MB of stock pictures, its page, routes and scripts, and 6 test files with it. What they covered, and
where that is tested now:

| Subject of the deleted tests | Now |
|---|---|
| Too many requests are stopped | `test_security.py`, and the answer 429 in `test_studio_api.py` |
| Host names written as IPv6; paths that lead out of the static folder; file types | `test_security.py` |
| A preset gives a working configuration | `test_presets.py` |
| Graphs that change during a run, and the block-model graph | `test_analytics.py`, `test_engine.py`, `test_graph.py`, `test_config.py`, `test_settings_sweep.py` |
| Each run gets a folder of its own | `test_run_cli.py` |
| Saving, listing, deleting runs; jobs; ids that don't exist | `test_storage.py`, `test_studio_api.py`, `test_studio_running.py` |
| The page in a browser, by keyboard, in both themes, with axe | every `test_studio_*.py` that opens a page |
| Every picture a page names is there | `test_post_words.py`, `scripts/wheel_qa.py` |
| Campaign editor, market presets, ad texts, research mode, comparing two runs side by side in one request, replay column, zero hold-out | nowhere: they went with the page. The studio has its own plan, ads and Compare |

A comparison with published targets stays in the command line. The stress settings stay in `presets.py` and are tested there.

The counts of 50 drawn pictures and 20 scenes around real photos are in
`docs/superpowers/specs/evidence/2026-12-26-pictures/`. Claude counted them; no person has.

## Session 2026-12-25: SocioSim Studio, plan 3

Branch `feat/studio-03-build`. 20 tasks; every decision made on the way is listed in the pull request.

| ID | Sev | Issue | Fix | Status |
|----|-----|-------|-----|--------|
| ST3-01 | P1 | The same plan and seed gave one fingerprint on Windows and another on Linux, though Evidence promises the same. Ad prices differed in their last digit | The random part of a price has 6 decimals; a test shifts the digit on purpose | **DONE** (`e487261`) |
| ST3-02 | P2 | Pressing a figure right after Escape did not open its explanation | The panel follows the key press, not the browser's later message | **DONE** (`e487261`) |
| ST3-03 | P2 | GitHub's `test` job was red from `c5b3826` to `30da090` and nobody looked, because local tests passed | Causes fixed (ST3-01, ST3-02 and two tests that depended on speed). GitHub's result is now checked after every push | **DONE** (`e487261`) |
| ST3-04 | P2 | A cell such as `x;=1+1` could become a formula where semicolons separate columns (automated security review) | An apostrophe in front, also after semicolons, tabs and line breaks | **DONE** (`e487261`) |
| ST3-05 | P2 | `docs/RELEASE.md` called the database "a local cache" and said to delete it. Plans exist only there | Never delete it; how to recover and go back | **DONE** |
| ST3-06 | P3 | The report was pale on white when printed from the dark theme | Colors set on the paper itself, tested in both themes | **DONE** (`30da090`) |
| ST3-07 | P3 | The studio showed about 4 minutes for 3,000 people; it takes 3.1 | 0.017 seconds per person and week instead of 0.02, tested against the table below | **DONE** |
| ST3-08 | P1 | Ads still never wear out, so a doubled budget looks twice as good (SM-2) | Said on Compare and in the limitations; the fix belongs to plan 5 | **OPEN** |
| ST3-09 | P2 | Nobody who uses a screen reader has reviewed the studio | Written in `docs/ACCESSIBILITY.md` | **OPEN** |
| ST3-10 | P2 | Found in review: removing a product also removed its campaigns, and the message named only the product | The page says what happens to them before and after; if none would be left, they all stay and advertise the first product | **DONE** (`d7426c4`) |
| ST3-11 | P2 | Found in review: a run of the old page and one of the studio could go at once and share the memory | One run at a time, wherever it was started | **DONE** (`d7426c4`) |
| ST3-12 | P2 | Found in review: a rate of "1.085" typed in a German browser was kept as 1085 | A rate that can be read two ways is questioned | **DONE** (`d7426c4`) |
| ST3-13 | P3 | Found in review: started from another folder, the studio looks as if everything were gone | An empty list says which folder is read | **DONE** (`d7426c4`) |

**The figures, worked out a second time.** A separate script took the raw events and entered numbers of
two plans (one product for six weeks in dollars; two products and campaigns in euros) and worked out 85
results without the studio's own sums: views, spending, reach, daily series, sales, what is left, break-even,
harmful posts. All agree. For the 50 possible launches it drew two million random launches:

| | Lose money, of 50 | 1 in 10 is below | 1 in 10 is above |
|---|---|---|---|
| Dollar plan: random draws, studio | 10.7, 11 | −$2,225, −$2,225 | $34,450, $34,900 |
| Euro plan: random draws, studio | 17.1, 17 | −€580, −€580 | €3,875, €3,948 |

**The three run sizes,** started through the studio's own server with nothing else running (16 threads, 15 GB),
trail shoe example, four weeks:

| People | Run twice to compare | Measured | Shown before | Shown now | Fingerprint |
|---:|---|---:|---|---|---|
| 300 | yes, same | 35 s | about 1 minute | about 1 minute | `2f6ff76adb23` |
| 1,000 | yes, same | 143 s | about 3 minutes | about 2 minutes | `aa9df32a9be1` |
| 3,000 | no, too large | 184 s and 192 s | about 4 minutes | about 3 minutes | `4d20171c2b90`, both times |

Expected sales from the ads were 195.9, 198.0 and 199.3: here the size of the run hardly moved them.

**Every page beside its mockup,** 1440 and 390 pixels wide, light and dark: 40 pairs. Nothing had to be fixed. What differs is
intended: results are as wide as setup (1,200 pixels, not 1,280) and have their own row of tabs; every result page has "Edit and
run again" and "Save report"; every picture has a table; Runs also shows starters and unfinished plans; Compare first lists what
is different; Evidence lists every input. Setup has no business name, kind of product, description, picture, headline, text,
start month, groups, positioning or money, because nothing uses them before plans 4, 3b, 5 and 6.

**Independent review.** One fresh reviewer read the branch, ran 528 of its tests and tried the plan's eight risks. ST3-10 to ST3-13
came from it; each fix began with a failing test. Two of its points were kept as they are: possible launches may sell more than their *average* number of clicks when nearly
every click buys, because clicks vary too; and the rounded price (ST3-01) changes the engine by a last digit, although the plan
asked for no change. Small points left for later are listed in the pull request.

**SocioSim killed in the middle of a run** (the real program, in a folder of its own, at 11%): the page said "SocioSim isn't answering.
Trying again.", and after a new start "SocioSim was closed during this run, so it was not finished. Your setup is kept." The setup was
there, and no half-finished run was listed.

**Checks.**

| Check | Result |
|---|---|
| GitHub, commit `e487261`, run 51857459058 | `test`, `controls`, `windows` and `interface` passed; coverage 95.03% (85% needed) |
| pip-audit, `npm audit` | No known vulnerabilities; 0 |
| Every test on the owner's computer, commit `d7426c4` | 1,236 passed, 1 skipped, 1 failed; coverage 95%. The one that failed gave a real run 5 seconds on a busy computer. It now waits up to a minute, and passes even with a save slowed by 7 seconds |
| Interface tests, types | `node --test`: 80 passed, 0 failed; `tsc` clean |
| Rebuilding the page | No difference from the committed one |
| Seven scans (evidence, claims, secrets, numbers, assets, ruff, bandit) | All 0 |
| `seed_protocol_eval.py --verify-committed` | `committed artifact verification: OK` |
| Package built and installed without Node | `wheel_qa.py` passed; the studio opens from the installed package |
| Announcements for screen readers | The test fails when the ten seconds are cut to eight |

## Session 2026-12-24: studio mockup, planning check and segment tests

Documents and mockup only. No product code changed.

| ID | Sev | Issue | Fix | Status |
|----|-----|-------|-----|--------|
| SM-1 | P2 | The studio design, catalogue and roadmap held wrong or dead figures | Corrected; list in section 16 of the studio design | **DONE** (`07ee19f`) |
| SM-2 | P1 | A bigger budget looks as good as a small one, because ads never wear out in the engine | Written down; the screen will say so. The fix belongs to studio plan 5 | **OPEN** |
| SM-3 | P1 | Age and interests never change who clicks or buys, so a "best group" from a run is luck | Four checks before a group is named, agreed with the owner; built in plan 3b | **OPEN** |
| SM-4 | P2 | People have no gender, income, education, job, family or area, though spending differs by them | All six tested and agreed with the owner; built in plan 3b | **OPEN** |

SM-3, measured on the trail shoe example: 16 runs of 300 people and 3 of 1,000.

| Question | Result |
|---|---|
| Differences in click chance explained by age, by interest | 0.07% (p = 0.38), 0.10% (p = 0.57) |
| Best group by counted clicks, 300 people | 97% above average in its own run (median), 2% below in the others; 11 winners in 16 runs |
| 13 separate tests, no correction | A false alarm in 48% of 400 shuffled sets |
| The proposed check | A false alarm in 4.5% of 400 shuffled sets, and in 0 of 19 real runs |

SM-4, US Consumer Expenditure Survey 2025, nine kinds of spending, 54 tests with Holm's
correction at 5%: groups differ by income and education in 9 of 9, family 9, job 8, age 7,
area 5.

SM-4, all traits together, 19,560 households from 2015
([method and output](docs/superpowers/specs/evidence/2026-12-24-traits/README.md)):

| Question | Result |
|---|---|
| Kinds of spending where the trait passes the rule in all four versions of the data, of 8 | Family 8, income 7, education 5, job 5, age 5, area 2, gender 0 |
| Gender, tested directly | Passes for footwear among people living alone (1.33 times) and for ad clicks (1.43 times) |
| Rule tried on 320 shuffled copies | 0 passes; 676 of 12,800 single tests fell below 5% |
| Same tests in R | Same F values |
| Separate gaps multiplied, against real spending of one combined group | 5.47 against 2.22 times average; the joint model says 2.28 |
| Closer to the 2025 tables than "everyone the same" | 24 of 25 without area; area 1 of 5, because the definition of rural changed |

## Session 2026-12-24: owner's decisions after studio plan 2

| ID | Sev | Issue | Fix | Status |
|----|-----|-------|-----|--------|
| OD-1 | P2 | The package said MIT, but there was no licence file | `LICENSE`; the wheel check fails without it | **DONE** (`d125391`) |
| OD-2 | P1 | The 1.2% default click rate had no source, and categories used Chinese display ads from 2013 | Median rates of 15 US Facebook campaigns from 2015 | **DONE** (`a404ee3`) |
| OD-3 | P1 | Results did not say which numbers the tool had assumed | Listed with every result | **DONE** (`33ab89d`) |
| OD-4 | P2 | A missing currency was read as US dollars, odd connections were rounded, and one control did almost nothing | Refused, refused, removed | **DONE** (`70ddc90`) |
| OD-5 | P2 | A second scenario run replaced the first one's results | A folder for every run | **DONE** (`ee2a003`) |
| OD-6 | P3 | Nothing warned of a long run | Expected time and memory before it starts | **DONE** (`ee2a003`) |
| OD-7 | P3 | Two checks on normal sales repeated the entered number | They count what the simulation sells | **DONE** (`17b0ad3`) |
| OD-8 | P2 | `controls` and `windows` could fail without blocking a merge | Required on `main`; read back: `test`, `controls`, `windows`, up to date before merging | **DONE** (GitHub setting) |
| OD-9 | P2 | Found in review: a folder named with `--out` was overwritten; "1e+04" for large audiences; what is assumed for rivals was not listed; the study's campaigns were not called large | Fixed | **DONE** (`9673329`) |
| OD-10 | P3 | Found in review: two campaigns for one product each count its normal sales | No printed figure adds them up; written down in `KNOWN_LIMITATIONS.md` | **KEPT** |

OD-6, runs of the example at other sizes on one computer (16 threads, 15 GB).
"Twice" means the run was repeated to check it, as the command does up to 2,000
people. Tests ran beside some of them, so times are on the high side:

| People | Weeks | Twice | Seconds | Peak memory |
|---:|---:|---|---:|---:|
| 100 | 1 | no | 2.5 | 133 MB |
| 300 | 1 | no | 7.4 | 153 MB |
| 1,000 | 1 | no | 25.3 | 241 MB |
| 300 | 4 | no | 22.5 | 254 MB |
| 3,000 | 1 | no | 57.2 | 457 MB |
| 1,000 | 4 | no | 86.9 | 615 MB |
| 10,000 | 1 | no | 199.6 | 1,204 MB |
| 1,000 | 1 | yes | 43.1 | 305 MB |
| 1,000 | 4 | yes | 193.2 | 879 MB |

10,000 people for 4 weeks was not timed; the warning's 13 minutes and 4.8 GB are
worked out from the runs above. 2,001 people take about half as long as 2,000,
because only runs of up to 2,000 are run twice.

OD-7, found on the way: the simulation counts normal sales only among people the
campaign is aimed at. Over 16 seeds it sold 111.9 against 110.2 expected with the
default ages, and 120.8 against 120.0 with all ages. Behaviour kept, written down
in `KNOWN_LIMITATIONS.md`.

New checks were tried against broken code: with normal sales switched off, all
three normal-sales checks failed.

Full checks:

```text
17b0ad3  tests: 68/68 jobs, 687 passed, 0 failed, 1 skipped   lint 0   5 scans 0   (before the review; see below)
d51da0d  tests: 68/68 jobs, 698 passed, 0 failed, 1 skipped   lint 0   5 scans 0   (final code)
```

The seed study was reproduced on both commits (`committed artifact verification:
OK`). A wheel built from a clean clone of `4c0a7f7` passed `scripts/wheel_qa.py`
and holds the licence.

In the check of `17b0ad3`, `tests/test_lens.py` did not run: Python stopped with
`TypeError: 'frame' object is not callable` inside its own `pathlib` while pytest
was loading the file. The 6 tests passed in all 12 repeats and in the final check.
The cause is not known.

CI on `d51da0d` passed: `test`, `controls` and `windows`, run 51656371243.

## Session 2026-12-24: studio plan 2, engine and scenarios

| ID | Sev | Issue | Fix | Status |
|----|-----|-------|-----|--------|
| ST2-01 | P1 | Equal ad offers always went to the first campaign in the list, and the price paid did not depend on the market | Market price per thousand views, highest price per campaign, ties settled by seeded chance (scenario files) | **DONE** (`e8d2308`) |
| ST2-02 | P2 | A budget was spent as fast as people came by | Even spending over the campaign's length | **DONE** (`a60a695`) |
| ST2-03 | P2 | Sales without ads could not be entered | Normal weekly sales as an input | **DONE** (`c0f1ce7`) |
| ST2-04 | P2 | One run counts a handful of ad sales, mostly luck | Known chances summed beside the counts | **DONE** (`36f0360`) |
| ST2-05 | P2 | Several settings could change nothing without anyone noticing | `tests/test_controls_live.py`, its own CI job | **DONE** (`3191668`) |
| ST2-06 | P1 | Found in review: an entered click rate of 4% came out as 3.1% for people who had not tired | The entered rate is now the average person's | **DONE** (`b3a9258`) |
| ST2-07 | P2 | Found in review: "no simulated person matches" was shown when all who matched were in the ad-free group | Its own reason | **DONE** (`b3a9258`) |
| ST2-08 | P2 | Found in review: the scenario command left out the run report, so 21 controls moved nothing it showed; `results.json` had no currency; an unspent budget had no explanation; ad sales did not say they come on top of normal sales | Report saved, currency added, both lines added | **DONE** (`b3a9258`) |
| ST2-09 | P3 | The usage page listed 23 of 32 command line options | All listed; a test keeps it so | **DONE** (`5aa6144`) |

New tests were checked against deliberately broken code: two controls cut off
from the engine, the old click rate, and results matched to the wrong campaign.
Each break made its test fail.

Full checks:

```text
139dc13  tests: 65/65 jobs, 598 passed, 0 failed, 1 skipped   lint 0   5 scans 0   (tasks 1 to 6)
2116d1e  tests: 66/66 jobs, 618 passed, 0 failed, 1 skipped   lint 0   5 scans 0   (task 7)
5aa6144  tests: 67/67 jobs, 620 passed, 0 failed, 1 skipped   lint 0   5 scans 0   coverage 94% (gate 85%)   (before the review)
b3a9258  tests: 68/68 jobs, 672 passed, 0 failed, 1 skipped   lint 0   5 scans 0   (final code, with the controls test)
```

CI on `b3a9258` passed: `test`, `controls` and `windows`, run 51547408700.

```text
wheel QA passed: socio_sim-0.1.0-py3-none-any.whl (96 registered assets verified)   (built at 5aa6144)
```

Measured on the way: "How alike are connected people?" moves harmful views by
about half a percentage point from 0% to 80%, and in the expected direction in
19 of 24 paired runs. The planned check passes; the control is weak.

## Session 2026-12-24: deferred maintenance (from main @ 090337c)

`main` is green after the plan 1 merge: run 51533830426, success on the exact
merge commit.

| ID | Sev | Issue | Fix | Status |
|----|-----|-------|-----|--------|
| DM-1 | P3 | A public `--bind` without its settings ended in a traceback | The reason is printed; exit code 1 | **DONE** |
| DM-2 | P3 | `--bind ::1` was listed as a local address but could not start | IPv6 socket; brackets in the printed address | **DONE** |
| DM-3 | P3 | The security layer passed websocket requests through unchecked. No route or installed package handles them, so nothing was reachable | Refused before any route | **DONE** |
| DM-4 | P2 | Windows-only behaviour (ports, Ctrl+C, file names, uploads, locks) was never tested in CI | `windows` job in `ci.yml` | **DONE** |
| DM-5 | P3 | GitHub actions targeted the retired Node 20 | checkout 7.0.1, setup-python 7.1.0, upload-artifact 7.0.2, pinned by commit | **DONE** |
| DM-6 | P2 | setuptools stops accepting `license = {text = ...}` after 2027-02-18, which would break every build | `license = "MIT"`, setuptools 77 or later | **DONE** |
| DM-7 | P2 | The licence inventory left 46 of 69 packages blank | Reads `License-Expression` and classifiers too, and names packages that state none | **DONE** |
| DM-8 | P3 | Three appeal rates sat in the code with no recorded assumption | Named and recorded; outputs unchanged | **DONE** |
| DM-9 | P3 | An example command used `qwen2.5:3b`, whose licence is research-only | `qwen2.5:1.5b` (Apache-2.0) | **DONE** |

New tests were checked by breaking a copy of the code on purpose: two ways of
skewing the ad and ad-free groups, a different prior in `prob_diff_positive`,
and a reviewer that ignores its accuracy setting. Each break made its test fail.

Full check on a separate checkout, with the newest package versions, as CI
installs:

```text
07982a6  tests: 59/59 jobs, 554 passed, 0 failed, 1 skipped   lint 0   5 scans 0   coverage 93% (gate 85%)
```

Accepted, no change: Uvicorn's own answer to an unreadable request is a plain
400 without our security headers; it carries no content from the application.

Open, needs the owner: the package says MIT, but the repository has no
`LICENSE` file.

## Session 2026-12-23: studio plan 1, server foundation

| ID | Sev | Where | Finding | Fix | Evidence | Status |
|----|-----|-------|---------|-----|----------|--------|
| ST1-01 | P1 | `api/static_files.py` (before: `web/app.py`) | `/static///host/share/x` was resolved on disk first; on Windows that signs in to the named host with the user's credentials, and any web page can send the request | Only plain names are looked up | `test_static_path_never_looks_outside_the_folder`, 8 cases failed before, pass after | **DONE** (`a2afc6b`) |
| ST1-02 | P2 | `api/guard.py` (same fault in the old server) | A refused upload was answered and closed while still arriving; Windows clients saw a dropped connection. Old server: 4 of 42 repeats | Discard the rest of the upload first, 2 s at most | `test_the_answer_survives_an_upload_nobody_wanted`, failed before, passes after | **DONE** (`f1232f8`) |
| ST1-03 | P1 | `index.html` `#runBtn` | Spoken name "Execute simulation" does not contain the visible text (WCAG 2.5.3); CI red on main, run 49022383859 | Remove the hidden name | axe gate fails before and passes after with axe-playwright 0.1.10 and Chromium 161 | **DONE** (`dfe23b1`) |
| ST1-04 | P2 | CI, release, Makefile | The installed-wheel check imported the checkout, not the wheel | Run Python isolated (`-I`) | Clean environment on Windows: imported from `site-packages`, replay check passed | **DONE** (`dfe23b1`, `0dfcc9e`) |

Full checks, one process per test file, on a separate checkout of each commit:

```text
fb52c53  tests: 55/55 jobs, 494 passed, 0 failed, 1 skipped   lint 0   5 scans 0
2e1cd41  tests: 56/56 jobs, 496 passed, 1 failed, 1 skipped   lint 0   5 scans 0   (the failure is ST1-02, old server)
f1232f8  tests: 57/57 jobs, 528 passed, 0 failed, 1 skipped   lint 0   5 scans 0   (new server)
f1232f8  tests: 57/57 jobs, 528 passed, 0 failed, 1 skipped   lint 0   5 scans 0   (old server)
37dc66e  tests: 58/58 jobs, 531 passed, 0 failed, 1 skipped   lint 0   5 scans 0   (old server deleted)
0dfcc9e  tests: 58/58 jobs, 539 passed, 0 failed, 1 skipped   lint 0   5 scans 0   (newest package versions, as CI installs; coverage 93%, gate 85%)
```

Tried by hand on Windows 11 with Chromium at `37dc66e`, in an empty folder:

```text
second console: 1 ... Port 8791 is already in use, perhaps by another SocioSim window. Close it, or choose another port: --port 8792
quick run finished in 36 s; cards: 8 | seed 42, 106771 events, packs eu_dsa,ftc
report: 7811 bytes, "# SocioSim Run Report"
history: Hands-on try | count 1; reopened from history: ok
browser errors: []
Ctrl+C: "Stopped.", exit 0 after 1.4 s
```

Refused-upload tests repeated 42 times under load: old server 4 failed, new server 0.
The busy-port test also passes on Windows; CI runs it on Linux only.

One independent review of the whole branch: no critical findings. It asked for a
real Ctrl+C test (added: a separate process, a running simulation, a real
interrupt; it fails when the handler or the background thread setting is broken)
and for the output above to be recorded here.

## Session 2026-07-14/15: statistical-validity sweep + genuine aggregate match + release hardening

Two "errors" from the prior report closed, plus a whole-repo statistical audit
(user mandate: every model/output statistically validated, not only touched code).

- **Branch protection** (was 403 plan-gated): repo made public per explicit
  user decision; `main` now requires the `test` check (strict), no
  force-push/delete. Server-enforced. RELEASE.md updated.
- **Statistical-validity sweep** (`05603a7`), each fix with a reference + a
  closed-form/analytical property test: calibration_slope was an OLS slope,
  now the Cox/Van Calster logistic slope (=1 iff calibrated) via
  Newton-Raphson; hill_exponent used the k-th (self-including) threshold and
  returned +inf on tied tails, now the (k+1)-th threshold with correct term
  count and NaN safety; first_order_indices had a ~1/(samples-per-bin) bias
  floor, now ANOVA within-bin debiased; harmful_exposure CI bootstrapped the
  wrong estimand (per-agent mean vs the impression-pooled point estimate), now
  a ratio-of-sums cluster bootstrap; CUPED theta mixed ddof, now consistent;
  benjamini_hochberg now excludes NaN p-values from the family;
  implausibility_components guards tolerance<=0. Audit confirmed correct (no
  change): Wilson, Newcombe, two-proportion z, BH mask+q-values, MDE, KS,
  Saltelli S1/ST, ROC-AUC (tie-corrected), Brier, log-loss, ECE, clustering,
  assortativity, moderation/fairness/cascades.
- **Aggregate fit** (`eaf93b3`): the base model's honest I=6.03 misfit
  (published earlier) is addressed by genuinely history-matching the
  `aggregate_matched_prototype` profile to the SOURCE-VERIFIED targets, moving
  MODEL parameters only (no target/tolerance touched): new `cm`
  configuration-model graph generator (reaches the ~2.3 tail preferential
  attachment cannot) + degree-preserving triangle swaps for clustering +
  `diurnal_peak_shift` (verified Golder peak) + `campaign_ctr_multiplier`
  (verified iPinYou display CTR). Deterministic, replay-verified I=2.50 on
  seed 42; structural graph/temporal metrics in band; ad/appeal residuals from
  incompatible surfaces near the edge. All new config fields default to no-ops,
  so the locked `test`-profile determinism baselines are byte-identical
  (verified). Honesty guards intact; docs/AGGREGATE_FIT_FINDINGS.md rewritten.
- **CI**: pip-audit flagged a fresh setuptools advisory (build tooling, not a
  runtime dep) -- both workflows now security-update pip/setuptools before the
  audit (applies the real fix, not a suppression).
- Verified: 93% coverage, all suites incl. Playwright e2e + axe a11y; every
  gate (ruff/evidence/claim/secret/numeric-provenance/asset/bandit/pip-audit/
  license/wheel-QA) exit 0; clean-venv installed-wheel acceptance passes.

## Decisions (confirmed by product owner)
- **MC wiring:** Preview (single-run, within-run bootstrap CIs) + Research (N-replicate MC percentile CIs) modes.
- **Incrementality:** Add organic baseline conversion channel; lift = exposed_rate - holdout_rate. (Design validated by 2 background research agents before implementation.)
- **UI scope:** Full multi-route studio. Parallelize; maintain HANDOFF.md so work can resume at a token cutoff.

## Issue ledger

| ID | Sev | File:line | Issue | Fix | Test | Status |
|----|-----|-----------|-------|-----|------|--------|
| Q-MC | P0 | pipeline.py:48-52; run.py:55-91; web/app.py:256 | Default surfaces run 1 replicate; within-run bootstrap CIs mislabeled as "95% CI"; `run_replicates` never called outside tests | Wire MC; Preview+Research modes; provenance labels | MC-CI convergence; provenance presence | **DONE** (P1e) |
| Q-LIFT | P0 | ads/measure.py:47-56 | Holdout never converts -> lift = exposed_rate (tautology) | Organic baseline conversion channel | lift->0 under null; lift>0 only if exposed>baseline | **DONE** (P2) |
| Q-HILL | P1 | validation/targets.py:34-54 | degree_tail_exponent target never computed | Compute Hill exponent into observed | all-targets-in-observed | **DONE** (P1b) |
| Q-CI | P1 | analytics/report.py | "every aggregate has a 95% CI" false; precision/recall/appeal bare | Wilson intervals + relabel docs | CI presence per rate | **DONE** (P1c) |
| Q-PACK | P1 | policy/engine.py:26-29; packs/*.yaml | Schema lacks source_citation/legal_uncertainty/transparency_field/user_rights/human_review_required; no statute refs; EU 24h overstated | Extend schema; add citations; correct deadline framing; transparency exporter | pack-schema; transparency coverage | **DONE** (P3) |
| Q-PARAM | P1 | engine.py:35-44,312-317 | ~15 undocumented magic constants drive all outputs; never sensitivity-tested | Extract cited BehaviorParams; sensitivity sweep | determinism regression; sensitivity-rank | **DONE** (P1d+P4) |
| Q-PERF | P1 | engine.py:267-349; graph/metrics.py:23 | Per-agent Python loops + exact clustering -> standard profile impractical | Index recent posts by author; approx clustering n>2k; benchmark | perf budget | **DONE (row was stale; verified 2026-07-11)** — hot loop got the per-tick author index + O(k) pool sampling in a later sprint (CHANGELOG, replay-verified hash regen); `graph/metrics.py:13` `CLUSTERING_EXACT_MAX = 5000` switches to the NetworkX approximation above it; replicate-level parallelism exists via `run_replicates(workers=...)` |
| Q-TRAV | P1 | web/app.py:355-356 | Static-file path traversal (no containment) | resolve()+is_relative_to() | traversal returns 404 | **DONE** (P5a) |
| Q-CLAUDE | P2 | content/claude_adapter.py:54-91 | Prompt hardcodes TOPICS[0]/casual; cache key ignores topic/tick | Key by model/full prompt/topic/stance/tick; build prompt from generated item | cache-key uniqueness | **DONE** |
| Q-KINDS | P2 | logs/events.py:16-33 | policy_gap/follow/unfollow declared, never emitted; graph static (no churn) | Removed dead kinds + corrected spec (churn deferred) | dead-kinds-removed | **DONE** (P5b) |
| Q-REVIEW | P2 | moderation/workflow.py:106-157 | Reviewer ground-truth heuristic + uncited appeal magic | Document/expose params | reviewer convergence | **DONE** (2026-12-24): accuracy, delay and appeal-grant rate are settings; the three appeal rates left in the code are named and recorded as assumptions; `test_reviewers_are_right_as_often_as_the_setting_says`, `test_appeal_and_reversal_rates_match_the_recorded_assumptions` |
| S1 | P2 | web/static/app.js:79-84 | Presets are additive, not reset -> stale values persist across preset switches | Reset to defaults then apply overrides | preset-applies-clean-state | **DONE** (P6) |
| S2 | P2 | web/app.py:100-101 | SBM block_sizes hardcoded [500,500], ignores n_agents | Derive blocks from n_agents | sbm-respects-n | **DONE** (P5b) |
| S3 | P1* | engine.py:50-62 (UI) | No campaign-level marketing controls in UI (budget/bid/targeting/variants) | Add campaign editor feeding campaigns | campaign-editor roundtrip | **DONE (row was stale; verified 2026-07-11)** — the campaign editor shipped in P6/S9: web `#addCampaign` rows → `_normalize_campaign_specs` (bid/budget/segment/market/economics, per-field provenance, reserve-price validation) → `_campaigns_fn` → engine campaigns; exercised end-to-end by test_e2e_playwright + test_campaigns |
| S4 | P2 | UI | No n_replicates control (blocked on Q-MC) | Expose in Research mode | live-research-http | **DONE** (P6) |
| S5 | P3 | index.html:56; config.py:160 | tick_hours UI allows non-divisors of 24 -> validation error | Constrain to divisor select | n/a | **DONE** (P6) |
| S6 | P3 | engine.py:96; web | Classifier global-only; political base rate not exposed; homophily attr hardcoded | Optional per-category; expose political rate | n/a | **CLOSED** (2026-12-24): the approved control catalogue keeps one classifier setting for all categories and one definition of similar people (political side); harmful-post shares become controls in studio plan 2 (`harmful_shares`) |
| Q-CSS | P3 | web/static/style.css:1-4 | Header advertises aurora-mesh/tilt/spotlight/magnetic not implemented | Corrected comment to match implementation | n/a | **DONE** (P6) |
| Q-DOC | P3 | usage.md:9,99; ethics.md:28 | "110+ tests" (108); content_mode drift; "MC built in" overclaim | Correct docs | n/a | **DONE** |

\*S3 is P1 specifically for marketing/government usefulness scores.

## Session 2026-06-30: independent re-verification of PR #4 (`fix/p0-llm-cache-and-audit-hardening`, PR #5)

PR #4 was merged despite GitHub Actions showing `failure`; its remediation
report was treated as unverified per project policy and re-checked from a
clean `main` checkout. Full detail and evidence in `AUDIT_REMEDIATION_REPORT.md`
addendum.

| ID | Sev | File:line | Issue | Fix | Test | Status |
|----|-----|-----------|-------|-----|------|--------|
| R1-CI | P0 | `.github/workflows/ci.yml:16-30` | Full pytest run (incl. Playwright e2e test) executed before any step installed Chromium -> clean-runner CI failure, later gates skipped | Install Playwright browsers before the test step | `tests/test_ci_workflow.py` (workflow-ordering assertion) + GitHub Actions run `28481398083` green | **DONE** (`d8aea1f`) |
| R2-LLMCACHE | P0 | `socio_sim/content/llm_adapter.py:106-123` (pre-fix) | Cached `status=="blocked"` LLM response served verbatim on a later identical request (same adapter or fresh instance reloading the cache file); guard never re-checked; no degradation event | Branch on `cached["status"]` before the read path; never serve a blocked entry as content; deterministic degradation event with preserved reason codes; `_BLOCKED_GUARD_VERSION` is the only deliberate invalidation path | 9 new tests in `tests/test_llm_adapter.py` | **DONE** (`e0a96d4`) |
| R3-CALPROFILE | P1 | `socio_sim/web/app.py:139` (pre-fix) | `profile=="calibrated"` still accepted as a first-class public API value (only hidden from the UI dropdown, not gated behind migration) | Remove from `_PROFILES`; add `_migrate_legacy_profile` so only the migration path reaches `aggregate_matched_prototype` | `tests/test_web.py::test_calibrated_profile_not_publicly_advertised` + 2 more | **DONE** (`8975ee5`) |
| R4-ASSETQA | P2 | `scripts/asset_qa.py:135-146` (pre-fix) | Legacy-v3-reference allowlist incomplete (missed `BASELINE_AUDIT_SNAPSHOT.md`, `scripts/claim_scan.py`) -> gate failed locally despite correct asset migration | Widen allowlist; label snapshot doc as historical | re-ran `python scripts/asset_qa.py` -> pass, 92 records | **DONE** (`9a9c524`) |
| R5-COVERAGE | P3 | `.coverage` (tracked) | Generated coverage DB tracked in git, churns on every local run (already flagged, not fixed, in original report) | `.gitignore` + `git rm --cached` | n/a | **DONE** (`9a9c524`) |
| R6-EVIDENCEGRAIN | P1 | `socio_sim/data/evidence_registry.json`, `socio_sim/data/scenario_assumptions.json` (pre-fix) | 7 broad-category records, not per-numeric-default provenance; violates "no generic assumption record may stand in for dozens of unrelated numeric defaults" | Exploded `scenario_assumptions.json` into 64 individual entries (one `path`+`label`+`value`+`rationale` per decision-facing numeric default: 13 BehaviorParams fields, 9 category base rates, 2 classifier operating points, 15 RunConfig/graph/auction defaults, 4 profile-scale presets, 12 persona distributions, 5 Campaign defaults, 3 demo-campaign entries); added `missing_numeric_default_provenance()` to `socio_sim/evidence.py`, wired into `validate_registry()` (already a CI gate via `evidence_gate.py`), mechanically checking BehaviorParams/Campaign/category_base_rates/classifier_targets fields against the registry; cross-referenced the 7 legacy benchmark targets (×3 target sets) to `ev.unsupported.aggregate_targets_legacy` via a new `evidence_id` field | `tests/test_evidence.py`: `test_scenario_assumptions_are_individually_mapped_not_broad_category`, `test_no_numeric_default_lacks_provenance`, `test_coverage_gate_catches_a_removed_provenance_entry` (proves the gate fails closed by deleting a real entry and asserting it's caught) | **DONE** |
| R7-ASSETART | P1 | `scripts/generate_v4_assets.py:40-73` (pre-fix) | Still procedural gradient/ellipse/noise generation (the exact pattern the brief says to delete); 3 roles, not 8 required visual families; only 92 of 96+ required | Generator rewritten around 8 named art-directed composition systems (strata/orbits/lattice/currents/terrace/halftone/prisms/archipelago), each with its own palette + motif grammar, 12 assets per family spanning every role = 96 assets; registry schema v2 adds per-asset `family` + family-specific resolved alt text + family-named provenance; asset_qa now ENFORCES the contract (exactly 8 families, each in every role) plus the existing dims/sha/phash/near-dup screens; every family visually inspected (a broken prisms inside-test rendering bare gradients was caught by inspection + phash near-dup screening and fixed) | `test_r7_eight_art_directed_families_cover_every_role` + updated counts (editorial 12->16, total 96) + asset_qa family gate | **DONE** (session 2026-07-10) |
| R8-CLAIMSCAN | P2 | `scripts/claim_scan.py:10-21` (pre-fix) | 10-phrase literal blacklist, not the context-aware policy scanner required | Two-layer rewrite: (1) exact stale-phrase blacklist, unchanged, repo-wide; (2) new context-aware layer scanning only docs/*.md, web UI (*.html/*.js), and run.py's CLI-facing text for validation/calibrated/confidence/causal/decision-ready/production/visual-verification/predictive/verified, each flagged only if no hedge/negation marker (not/no/unsupported/incomplete/invalid uses/etc.) or known-fine exempt phrase ("Validation Ladder" framework name, "validates dimensions"/"validates registry" software-validation sense, replay/browser-verified) appears nearby; skips markdown inline-code spans, Python import lines, and dict/attribute-subscript identifiers (when first prototyped against the full .py-inclusive corpus this cut 138 raw hits to 39, then to 2 after the exemptions/fixes below -- see `scripts/claim_scan.py`'s module docstring for the full rationale). Files with a "HISTORICAL RECORD" banner, or in a small living-retrospective-document allowlist (CHANGELOG.md, PLAN_P2.md, CALIBRATION_REPORT.md), are exempt from layer 2 only. Fixed 3 residual findings surfaced while tuning it: `docs/nist_ai_rmf_map.md` had a stale "Calibration measured against..." line (rewritten to reflect the R9 unsupported-target framing) and a "part of validation" phrase reworded to "part of the automated test suite"; added "HISTORICAL RECORD" banners to the two `docs/superpowers/` pre-implementation planning docs (dated 2026-06-12, clearly superseded) | `tests/test_claim_scan.py`: 8 tests, including one proving an unhedged claim IS flagged, one proving the same claim WITH a hedge is NOT, one for the "Validation Ladder" exemption, one for inline-code-span stripping, one for import-line skipping, one for dict-subscript skipping, and an end-to-end "the repo as committed passes clean" assertion | **DONE** |
| R9-OVERCLAIM | P1 | `socio_sim/web/static/app.js:747` (pre-fix), `index.html:333,117` (pre-fix), `socio_sim/agents/personas.py:63` (pre-fix) | Found while building R6: (a) target-distance UI unconditionally claimed "lower = closer to published aggregate benchmarks" and showed in/out pass-fail styling for targets whose evidence record is `kind=unsupported` / `metadata_incomplete` -- a false claim and a forbidden pass/fail seal on unsupported targets; (b) tab literally labeled "Calibration"; (c) `personas.py` comment called a synthetic Beta(2,50) draw "a realistic baseline organic conversion rate" with no citation; (d) `app.js` hate-rate tooltip claimed "realistic platform prevalence is far lower" with no citation | Added `_targets_metadata_complete()` (web/app.py) checking each target's evidence-record kind; `app.js` now branches: complete -> existing diagnostic view, incomplete (current bundled targets, always) -> "Unsupported legacy target comparison" with no pass/fail styling and no published-benchmark claim; renamed "Calibration" tab -> "Target Comparison", benchmark selector label -> "Benchmark *unsupported legacy target set*"; rewrote both unsourced "realistic" claims to state they are scenario assumptions | `tests/test_e2e_playwright.py` (clicks the renamed tab via its unchanged `data-otab` attribute, still passes); manually verified `_targets_metadata_complete()` returns `False` for all 3 bundled target sets | **DONE** |

**Deferred, explicitly not attempted in R6/R9:** a full rename of the backend `implausibility`/`calibration_implausibility` function, dataclass-field, and report-section names (≈15+ call sites across `pipeline.py`, `validation/calibrate.py`, `validation/study.py`, `validation/backtest.py`, and their tests) -- this is invasive enough to warrant its own scoped segment rather than being rushed alongside R6. Also deferred: fetching real, verifiable source URLs/DOIs/retrieval dates for the 7×3 benchmark-target citations in `socio_sim/data/benchmarks/*.json` (each already has a one-line citation but not the full required metadata schema) -- per the no-fabrication mandate this needs an explicit research pass (e.g. WebSearch to confirm real DOIs), not values written from memory.

## Session 2026-07-02: R2-LLMCACHE's "DONE" was incomplete (duplicate adapter missed) + R8 shipped with CI red

Picked up this branch expecting to continue the R7-ASSETART item flagged as
the one remaining large gap in `HANDOFF.md`. Before doing so, re-verified CI
status per project policy (never trust a prior "DONE" without re-running the
check) and found the branch's own last two pushes (R8-CLAIMSCAN's commit and
its PR) both showed GitHub Actions `failure` — the exact recurring failure
mode this project's audit process exists to catch.

| ID | Sev | File:line | Issue | Fix | Test | Status |
|----|-----|-----------|-------|-----|------|--------|
| R11-CISELFFLAG | P0 | `tests/test_claim_scan.py:21` (pre-fix) | The R8 claim-scanner rewrite's own test fixture literally contains the stale phrase `"evidence-based"` (used to prove the detector catches it); `claim_scan.py`'s whole-repo scan isn't scoped away from test files, so it flagged its own fixture as a live violation. Both `python scripts/claim_scan.py` and `pytest tests/test_claim_scan.py::test_full_scan_of_repo_passes` failed — meaning R8 was pushed without a clean `pytest` run first, breaking CI on two consecutive runs | Add `tests/test_claim_scan.py` to `claim_scan.py`'s `ALLOW` list, same rationale already used for `scripts/claim_scan.py` itself (discusses claim language, isn't a claim surface) | re-ran `pytest` (300 passed) and `python scripts/claim_scan.py` (pass) before this fix; both green after | **DONE** (`3461c4b`) |
| R2-LLMCACHE was incomplete | P0 | `socio_sim/content/claude_adapter.py:71-80` (pre-fix) | R2-LLMCACHE's report claimed the blocked-cache-bypass bug was fixed, and it was — but only in `llm_adapter.py`. `claude_adapter.py` is a separate, live, tested, first-class content mode (`content_mode="claude"`, wired in `engine.py`, `VALID_CONTENT_MODES`, `examples/quickstart.py`) implementing the *identical* caching pattern, and its `generate()` still did `text = cached.get("text") if isinstance(cached, dict) else cached` with zero check of `status` — a second identical request under Claude mode would leak a previously blocked LLM response verbatim. Zero tests covered blocked/legacy/CN-label cache-hit behavior for `ClaudeAdapter` before this fix (only cache-key-uniqueness and no-key-fallback were tested — see old Q-CLAUDE row above, a different issue) | Extracted the cache-trust decision into a new shared module `socio_sim/content/llm_cache.py` (`resolve()`, `make_entry()`, `load()`/`save()`/`file_hash()`) so `LLMAdapter` and `ClaudeAdapter` share one code path and cannot drift out of sync on this safety-critical logic again | 24 new tests: 14 direct unit tests of `llm_cache.resolve()` (`tests/test_llm_cache.py`) + a full mirror of the blocked/accepted/legacy/CN-label/deterministic-replay/tamper scenario matrix added to `tests/test_content.py` for `ClaudeAdapter` (previously had none of it) + 3 new tamper/corrupt-file tests added to `tests/test_llm_adapter.py` | **DONE** (`fc625fc`) |
| R12-CACHETAMPER | P1 | `socio_sim/content/llm_cache.py` (new) | The spec's "tampered cache data" regression scenario (poisoned/hand-edited cache entries — e.g. flipping a blocked entry's `status` to `accepted` while leaving the bad text in place) had no coverage or protection in either adapter; `semantic_hash` was written to every entry but never verified on read | Added `record_hash` binding `(text, status, reason_codes)` together, verified on every cache read; a mismatch, or a `status` value outside `{accepted, blocked}`, is treated as tampered/corrupt and discarded (treated as a cache miss, forcing fresh regeneration + re-screening) rather than served. Documented as a plain integrity check, not a defense against a filesystem-level adversary who also recomputes the hash — that threat model doesn't apply to a local single-user tool. Corrupt/non-JSON cache files now fail safe to an empty cache (`llm_cache.load(..., on_error=...)`) instead of crashing adapter construction | `test_tampered_record_hash_is_discarded_as_a_miss`, `test_tampered_text_is_discarded_as_a_miss`, `test_unknown_status_value_is_discarded_as_a_miss`, `test_load_corrupt_json_returns_empty_dict_and_reports` (`tests/test_llm_cache.py`) + adapter-level mirrors in both `test_llm_adapter.py` and `test_content.py` | **DONE** (`fc625fc`) |

Both fixes verified CI-green from a clean checkout (not just locally) before
being reported: `gh run watch` on runs `28560638302` (push) and `28560638906`
(pull_request), both `completed success`, all 13 named steps green,
`gh pr checks 5` -> `test pass` ×2.

## Session 2026-07-09: headless Fable fix-loop left HEAD broken + uncommitted; full 0159-audit remediation (18/20 findings)

Between 2026-07-02 and 07-03 a headless orchestration loop (`claude.exe
--model claude-fable-5 -p` driven by root-level `.vbs`/`.ps1` scripts) ran a
Fable audit (`docs/audits/fable_audit_20260703_0159.md`, 20 findings
A-01..H-03) and attempted fixes via one-shot subprocess prompts. Outcome
found this session, and the reason that workflow is now retired in favor of
in-session TDD: the fix commits were unreliable — `283dff9` ("all fixes
applied") actually *reverted* the H-01 evidence_gate hunk; HEAD's
`llm_cache.py` was truncated mid-token (unimportable — the whole suite was
red at HEAD); the real fix code sat uncommitted in the working tree with 4
failing tests; and three stale `.git/*.lock` files from crashed runs blocked
all commits. The prior commit trail (c71d02e..283dff9) also whole-file
rewrote line endings, making diffs unreadable.

This session: consolidated + verified the working tree (`0985a9b`), then
closed the 0159 findings with test-first fixes, one verified commit per
group. 328 -> 358 tests.

| ID | Sev | Fix | Status |
|----|-----|-----|--------|
| E-01 accepted-entry guard-versioning gap (P1) | P1 | `make_entry` stamps `guard_version` on every entry (both adapters inherit — no per-adapter code to drift); accepted path in `resolve()` misses on stale/absent version | **DONE** (`ae3ad4a`) |
| E-02 docstring said legacy entries "trusted as accepted" | P3 | docstring matches safe code; pinned by test | **DONE** (`ae3ad4a`) |
| E-03 guard_version outside tamper envelope; dead `semantic_hash` | P3 | `record_hash` binds guard_version (old-formula entries verify then miss cleanly); dead field removed | **DONE** (`ae3ad4a`) |
| E-04 blocked-success didn't reset `_fail_streak` | P3 | reset on guard-blocked transport success | **DONE** (`ae3ad4a`) |
| H-02 evidence gate silently skipped missing sha256/file (P1) | P1 | fail-closed: both are hard errors | **DONE** (`9c5c994`) |
| F-01 whole-second `out_dir` collision corrupts audit artifacts | P2 | uuid suffix | **DONE** (`394b994`) |
| F-03 `/api/job` iterated live dict while workers inserted keys | P3 | `_job_set()` under `_LOCK` + locked snapshot reader | **DONE** (`394b994`) |
| C-01 "95%" label on 2-replicate percentile range | P2 | `N=<n>` label below 20 replicates (web UI already honest) | **DONE** (`394b994`) |
| C-02 CLI printed target table the web suppresses | P2 | shared `evidence.targets_metadata_complete` gate + CLI suppression notice | **DONE** (`394b994`) |
| A-04 unlabeled cutoff 3.0 | P3 | 3-sigma convention cited | **DONE** (`394b994`) |
| F-02 IPv6 `[::1]` Host rejected | P3 | bracket-aware parse | **DONE** (`ae70ce0`) |
| F-04 cleartext-token risk unstated | P3 | RuntimeError + warning name cleartext HTTP / TLS proxy | **DONE** (`ae70ce0`) |
| H-03 registry.json served as octet-stream | P3 | `.json` content type | **DONE** (`ae70ce0`) |
| D-01 lift/p-values emitted with holdout<=0 | P2 | rejected when ads enabled | **DONE** (`ae70ce0`) |
| A-05 profile scales hand-copied in 3 places | P2 | `_profile_scales()` derived from RunConfig factories, shared with /api/meta | **DONE** (`ae70ce0`) |
| G-01 no alt-text enforcement | P2 | evidence_gate requires `accessibility_alt_template` (all 92 real assets carry one; UI already renders alt) | **DONE** (`ae70ce0`) |
| B-01 CLI asserted "licensed" bare | P3 | cites docs/DATA_MANIFEST.md | **DONE** (`ae70ce0`) |
| B-02 scanner missing achieves/outperforms/accuracy | P3 | added + "Reviewer accuracy" input-label exemption | **DONE** (`ae70ce0`) |
| C-03 report gate was a 2-phrase list | P3 | reuses claim_scan vocabulary + hedge logic | **DONE** (`ae70ce0`) |
| A-01/A-02/A-03 unlabeled scenario constants | P2 | named constants + per-field campaign `economics_provenance` + `/api/meta` `defaults_provenance` | **DONE** (`b76de4f`) |
| H-01 (0159) `web_path` split-before-normalize | P2 | `_asset_web_path` normalizes first, skips marker-less records; found by this session's code-review pass (the earlier "H-01" commit fixed a *different* audit generation's H-01) | **DONE** (`5e87bc5`) |
| E-05 DNS-rebind TOCTOU (validate-then-urlopen second lookup) | P3 | `validate_llm_url` now returns the exact IP it checked; the transport TCP-connects to that pinned IP via `_PinnedHTTP(S)Connection` (hostname kept for Host header + TLS SNI), replacing urllib entirely — no second DNS lookup exists to rebind, and any 3xx is a hard error. +3 tests (pinned dial captured; rebound resolver never dialed; real-server 302 refused) | **DONE** (session 2026-07-10) |
| G-02 no automated a11y (axe-core) gate in CI | P3 | `tests/test_a11y_axe.py` (axe-playwright-python, new `e2e` extra dep) scans the initial AND rendered dashboard views under prefers-reduced-motion, failing on any serious/critical WCAG 2.0/2.1 A+AA violation; wired as its own CI step. The first run caught 5 REAL light-theme contrast defects (version badge 1.43:1, run-button white-on-#0a84ff 3.64:1, run-button subtitle w/ opacity stacking-context 1.07:1, checked-chip + slider-value same pattern, lens-badge green 4.35:1) — all fixed in style.css. Scan ≠ WCAG-AA conformance claim (disclosed in KNOWN_LIMITATIONS.md) | **DONE** (session 2026-07-10) |

Post-remediation verification: 358 passed, ruff clean, claim_scan /
evidence_gate / secret_scan all pass; independent code-review agent pass on
the six fix commits found zero >=80-confidence issues and confirmed the
determinism and blocked-cache invariants; security review of the branch diff
returned an empty report (all deltas tighten posture).

## Session 2026-07-10/11: deferred items closed — cohort-timeline causal audit + backend rename + release hardening

**Cohort-timeline causal/uncertainty audit (deferred item, previously
"never examined either way") — now EXAMINED.** An independent read-only
audit of the ad-measurement pipeline verified **14 properties correct with
file:line evidence**: pure-hash arm assignment (no mid-run drift), zero
holdout impression-leakage paths, no conversion-before-impression,
per-impression attribution-window enforcement, arm-symmetric
exposure-independent organic channel, no treatment→cohort feedback (budget
exhaustion and frequency caps stop both arms' cohort entry symmetrically),
honest ITT estimand, per-user dedup/cross-campaign isolation, correct
Newcombe CI / two-sided pooled-z / BH-FDR over the per-run campaign
family / NaN fail-safes, pre-treatment covariate for the oracle
diagnostic, consistent lift-path denominators, and effective
re-randomization across MC replicates. Findings, all fixed test-first:

| ID | Sev | Issue | Fix | Status |
|----|-----|-------|-----|--------|
| CT-F1 | P2 | Never-serving campaign (e.g. sub-reserve bid, reachable via the web campaign editor) reported lift = −holdout_rate — a spurious NEGATIVE point estimate | Empty arm ⇒ rate NaN ⇒ lift NaN (never 0.0-defaulted); web editor rejects bid/budget below RESERVE_PRICE | **DONE** |
| CT-F2 | P3 | MDE clamped a zero baseline rate to 1e-6, reporting near-zero MDE (maximal claimed power) exactly when the run was uninformative | baseline ≤ 0 or NaN ⇒ MDE NaN | **DONE** |
| CT-F3 | P3 | Screen-positive was direction-blind: a significantly negative observed lift would be announced screen-positive | All screen/legacy flags now require lift > 0 (raw and BH paths) | **DONE** |
| CT-F4 | P3 | economic_inputs listed attribution_window_ticks next to UNwindowed roas/revenue/cvr totals | Explicit `windowing_note` payload field states which metrics honor the window | **DONE** |
| CT-F5 | P3 | End-of-horizon censoring is arm-asymmetric (exposed only) — conservative, biases lift toward zero | Disclosed in KNOWN_LIMITATIONS.md (by design; never inflates) | **DONE** (disclosed) |
| CT-F6 | P3 | dose_response comment mislabeled the post-treatment frequency diagnostic "(ITT)" | Comment corrected: post-treatment diagnostic, conditions on delivery | **DONE** |

Of the audit's 13 named test gaps, the four highest-value are now covered:
engine-level holdout-leakage over a full simulation, attribution-window
boundary exactness (W in, W+1 out), the never-serving/empty-arm output
contract, and the negative-lift screen direction. The two gaps named here as
open test debt were closed on 2026-12-24: who is compared under tight caps and
budgets, and reference values for prob_diff_positive.

**Backend rename (deferred since R6/R9) — DONE.** `calibration_implausibility`
→ `aggregate_fit_implausibility`; `posterior_calibrated_mc` →
`abc_posterior_propagated_mc`; `study["calibration"]` →
`study["aggregate_fit"]`; CALIBRATION_REPORT.md → AGGREGATE_FIT_NOTE.md
(old name kept in evidence_gate's scan tuple as a recreation guard);
tests/test_calibration.py → tests/test_aggregate_fit_profile.py (now also
pins RunConfig.calibrated as a behaviourally-identical migration alias);
"calibration knob/targets" comments reworded. KEPT deliberately:
`validation/calibrate.py` module name (ABC/history-matching is the
methodology's real name) and `expected_calibration_error`/
`calibration_slope` (standard classifier-calibration metric names measured
on a real benchmark). The claim-scan dict-subscript exemption note in
HANDOFF is closed by this rename.

## Determinism baselines (locked pre-refactor)
- test/EU: `a8a8b243e5958c1620d5e4ed0e9bee55c866c78d4459993c57eeca3bf848bc36`
- test/US: `f7473dc24c1ff189045e807f7f1e8798ed2416a5bf43020ca8f2344edbd27190`
- test/CN: `3f3c6f2bb509e64e69ea5f7cbf716a078932bc8e5c73d137afa9db785cb8cd14`
Baseline suite: 108 tests passing at branch point.
