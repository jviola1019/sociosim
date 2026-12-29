# Accessibility — WCAG 2.2 AA self-audit

**No conformance or ADA claim is made. Nobody who uses a screen reader has
reviewed it.** The target is WCAG 2.2 AA. These checks run on every push:

| What | How | Where |
|---|---|---|
| Every page and setup step, light and dark, 1280, 390 and 320 pixels wide | axe-core, rules for WCAG 2.0, 2.1 and 2.2 A and AA. Any violation fails, whatever its weight | `accessible()` in `tests/studio.py`, called by each `test_studio_*.py` |
| No sideways scrolling | Same pages and widths | same |
| Keyboard | A whole plan is made without a mouse; menus, panels and dialogs close with Escape and give the focus back | `tests/test_studio_setup.py`, `test_studio_shell.py`, `test_studio_runs.py` |
| Charts | Each has a sentence that says what it shows, and a table with its numbers | `test_studio_summary.py`, `test_studio_feed.py`, `test_studio_marketing.py`, `test_studio_evidence.py` |
| Photos | Each photo of a post and each ad picture has a text that says what it shows | `test_studio_feed.py`, `test_studio_pictures.py` |
| Messages | Saved, stopped, problems and progress are announced; progress at most every ten seconds. In the picture dialog, so are drawing and what the lettering check found | `test_studio_running.py`, `test_studio_pictures.py` |
| Motion | None by itself, except one opening per page and visit. With "less motion", in the system or in Preferences, nothing moves | `test_studio_summary.py`, `test_studio_feed.py`, `test_studio_marketing.py` |
| Color | Never the only sign: gains and losses also differ by side and words | design, section 6 |

Not checked: how it sounds in a screen reader, use with voice control or a switch, and the printed
report as a tagged PDF.

