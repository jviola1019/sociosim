"""Marketing: the crowd answers four questions, and what a real test would need."""

import copy
import itertools
import re
from statistics import median

import pytest

from tests.studio import accessible, keep, trail, trail_report
from tests.test_studio_feed import AGES, nobody
from tests.test_studio_setup import heading
from tests.test_studio_summary import two_campaigns

expect = pytest.importorskip("playwright.sync_api", reason="playwright not installed").expect

UNEVEN = "Most people saw the ad, but not evenly"
WHO, OFTEN, WHICH, ACTED = "Who saw the ads?", "How often?", "Which ages?", "Who acted?"
NUMBER = itertools.count()
SETTLED = 1500                      # milliseconds: longer than a move takes


def marketing(studio, report=None, **options):
    run = f"trail{next(NUMBER)}"                    # one test may look at several runs
    keep(studio.live.store, report or trail_report(), run)
    return studio.open(f"/runs/{run}/marketing", **options)


def ask(page, question):
    page.get_by_role("radio", name=question).check()


def said(page):
    return page.locator(".say")


def picture(page):
    """The dots, as the browser drew them."""
    return page.locator(".plot canvas").evaluate("c => c.toDataURL()")


def table(page):
    return page.locator(".asking table tbody tr").evaluate_all("all => all.map(r => [...r.cells].map(c => c.textContent))")


def rows(groups, total=300):
    """What the table shows for {name: views each person saw}."""
    views = sum(sum(g) for g in groups.values())
    def write(n):
        return f"{n:,.0f}" if n == int(n) else f"{n:,.1f}"
    return [[name, str(len(g)), f"{len(g) / total:.0%}", f"{sum(g) / views:.0%}", write(median(g))] for name, g in groups.items()]


def crowd(report=None):
    """[(person, group, age, seen, clicked, bought)]"""
    report = report or trail_report()
    e = report["campaigns"][0]["exposure"]
    return list(zip(range(300), e["group"], report["people"]["age"], e["seen"], e["clicked"], e["bought"]))


def dot(page, label, person):
    """Move the mouse down from a group's label until it is on this person."""
    at = page.locator(".marks p", has_text=label).bounding_box()
    for down in range(24, 400, 3):
        page.mouse.move(at["x"] + 5, at["y"] + down)
        tip = page.locator(".tip")
        if tip.count() and re.match(rf"Person {person}\b", tip.inner_text()):
            return at["x"] + 5, at["y"] + down
    raise AssertionError(f"person {person} is not below {label}")


# -- the crowd

def test_the_heading_and_the_figures(studio):
    page = marketing(studio)
    heading(page, UNEVEN)
    assert page.locator(".figs dt").all_inner_texts() == ["Ad views", "Clicks", "Sales from ads"]
    assert page.locator(".figs dd").all_inner_texts() == ["620,000", "3,917", "196"]
    expect(page.get_by_text("Each dot is one simulated person and stands for about 167 real ones.")).to_be_visible()


@pytest.mark.parametrize("question, says, marks, groups", [
    (WHO, "228 of 300 simulated people saw your ad. 17 could have, but never came across it.",
     ["228 Saw the ad", "17 Never came across it", "44 Kept ad-free to compare", "11 Not in your audience"],
     lambda all: {name: [p[3] for p in all if p[1] == g] for name, g in
                  (("Saw the ad", "saw"), ("Never came across it", "none"), ("Kept ad-free to compare", "free"), ("Not in your audience", "out"))}),
    (OFTEN, "The top fifth of people got 63% of the views. One person saw the ad 112 times; the middle person saw it 8 times.",
     ["17", "None", "68", "1 to 4", "53", "5 to 9", "55", "10 to 19", "28", "20 to 39", "18", "40 to 79", "6", "80 or more",
      "55 Could not see the ads", "Ads seen in four weeks"],
     lambda all: {name: [p[3] for p in all if p[1] in ("saw", "none") and low <= p[3] <= high] for name, low, high in
                  (("None", 0, 0), ("1 to 4", 1, 4), ("5 to 9", 5, 9), ("10 to 19", 10, 19), ("20 to 39", 20, 39), ("40 to 79", 40, 79), ("80 or more", 80, 999))}
     | {"Could not see the ads": [0] * 55}),
    (WHICH, "The middle person aged 65 and over saw the ad 10 times, the most of any age. Aged 18 to 24, it was 6 times. "
     "Only 17 dots are aged 65 and over, so chance plays a part.",
     ["47", "18 to 24 6 ads", "77", "25 to 34 7 ads", "69", "35 to 49 9 ads", "35", "50 to 64 9 ads", "17", "65 and over 10 ads",
      "55 Could not see the ads", "Age, and how many ads the middle person saw"],
     lambda all: {age: [p[3] for p in all if p[1] in ("saw", "none") and p[2] == a] for a, age in enumerate(AGES, start=1)}
     | {"Could not see the ads": [0] * 55}),
    (ACTED, "18 of the 228 who saw the ad clicked, and 1 of them bought. That is too few buyers to judge from, "
     "so the expected sales come from your click and purchase rates.",
     ["210 Saw it, did not click", "17 Clicked", "1 Bought", "72 Did not see the ad"],
     lambda all: {"Saw it, did not click": [p[3] for p in all if p[3] and not p[4]], "Clicked": [p[3] for p in all if p[4] and not p[5]],
                  "Bought": [p[3] for p in all if p[5]], "Did not see the ad": [0] * 72})])
def test_each_question_has_its_answer_and_table(studio, question, says, marks, groups):
    page = marketing(studio)
    ask(page, question)
    expect(said(page)).to_have_text(says)
    assert [" ".join(t.split()) for t in page.locator(".marks p").all_inner_texts()] == marks
    page.get_by_text("Show as a table").click()
    assert table(page) == rows(groups(crowd()))
    label = page.locator(".plot canvas").get_attribute("aria-label")
    assert label.startswith(question) and all(f"{name}: {len(g)}" in label for name, g in groups(crowd()).items())


def test_every_dot_is_drawn_where_its_group_is(studio):
    """228 filled dots stand under "Saw the ad", and only rings under the others."""
    page = marketing(studio, theme="light")
    filled = page.locator(".plot canvas").evaluate("""c => {
        const g = c.getContext("2d"), box = c.getBoundingClientRect(), wide = c.width / box.width;
        const { data } = g.getImageData(0, 0, c.width, c.height), side = Math.round(40 * wide);
        return [...document.querySelectorAll(".marks p")].map(p => {
            const b = p.getBoundingClientRect(), left = Math.round((b.x - box.x) * wide), top = Math.round((b.bottom - box.y + 8) * wide);
            let inked = 0;
            for (let y = top; y < top + side; y++) for (let x = left; x < left + side; x++) inked += data[4 * (y * c.width + x) + 3] > 128;
            return inked / side ** 2;
        });
    }""")
    assert filled[0] > 0.4 and all(0.05 < part < 0.3 for part in filled[1:]), filled


def test_a_question_moves_the_dots(studio):
    page = marketing(studio, still=False)
    page.wait_for_timeout(500 + SETTLED)
    before = picture(page)
    ask(page, OFTEN)
    page.wait_for_timeout(350)
    under_way = picture(page)
    page.wait_for_timeout(SETTLED)
    assert len({before, under_way, picture(page)}) == 3
    assert picture(page) == picture(page)


def test_questions_by_keyboard_move_nothing(studio):
    page = marketing(studio, still=False)
    page.wait_for_timeout(500 + SETTLED)
    page.get_by_role("radio", name=WHO).focus()
    page.keyboard.press("ArrowDown")
    expect(said(page)).to_contain_text("The top fifth of people")
    at_once = picture(page)
    assert page.locator(".marks").evaluate("e => getComputedStyle(e).opacity") == "1"
    page.wait_for_timeout(SETTLED)
    assert picture(page) == at_once


def test_nothing_moves_with_reduced_motion(studio):
    page = marketing(studio)
    ask(page, OFTEN)
    at_once = picture(page)
    page.wait_for_timeout(SETTLED)
    assert picture(page) == at_once


def test_a_quick_second_question_wins(studio):
    page = marketing(studio, still=False)
    page.wait_for_timeout(200)                  # the crowd still waits for its first question
    ask(page, OFTEN)
    page.wait_for_timeout(250)
    ask(page, WHICH)
    page.wait_for_timeout(SETTLED)
    moved = picture(page)
    expect(said(page)).to_contain_text("aged 65 and over")
    still = marketing(studio)
    ask(still, WHICH)
    assert picture(still) == moved


def test_the_crowd_gathers_once(studio):
    page = marketing(studio, still=False)
    first = picture(page)
    page.wait_for_timeout(500 + SETTLED)
    gathered = picture(page)
    assert first != gathered
    page.get_by_role("link", name="Summary").click()
    page.locator(".figures").wait_for()
    page.get_by_role("link", name="Marketing").click()
    heading(page, UNEVEN)
    assert picture(page) == gathered


def test_the_picture_follows_the_window_and_the_theme(studio):
    page = marketing(studio, width=1280)
    page.set_viewport_size({"width": 700, "height": 900})
    page.wait_for_timeout(200)
    narrow = picture(page)
    assert narrow == picture(marketing(studio, width=700))
    page.evaluate("document.documentElement.dataset.theme = 'dark'")
    page.wait_for_timeout(100)
    assert picture(page) == picture(marketing(studio, width=700, theme="dark")) != narrow


# -- one person

def test_follow_one_person_through_all_questions(studio):
    page = marketing(studio)
    note = page.locator(".follow")
    expect(note).to_contain_text("The ring follows person 3, aged 50 to 64, who saw the ad 112 times")
    for question in (OFTEN, WHICH, ACTED, WHO):
        ask(page, question)
        expect(note).to_contain_text("person 3,")
    before = picture(page)
    page.get_by_role("button", name="Follow someone else").click()
    following = next(p for p in crowd() if p[0] > 3 and p[3])
    expect(note).to_contain_text(f"person {following[0]}, aged {([''] + AGES)[following[2]]}, who saw the ad")
    assert picture(page) != before
    last = max(p[0] for p in crowd() if p[3])
    for _ in range(228):
        page.get_by_role("button", name="Follow someone else").click()
    expect(note).to_contain_text(f"person {following[0]},")                     # everyone once, then again
    assert last > following[0]


def test_whoever_the_mouse_is_on_is_named_and_can_be_followed(studio):
    page = marketing(studio)
    second = sorted((p for p in crowd() if p[1] == "saw"), key=lambda p: (-p[3], p[0]))[1]
    x, y = dot(page, "Saw the ad", second[0])
    expect(page.locator(".tip")).to_contain_text(f"Saw the ad {second[3]} times")
    page.keyboard.press("Escape")
    expect(page.locator(".tip")).to_have_count(0)
    page.mouse.click(x, y)
    expect(page.locator(".follow")).to_contain_text(f"The ring follows person {second[0]},")
    page.mouse.move(5, 5)
    expect(page.locator(".tip")).to_have_count(0)
    free = min(p[0] for p in crowd() if p[1] == "free")
    x, y = dot(page, "Kept ad-free", free)
    expect(page.locator(".tip")).to_contain_text("Was kept ad-free to compare")
    page.mouse.click(x, y)
    expect(page.locator(".follow")).to_contain_text(f"The ring follows person {free}, aged")
    expect(page.locator(".follow")).to_contain_text("who was kept ad-free to compare")


# -- headings

@pytest.mark.parametrize("change, says", [
    ({"top_fifth_share": 0.31}, "Most people saw the ad, about equally often"),
    ({"top_fifth_share": 0.41}, UNEVEN)])
def test_heading_says_how_even_it_was(studio, change, says):
    heading(marketing(studio, trail(ran=change)), says)


def gone(report, keep_saw, to):
    """The stored run as if all but the first `keep_saw` who saw the ad were in the group `to`."""
    c = report["campaigns"][0]
    x = c["exposure"]
    late = [i for i, g in enumerate(x["group"]) if g == "saw"][keep_saw:]
    for i in late:
        x["group"][i], x["seen"][i], x["clicked"][i], x["bought"][i] = to, 0, 0, 0
    return report


def test_heading_changes_when_few_people_saw_the_ad(studio):
    page = marketing(studio, gone(trail_report(), 49, "none"))
    heading(page, "Only 20% of the people who could see the ad saw it")
    expect(said(page)).to_have_text("49 of 300 simulated people saw your ad. 196 could have, but never came across it.")


def test_heading_when_the_ad_was_for_a_few(studio):
    page = marketing(studio, gone(trail_report(), 60, "out"))
    heading(page, "Most people you aimed at saw the ad, but not evenly")


# -- what caused the sales

def test_ad_free_people_and_those_who_were_online_are_both_named(studio):
    page = marketing(studio)
    cause = page.locator(".cause")
    expect(cause).to_contain_text("This run can't tell")
    expect(cause).to_contain_text(
        "We kept 44 simulated people from seeing the ads, to compare with the rest. None of them bought, so the difference could be chance.")
    expect(cause.get_by_role("img", name=re.compile("between 7.2 points lower and 2.9 points higher"))).to_be_visible()
    report = trail(ran={"kept_ad_free": 88, "ad_free": {"people": 87, "buyers": 1, "low": -0.061, "high": 0.004, "can_tell": False}})
    expect(marketing(studio, report).locator(".cause")).to_contain_text(
        "We kept 88 simulated people from seeing the ads, and 87 of them were online when an ad could have shown. "
        "Only 1 of them bought, so the difference could be chance.")


@pytest.mark.parametrize("found, verdict, more", [
    ({"people": 400, "buyers": 9, "low": 0.012, "high": 0.047, "can_tell": True}, "In this run, yes",
     "People who could see the ads bought more often than the ad-free ones, by 1.2 to 4.7 points."),
    ({"people": 400, "buyers": 60, "low": -0.05, "high": -0.01, "can_tell": True}, "In this run, no",
     "People who could see the ads bought less often than the ad-free ones, by 1.0 to 5.0 points."),
    ({"people": 0, "buyers": 0, "low": None, "high": None, "can_tell": False}, "This run can't tell",
     "None of them were online when an ad could have shown, so there is nothing to compare.")])
def test_what_the_comparison_found(studio, found, verdict, more):
    page = marketing(studio, trail(ran={"ad_free": found}))
    expect(page.locator(".cause h2 + p")).to_have_text(verdict)
    expect(page.locator(".cause")).to_contain_text(more)
    expect(page.locator(".cause svg")).to_have_count(0 if found["low"] is None else 1)


def test_the_range_is_drawn_to_scale(studio):
    page = marketing(studio)
    low, zero, high = page.locator(".cause svg").evaluate("""s => {
        const at = q => { const b = s.querySelector(q).getBoundingClientRect(); return [b.left, b.right]; };
        return [at(".from-to")[0], at(".zero")[0], at(".from-to")[1]]; }""")
    f = trail_report()["campaigns"][0]["ad_free"]
    assert (zero - low) / (high - zero) == pytest.approx(-f["low"] / f["high"], rel=0.05)


# -- a real test

def field(page, name):
    return page.get_by_role("textbox", name=name)


def planner(page, base=None, rise=None, kept=None):
    for name, value in (("Buy without ads", base), ("Smallest rise to spot", rise), ("Kept ad-free", kept)):
        if value is not None:
            field(page, name).fill(value)
    return page.locator(".test [role=status]")


def test_test_planner_starts_from_the_plan(studio):
    page = marketing(studio)
    assert [field(page, n).input_value() for n in ("Buy without ads", "Smallest rise to spot", "Kept ad-free")] == ["0.32", "50", "10"]
    expect(planner(page)).to_contain_text("You need about 114,100 people")
    expect(planner(page)).to_contain_text("Your audience has 50,000. With that many, the smallest rise you would spot is about 77%.")
    expect(page.locator(".test")).to_contain_text("0.32% comes from your plan: 160 normal sales in 4 weeks, in an audience of 50,000.")
    expect(planner(page, base="5", rise="20", kept="50")).to_contain_text("You need about 16,400 people")
    expect(planner(page)).to_contain_text("Your audience of 50,000 is large enough.")


@pytest.mark.parametrize("typed, wrong, says", [
    ({"base": "0"}, "Buy without ads", "Enter a percent above 0 and below 100."),
    ({"base": "abc"}, "Buy without ads", "Enter a percent above 0 and below 100."),
    ({"rise": "-5"}, "Smallest rise to spot", "Enter a percent above 0."),
    ({"kept": "100"}, "Kept ad-free", "Enter a percent above 0 and below 100."),
    ({"base": "60", "rise": "80"}, "Smallest rise to spot", "60% can't rise by 80%. That would be more than everyone.")])
def test_test_planner_refuses_nonsense_and_explains(studio, typed, wrong, says):
    page = marketing(studio)
    expect(planner(page, **typed)).to_have_text("")
    expect(page.locator(".test .err").filter(has_text=says)).to_be_visible()
    expect(field(page, wrong)).to_have_attribute("aria-invalid", "true")
    assert page.locator(".test [aria-invalid]").count() == 1
    planner(page, base="0.32", rise="50", kept="10")
    expect(planner(page)).to_contain_text("You need about 114,100 people")


def test_test_planner_without_normal_sales(studio):
    page = marketing(studio, trail(product={"weekly_sales": 0}))
    expect(field(page, "Buy without ads")).to_have_value("1")
    expect(page.locator(".test")).to_contain_text("1% is only an example, because your plan has no normal sales.")


def test_test_planner_with_a_tiny_audience(studio):
    report = trail_report()
    report["scenario"]["audience"]["people"] = 500
    report["scenario"]["products"][0]["weekly_sales"] = 1
    expect(planner(marketing(studio, report), base="0.1")).to_contain_text("Your audience has 500. With that few, even ten times the sales could go unseen.")


# -- other runs

def test_beside_harmful_posts(studio):
    page = marketing(studio)
    expect(page.get_by_role("heading", name="7.3% of ad views were beside a harmful post")).to_be_visible()
    expect(page.get_by_text("That is about 45,500 of 620,000. Better flagging and faster review lower it.")).to_be_visible()


def test_marketing_without_ads(studio):
    page = marketing(studio, nobody(trail(ran={"views": 0, "spend_minor": 0, "clicks": 0})))
    heading(page, "The ads did not run")
    expect(page.locator(".lede")).to_contain_text("below the market price")
    for part in (".plot", ".cause", ".test", ".figs"):
        expect(page.locator(part)).to_have_count(0)


def test_marketing_with_two_campaigns(studio):
    report = two_campaigns()
    other = report["campaigns"][1]
    gone({"campaigns": [other]}, 49, "none")
    other["views"] = 100_000
    page = marketing(studio, report)
    heading(page, UNEVEN)
    ask(page, OFTEN)
    asked = page.get_by_role("group", name="Show")
    asked.get_by_role("radio", name="Campaign 2, Sock").check()
    heading(page, "Only 20% of the people who could see the ad saw it")
    expect(page.get_by_role("radio", name=OFTEN)).to_be_checked()
    assert page.locator(".figs dd").first.inner_text() == "100,000"
    silent = copy.deepcopy(two_campaigns())
    page = marketing(studio, nobody(silent, 1))
    page.get_by_role("radio", name="Campaign 2, Sock").check()
    heading(page, "The ads did not run")
    expect(page.locator(".plot")).to_have_count(0)
    page.get_by_role("radio", name="Campaign 1, Trail shoe").check()
    expect(page.locator(".marks p").first).to_have_text("228 Saw the ad")


def test_a_plan_for_sign_ups_speaks_of_sign_ups(studio):
    page = marketing(studio, trail(goal="sign_ups"))
    assert page.locator(".figs dt").all_inner_texts()[2] == "Sign-ups from ads"
    ask(page, ACTED)
    expect(said(page)).to_contain_text("and 1 of them signed up. That is too few sign-ups to judge from, so the expected sign-ups come from")
    expect(page.get_by_role("heading", name="Did the ads cause the sign-ups?")).to_be_visible()
    expect(page.locator(".cause")).to_contain_text("None of them signed up")
    expect(field(page, "Sign up without ads")).to_be_visible()


def test_on_a_phone_everything_is_in_one_column(studio):
    page = marketing(studio, width=390)
    parts = [page.locator(part).bounding_box() for part in (".lead", ".plot", ".cause", ".test")]
    assert len({p["x"] for p in parts}) == 1 and all(p["width"] > 300 for p in parts[1:])
    assert [p["y"] for p in parts] == sorted(p["y"] for p in parts)


@pytest.mark.parametrize("theme, width", [("light", 1280), ("dark", 1280), ("light", 390), ("dark", 320)])
def test_marketing_is_accessible(studio, theme, width):
    page = marketing(studio, theme=theme, width=width)
    accessible(page)
    ask(page, WHICH)
    page.get_by_text("Show as a table").click()
    planner(page, base="0")
    accessible(page)
