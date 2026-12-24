# SocioSim UI plan - this week

Prioritize core workflow, accessibility and testing. Record unfinished coverage at the weekly limit.

1. Verify the benchmark reset fix with a fresh UI run and focused browser regression.
2. Test navigation, inputs, edge cases and responsive keyboard access; fix severe findings first.
3. Check synthetic consistency and plausibility; do not claim empirical validation.
4. Clarify animation targets, then add reduced-motion-aware visuals if time permits.
5. Document severity, fixes, test results and remaining work.
## Findings and checks
- High: preset reset sent an invalid benchmark and blocked a run. Aligned the UI default with sourced_aggregates_v1. A Test-profile UI run and the focused Playwright reset test passed.
- Medium: narrow screens had overlapping configuration and a compressed report header. CSS now unsticks the configuration and stacks the header; manually checked at about 430px. 
- Coverage: report tabs and History/Escape were smoke-tested; -1 topics was rejected. The interrupted non-slow run reported 40 passing tests, not a suite pass. Navigation, keyboard, inputs, edge cases and empirical validation are not exhaustive. No real-world predictive accuracy is established.
- Medium, open: claim-scan context could borrow a negation from an adjacent sentence and miss a positive model claim. Added sentence-bounded regression coverage and limited context to punctuation-delimited sentences; this remains a heuristic. It can also flag benign uses of its terms.
- Animation request: the superpower search found only process documentation, not a visible feature. Identify the intended UI elements before adding motion; respect reduced-motion settings.
- Update: desktop report header and actions were visible beside configuration at 1024px; narrow layout assertions passed in the focused Playwright test. Keyboard arrows traversed all six configuration tabs and wrapped. End on report tabs selected the last panel but its focused tab was clipped; investigate focus scrolling (medium).
- Follow-up (medium): keyboard tab focus now calls scrollIntoView with nearest alignment. After scrolling the report strip right, Home and End were visible in a manual desktop smoke check. The focused Playwright regression passed; broader keyboard and viewport coverage remains open. The full claim-scan test file passed after the sentence-boundary change; the scanner remains heuristic.
- Medium (fixed, limited checks): dark-mode active lens badges had contrast ratios of 1.73:1 and 2.44:1 in axe, below 4.5:1. Dark-only colors were adjusted; the three-test accessibility file passed after the change. Broader dark-mode coverage is still needed.
- Input smoke: Agents 0 and 10.5 were rejected by native minimum and step rules. Export opened by keyboard, its three links received focus, and Escape returned focus to Export. These checks do not cover all inputs or exports.
- Medium (fixed, limited checks): the dark successful replay seal measured 3.00:1 in axe. Its dark foreground was adjusted; the accessibility file passed 3 tests including forced successful and mismatch states.
- Medium (fixed, limited checks): an A/B comparison labelled missing intervals as including zero. The renderer now labels non-finite endpoints unavailable. A three-case UI regression passed for excluded, missing, and crossing intervals. A two-replicate Test profile comparison completed; sampled displayed deltas agreed to rounding, not empirical validation.
- Visual: skills and superpowers are development tools, not in-app features. A decorative idle orbit was added and observed in light and dark themes; its motion is gated on the no-preference setting. The reduced-motion browser check is in progress.