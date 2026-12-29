"""Evidence, the report to print and the spreadsheet."""

import csv
import io
import json
import re

import pytest

from tests.studio import FILE, accessible, as_typed, keep, trail, trail_report
from tests.test_studio_feed import SEEN_BY
from tests.test_studio_setup import heading
from tests.test_studio_summary import NEVER, two_campaigns

expect = pytest.importorskip("playwright.sync_api", reason="playwright not installed").expect

FAR = "Your guesses matter far more than luck in the simulation"
AGAIN = "Run again with another seed"
MARKUP, FORMULA = "<img src=x onerror=alert(1)>", '=HYPERLINK("http://x.test","Shoe")'
#: Rates that are hardly a guess.
SURE = {"click_rate": .0076, "click_rate_low": .0075, "click_rate_high": .0077,
        "purchase_rate": .05, "purchase_rate_low": .049, "purchase_rate_high": .051}


def evidence(studio, *reports, **options):
    """The page of the first report. The others are the same plan with seeds 43, 44, ..."""
    first, *others = reports or [trail_report()]
    keep(studio.live.store, first)
    for i, report in enumerate(others):
        keep(studio.live.store, report, f"again{i}", 43 + i)
    return studio.open("/runs/trail/evidence", **options)


def runs(*clicks, **plan):
    """The stored run, and the same plan where luck brought other numbers of clicks."""
    return [trail(**plan), *(trail(ran={"clicks": n}, **plan) for n in clicks)]


def kept(report):
    return report["plan"]["expected"]["kept_minor"] / 100


def dollars(amount):
    return f"{'−' if amount < 0 else ''}${abs(amount):,.0f}"


def cells(page, name):
    return page.get_by_role("table", name=name).locator("tbody tr").evaluate_all(
        "all => all.map(r => [...r.cells].map(c => c.innerText.trim()))")


def opened(page, title):
    page.locator("summary", has_text=title).click()


def lines(page):
    """Where the lines of the repeated runs are, from left to right of the picture."""
    return page.locator(".rug path").evaluate_all("all => all.map(p => new DOMMatrix(getComputedStyle(p).transform).e)")


def save(page, item):
    page.get_by_role("button", name="Save report").click()
    with page.expect_download() as saved:
        page.get_by_role("menuitem", name=item).click()
    return saved.value


def printed(studio, report=None, **options):
    keep(studio.live.store, report or trail_report())
    page = studio.open("/runs/trail/report", **options)
    expect(page.locator(".paper .rug path")).to_have_count(1)          # the last thing to load
    return page


# -- what matters most

def test_evidence_matches_the_report(studio):
    page = evidence(studio)
    steps = page.locator(".steps li").all_inner_texts()
    assert [re.split(r"\s*\n\s*", s) for s in steps] == [
        ["Harmful posts", "226"], ["Flagged", "178"], ["Removed at once", "61"], ["Removed in all, with reviewers", "70"]]
    whole, flagged = (page.locator(".steps i").nth(i).bounding_box()["width"] for i in (0, 1))
    assert flagged / whole == pytest.approx(178 / 226, abs=.01)
    expect(page.get_by_text("We assume that 85% of harmful posts get flagged.")).to_be_visible()
    opened(page, "For a check")
    expect(page.locator(".check")).to_contain_text("147,078")
    expect(page.locator(".check")).to_contain_text(trail_report()["evidence"]["fingerprint"])
    sample = cells(page, "A sample of events")
    assert len(sample) == 29 and sample[0][0] == "day 1, 00:00" and sample[0][2] == "Person 3"


def test_the_reading_of_the_guesses_is_listed_as_ours(studio):
    page = evidence(studio)
    rows = {name: rest for name, *rest in cells(page, "What the results rest on")}
    value, source = rows["Real rate lands between low and high guess"]
    assert value == "Half of the time" and source.startswith("Our assumption")
    assert "15 large US Facebook campaigns" in source
    value, source = rows["Views that get a click"]
    assert value == "0.76%\n0.38% to 1.14%" and source.startswith("Published study")
    assert rows["Price"] == ["$129", "Entered by you"]
    assert rows["Product"] == ["Trail shoe", "Entered by you"]
    # What nobody changed is one click away, and nothing is left out.
    opened(page, "Settings nobody changed")
    ours = cells(page, "Settings nobody changed")
    assert ["Label ads as ads", "Yes"] in ours
    assert len(rows) + len(ours) == len(trail_report()["inputs"]) - 4         # low and high are beside their rate


def test_seeds_need_three_runs(studio):
    page = evidence(studio)
    heading(page, "One run can't show how much is luck")
    expect(page.locator(".lede")).to_contain_text("moves what is left from −$593 to $25,848.")
    expect(page.get_by_role("button", name=AGAIN)).to_be_visible()
    assert len(lines(page)) == 1

    keep(studio.live.store, trail(ran={"clicks": 4000}), "same", 42)          # the same seed is the same run
    bigger = trail(ran={"clicks": 4100}) | {"simulated_people": 1000}
    keep(studio.live.store, bigger, "bigger", 50)                             # more than the seed is different
    keep(studio.live.store, trail(ran={"clicks": 4000}), "second", 43)
    page = studio.open("/runs/trail/evidence")
    heading(page, "Two runs can't show how much is luck")
    expect(page.get_by_text("Runs with another number of simulated people are not counted.")).to_be_visible()
    assert len(lines(page)) == 2

    keep(studio.live.store, trail(ran={"clicks": 3900}), "third", 44)
    page = studio.open("/runs/trail/evidence")
    heading(page, FAR)
    expect(page.get_by_role("button", name=AGAIN)).to_have_count(0)


def test_repeat_runs_stand_below_the_launches(studio):
    all_runs = runs(4100, 3700, 4000)
    left = sorted(map(kept, all_runs))
    page = evidence(studio, *all_runs)
    heading(page, FAR)
    expect(page.locator(".lede")).to_have_text(
        f"4 runs of this plan, changing only the random seed, left {dollars(left[0])} to {dollars(left[-1])}. "
        "Changing the two rates between your guesses moves it from −$593 to $25,848.")
    expect(page.locator(".dots")).to_contain_text("4 repeat runs")
    assert page.locator(".dots circle").count() == 50
    # Each line is where the axis says: between the marks for $0 and $10,000.
    marks = {t: float(x) for t, x in page.locator(".dots text[text-anchor=middle]").evaluate_all(
        "all => all.map(t => [t.textContent, t.getAttribute('x')])")}
    zero, ten = marks["$0"], marks["$10,000"]
    assert sorted(lines(page)) == pytest.approx([zero + (ten - zero) * x / 10_000 for x in left], abs=.5)
    opened(page, "Show as a table")
    assert sorted(r[0] for r in cells(page, "The same plan, run 4 times")) == ["42", "43", "44", "45"]


def test_heading_when_the_runs_differ_more_than_the_launches(studio):
    page = evidence(studio, *runs(2000, 6000, campaign=SURE))
    heading(page, "Luck in the simulation matters more than your guesses")
    page.get_by_role("button", name="Choose more simulated people").click()
    expect(page.get_by_label("Exact number of people")).to_be_focused()


def test_another_seed_is_one_click(studio):
    done = studio.live.run(FILE)
    page = studio.open(f"/runs/{done['id']}/evidence")
    page.get_by_role("button", name=AGAIN).dblclick()
    expect(page.get_by_role("heading", level=1)).to_contain_text("left after product and ads", timeout=60_000)
    page.get_by_role("link", name="Evidence").click()
    heading(page, "Two runs can't show how much is luck")
    saved = studio.live.ok("GET", "/api/runs")["saved"]
    assert sorted(r["headline"]["random_seed"] for r in saved) == [42, 43]    # two presses, one run


def test_a_second_run_that_cannot_start_leaves_nothing_behind(studio):
    page = evidence(studio)
    page.route("**/api/plans/*/run", lambda r: r.fulfill(
        status=409, content_type="application/json", body='{"error": "Another run is going."}'))
    studio.expect_error("409")
    page.get_by_role("button", name=AGAIN).click()
    expect(page.locator(".toast")).to_contain_text("Another run is going.")
    assert studio.live.ok("GET", "/api/plans")["plans"] == []


def test_without_a_product_cost_the_runs_are_compared_by_sales(studio):
    page = evidence(studio, *runs(4100, 3700, product={"unit_cost_minor": None}))
    heading(page, FAR)
    expect(page.locator(".lede")).to_contain_text(re.compile(r"brought in 1\d\d to 2\d\d sales\."))


def test_ads_that_never_ran_have_no_picture(studio):
    page = evidence(studio, trail(ran=NEVER | {"why_no_views": "no budget"}))
    heading(page, "The ads did not run")
    expect(page.locator(".dots")).to_have_count(0)
    expect(page.get_by_role("table", name="What the results rest on")).to_be_visible()


# -- the platform, and the check

def test_too_few_posts_says_so_instead_of_a_share(studio):
    page = evidence(studio)
    opened(page, "By the writer's age")
    rows = cells(page, "By the writer's age")
    assert rows[0][1:] == ["5", "Too few posts to say"] and rows[1][1:] == ["42", "67%"]


def test_few_harmful_posts_get_no_picture(studio):
    report = trail_report()
    report["evidence"]["moderation"] = {"harmful": 4, "flagged": 3, "removed_at_once": 1, "removed_in_all": 1, "removed_by_mistake": 0}
    page = evidence(studio, report)
    expect(page.get_by_text("Only 4 harmful posts were written in this run. Too few posts to say.")).to_be_visible()
    expect(page.locator(".steps")).to_have_count(0)


@pytest.mark.parametrize("repeat, says", [
    ({"checked": False, "same": None, "why_not": "The repeat check was turned off."}, "Not done. The repeat check was turned off."),
    ({"checked": True, "same": True, "why_not": None}, "Passed. A second run with the same seed gave the same events."),
    ({"checked": True, "same": False, "why_not": None}, "Failed. A second run with the same seed gave other events, so do not rely on this run.")])
def test_repeat_check_not_done_says_why(studio, repeat, says):
    report = trail_report()
    report["evidence"]["repeat"] = repeat
    page = evidence(studio, report)
    opened(page, "For a check")
    expect(page.get_by_text(says)).to_be_visible()


# -- files

def test_product_named_like_markup_or_a_formula_stays_text(studio):
    report = two_campaigns()
    for i, name in enumerate((MARKUP, FORMULA)):
        report["scenario"]["products"][i]["name"] = report["campaigns"][i]["product"] = name
        report["inputs"].append({"path": f"products.{i}.name", "label": "Product name", "value": name, "unit": "", "source": "entered", "note": ""})
    feed = report["feed"]
    feed["cards"] = [feed["cards"][0] | {"place": i, "by": name, "headline": name, "text": name, "picture": f"p{i}",
                                         "ask": {"kind": "ship", "name": name}, "asked": ""} for i, name in enumerate((MARKUP, FORMULA))]
    feed["everyone"].insert(0, {"post": None, "card": 1})
    keep(studio.live.store, report)
    asked = []
    for tab in ("summary", "feed", "marketing", "evidence", "report"):
        page = studio.open(f"/runs/trail/{tab}")
        page.on("dialog", lambda d: (asked.append(d.message), d.dismiss()))
        for name in (MARKUP, FORMULA):
            expect(page.get_by_text(name).first).to_be_visible()
        assert page.locator("img:not([src^='/static/photos/'])").count() == 0
    page = studio.open("/runs/trail/evidence")
    text = save(page, "Spreadsheet").path().read_text(encoding="utf-8-sig")
    found = [c for row in csv.reader(io.StringIO(text)) for c in row]
    assert f"'{FORMULA}" in found and FORMULA not in found and MARKUP in found
    assert asked == []


def test_spreadsheet_opens_with_the_figures_of_the_summary(studio):
    now = studio.live.ok("GET", "/api/preferences")["preferences"]
    studio.live.ok("PUT", "/api/preferences", now | {"also_show": "EUR", "rates": {
        "USD/EUR": {"value": "0.92", "as_of": "2026-12-24", "source": "ECB"}}})
    saved = save(evidence(studio), "Spreadsheet")
    assert saved.suggested_filename == "Trail shoe launch.csv"
    raw = saved.path().read_bytes()
    assert raw.startswith(b"\xef\xbb\xbf") and raw.endswith(b"\r\n")          # so Excel reads it as UTF-8
    rows = list(csv.reader(io.StringIO(raw.decode("utf-8-sig"))))
    by = {(r[0], r[2]): r for r in rows}
    assert float(by["Left after product and ads", "USD"][1]) == pytest.approx(kept(trail_report()))
    assert float(by["Left after product and ads", "USD"][3]) < 0                # a number, not text
    assert float(by["Spent on ads", "EUR"][1]) == pytest.approx(4999.37 * .92, abs=.6)
    assert by["Label ads as ads", ""][1] == "Yes" and by["Random seed", ""][1] == "42"


def test_saved_everything_file_reopens_as_the_same_plan(studio):
    saved = save(evidence(studio), "Everything, for a check")
    file = json.loads(saved.path().read_text(encoding="utf-8"))
    assert file == {"plan": trail_report()["scenario"], "report": trail_report()}
    page = studio.open()
    page.get_by_label("Open a file").set_input_files(saved.path())
    heading(page, "What are you selling?")
    plan, = studio.live.ok("GET", "/api/plans")["plans"]
    assert as_typed(studio.live.ok("GET", f"/api/plans/{plan['id']}")["file"]) == trail_report()["scenario"]


# -- on paper

def test_print_page_has_all_tabs_and_no_buttons(studio):
    page = evidence(studio, theme="dark")
    page.get_by_role("button", name="Save report").click()
    page.get_by_role("menuitem", name="Report to print").click()
    parts = ["Trail shoe launch", "Summary", "Feed", "Marketing", "Evidence"]
    chapters = page.get_by_role("heading", level=1)
    expect(chapters).to_have_text(parts)
    contents = page.get_by_role("navigation", name="Contents").get_by_role("link")
    assert contents.all_inner_texts() == parts[1:]
    contents.last.click()
    expect(chapters.last).to_be_focused()
    assert page.url.endswith("/report")
    expect(page.get_by_role("button", name="Print or save as PDF")).to_be_visible()
    for text in ("About $9,700 left after product and ads", SEEN_BY,
                 "Most people saw the ad, but not evenly", "One run can't show how much is luck", "Day 28", "One person saw the ad 112 times"):
        expect(page.locator(".paper").get_by_text(text).first).to_be_visible()

    page.emulate_media(media="print")
    shown = page.locator("button, .top, .tabs, input[type=range], summary").evaluate_all("all => all.filter(e => e.checkVisibility()).map(e => e.outerHTML)")
    assert shown == []
    # Dark words on white, whatever the theme.
    assert page.locator(".paper").evaluate("e => [getComputedStyle(e).color, getComputedStyle(e).backgroundColor]") == ["rgb(17, 22, 58)", "rgb(255, 255, 255)"]
    pdf = page.pdf()
    assert len(re.findall(rb"/Type\s*/Page\b", pdf)) > 2


def test_pictures_of_the_report_stand_still(studio):
    page = printed(studio, still=False)
    expect(page.locator(".plot canvas")).to_have_count(1)
    assert page.evaluate("document.getAnimations().filter(a => a.playState === 'running').length") == 0
    now = page.locator(".plot canvas").evaluate("c => c.toDataURL()")
    page.wait_for_timeout(900)
    assert page.locator(".plot canvas").evaluate("c => c.toDataURL()") == now
    expect(page.locator(".paper .when")).to_have_text("Day 28of 28")


def test_printed_report_has_every_campaign(studio):
    page = printed(studio, two_campaigns())
    expect(page.get_by_role("heading", level=1)).to_have_text([
        "Trail shoe launch", "Summary", "Feed, campaign 1, Trail shoe", "Marketing, campaign 1, Trail shoe",
        "Feed, campaign 2, Sock", "Marketing, campaign 2, Sock", "Evidence"])
    expect(page.locator(".posts")).to_have_count(0)             # they are for scrolling, not for paper
    assert page.evaluate("[...document.querySelectorAll('[id]')].map(e => e.id).filter((x, i, all) => all.indexOf(x) !== i)") == []


# Whether the ring around one person is drawn in this ink.
RING_IS = """ink => {
    const c = document.querySelector(".plot canvas"), copy = new OffscreenCanvas(c.width, c.height).getContext("2d", { willReadFrequently: true });
    copy.drawImage(c, 0, 0);
    const dots = copy.getImageData(0, 0, c.width, c.height).data;
    for (let i = 0; i < dots.length; i += 4) if (dots[i + 3] > 250 && ink.every((part, k) => Math.abs(dots[i + k] - part) < 4)) return true;
    return false;
}"""


def test_every_page_prints_dark_on_white(studio):
    keep(studio.live.store, trail_report())
    page = studio.open("/runs/trail/marketing", theme="dark")
    light_ink, dark_ink = [238, 241, 255], [17, 22, 58]
    assert [page.evaluate(RING_IS, ink) for ink in (light_ink, dark_ink)] == [True, False]
    page.emulate_media(media="print", color_scheme="dark")
    expect(page.locator(".top")).to_be_hidden()
    assert page.evaluate("getComputedStyle(document.body).backgroundColor") == "rgb(255, 255, 255)"
    # The browser tells the page about print view with its next frame, so this may take a moment.
    page.wait_for_function(RING_IS, arg=dark_ink)
    assert not page.evaluate(RING_IS, light_ink)


@pytest.mark.parametrize("theme, width", [("light", 1280), ("dark", 1280), ("light", 390), ("dark", 320)])
def test_evidence_is_accessible(studio, theme, width):
    page = evidence(studio, *runs(4100, 3700), theme=theme, width=width)
    accessible(page)
    for closed in ("Show as a table", "Settings nobody changed", "By the writer's age", "For a check"):
        opened(page, closed)
    accessible(page)


@pytest.mark.parametrize("theme, width", [("light", 1280), ("dark", 1280), ("light", 390), ("dark", 320)])
def test_report_is_accessible(studio, theme, width):
    accessible(printed(studio, theme=theme, width=width))
