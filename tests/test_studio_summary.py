"""Summary, and what surrounds every page of a result."""

import json
import re

import pytest

from tests.studio import accessible, as_typed, judged_again, keep, trail, trail_report
from tests.test_studio_setup import heading

expect = pytest.importorskip("playwright.sync_api", reason="playwright not installed").expect

ABOUT = "About $9,700 left after product and ads"
FIGURES = ["$4,999", "38,000", "196", "$5.05", "$9,690"]
CLICK, BUY = "Views that get a click", "Clicks that lead to a sale"


def result(studio, report=None, tab="summary", **options):
    keep(studio.live.store, report or trail_report())
    return studio.open(f"/runs/trail/{tab}", **options)


def figures(page):
    return page.locator(".figures dd b").all_inner_texts()


def dots(page):
    """(all, red)"""
    return page.locator(".dots circle").count(), page.locator(".dots circle.neg").count()


def table(page):
    """The launches as [[cell, ...], ...]"""
    return page.locator(".launches table tbody tr").evaluate_all("all => all.map(r => [...r.cells].map(c => c.textContent))")


def lever(page, name):
    return page.get_by_role("slider", name=name)


def track(page, name):
    """Where the lever is on the screen: (left, middle, width)"""
    lever(page, name).scroll_into_view_if_needed()
    box = lever(page, name).bounding_box()
    return box["x"], box["y"] + box["height"] / 2, box["width"]


def two_campaigns():
    report = trail_report()
    report["scenario"]["products"].append({"name": "Sock", "price_minor": 1500, "unit_cost_minor": 500})
    report["scenario"]["campaigns"].append({"product": 1, "budget_minor": 500_000, "weeks": 4})
    report["campaigns"].append(json.loads(json.dumps(report["campaigns"][0])) | {"product": "Sock"})
    return judged_again(report)


# -- the answer

def test_summary_shows_the_runs_figures(studio):
    page = result(studio)
    heading(page, ABOUT)
    assert figures(page) == FIGURES
    small = page.locator(".figures dd small").all_inner_texts()
    assert small == ["of a $5,000 budget", "of 48,167 who match your choices", "59 to 411", "$1.52 to $10.61", "−$593 to $25,848"]


def test_heading_verdict_and_launches_agree(studio):
    page = result(studio)
    expect(page.locator(".lede")).to_have_text(
        "The ads pay for themselves at the rates you expect, but not at your low guesses. "
        "11 of 50 possible launches lose money.")
    assert dots(page) == (50, 11)
    rows = table(page)
    assert len(rows) == 50 and sum(r[-1].startswith("−") for r in rows) == 11
    zero = page.locator(".dots .zero").evaluate("e => e.getBoundingClientRect().x")
    middles = page.locator(".dots circle").evaluate_all(
        "all => all.map(c => { const b = c.getBoundingClientRect(); return [c.classList.contains('neg'), b.x + b.width / 2]; })")
    assert all((x < zero) == red for red, x in middles)
    expect(page.get_by_role("img", name=re.compile(
        r"50 possible launches\. 8 in 10 land between −\$2,299 and \$34,826\. 11 of 50 possible launches lose money\."))).to_be_visible()


def test_the_launches_are_called_guesses(studio):
    page = result(studio)
    expect(page.locator(".launches")).to_contain_text(
        "We assume each real rate lands between your low and high guess half of the time. "
        "The dots follow from your guesses. They are not a forecast.")


@pytest.mark.parametrize("name, value, says", [
    ("Spent on ads", "$4,999", ["620,000 views at $8.06 for each 1,000", "our assumption"]),
    ("People who saw an ad", "38,000", ["228 of 300 simulated people, each standing for about 167",
                                       "44 kept ad-free to compare, and 17 who never came across it"]),
    ("Sales from ads", "196", ["620,000 views, 3,917 clicks, and 5% of clicks buy", "Your normal sales are not included"]),
    ("Sales for each $1 spent", "$5.05", ["$25,265 divided by $4,999", "$1.72 or more"]),
    ("Left after product and ads", "$9,690", ["196 sales, $75 kept from each, less $4,999 of ads", "card fees"])])
def test_every_figure_explains_itself(studio, name, value, says):
    page = result(studio)
    button = page.get_by_role("button", name=f"{name}: {value}. What is this?")
    box = page.get_by_role("dialog", name=name)
    button.click()
    for text in says:
        expect(box).to_contain_text(text)
    page.keyboard.press("Escape")
    expect(box).to_be_hidden()
    expect(button).to_be_focused()
    page.keyboard.press("Enter")
    expect(box).to_be_visible()


def test_an_explanation_opens_again_right_after_escape(studio):
    """The browser reports that a box closed a moment after it did. A press in between counts."""
    page = result(studio)
    page.get_by_role("button", name="Sales from ads: 196. What is this?").click()
    box = page.get_by_role("dialog", name="Sales from ads")
    expect(box).to_be_visible()
    box.evaluate("async (d) => { d.requestClose(); await null; document.activeElement.click(); }")
    page.wait_for_timeout(300)
    expect(box).to_be_visible()


# -- the levers

def test_a_lever_moves_heading_figures_dots_and_table_together(studio):
    page = result(studio)
    lever(page, BUY).press("Home")
    heading(page, "About $5,000 short after product and ads")
    assert figures(page) == ["$4,999", "38,000", "0", "$0.00", "−$4,999"]
    assert dots(page) == (50, 50)
    assert {(r[2], r[3], r[4]) for r in table(page)} == {("0.0%", "0", "−$4,999")}
    expect(page.locator(".lede")).to_contain_text("All 50 possible launches lose money.")
    expect(page.locator(".lev", has_text=BUY).locator("output")).to_have_text("0.0%")
    lever(page, BUY).press("End")
    heading(page, re.compile(r"^About \$\d\d,000 left"))
    expect(lever(page, BUY)).to_have_attribute("aria-valuetext", "12.2%")


def test_the_handle_sits_on_its_line(studio):
    page = result(studio)
    rail, slider = page.locator(".rail").first.bounding_box(), lever(page, CLICK).bounding_box()
    assert rail == slider


def test_price_and_cost_move_from_half_to_one_and_a_half(studio):
    page = result(studio)
    price, output = lever(page, "Price"), page.locator(".lev", has_text="Price").locator("output")
    price.press("Home")
    expect(output).to_have_text("$65")
    price.press("End")
    expect(output).to_have_text("$193")
    lever(page, "Price").press("Home")
    lever(page, "Cost of one sale").press("End")
    expect(page.get_by_text("At this price the ads can't pay for themselves.")).to_be_visible()


def test_a_fast_drag_never_mixes_answers(studio):
    """A slow server, and a hand that does not wait: what is shown is always one answer."""
    page = result(studio)
    page.route("**/what-if?*", lambda route: (page.wait_for_timeout(40), route.continue_()))
    page.evaluate("""() => { window.seen = new Set(); const look = () => {
        const all = [...document.querySelectorAll('.figures dd b')].map(b => b.textContent);
        seen.add([document.querySelector('h1').textContent, all[2], all[4], document.querySelectorAll('.dots .neg').length,
          [...document.querySelectorAll('.launches tbody tr')].filter(r => r.lastChild.textContent.startsWith('−')).length].join('|'));
        requestAnimationFrame(look); }; look(); }""")
    x, y, width = track(page, BUY)
    page.mouse.move(x + width * .4, y)
    page.mouse.down()
    for i in range(12):
        page.mouse.move(x + width * (.4 - i * .03), y)
    page.mouse.up()
    page.wait_for_timeout(500)
    seen = [s.split("|") for s in page.evaluate("[...seen]")]
    assert len(seen) > 2
    for head, sales, kept, red, below in seen:
        amount = int(kept.replace("−", "-").replace("$", "").replace(",", ""))
        assert abs(amount - (int(sales) * 75 - 4999)) <= 40, (sales, kept)
        assert head.startswith(f"About ${abs(float(f'{amount:.2g}')):,.0f} {'short' if amount < 0 else 'left'}"), (head, kept)
        assert red == below
    sold = [float(s[1]) for s in seen]
    assert sold == sorted(sold, reverse=True), "an older answer came back"


def test_only_the_latest_answer_counts(studio):
    page, held = result(studio), []
    page.route("**/what-if?*", lambda route: route.continue_() if held else held.append(route))
    lever(page, BUY).press("Home")
    lever(page, BUY).press("End")
    expect(lever(page, BUY)).to_have_attribute("aria-valuetext", "12.2%")       # it follows the hand
    heading(page, ABOUT)                                                       # the page waits
    held[0].continue_()
    heading(page, re.compile(r"^About \$\d\d,000 left"))
    page.wait_for_timeout(300)
    assert dots(page)[1] < 11


def test_a_failed_answer_puts_the_lever_back(studio):
    page = result(studio)
    studio.expect_error("500")
    page.route("**/what-if?*", lambda route: route.fulfill(status=500, json={"error": "It broke."}))
    lever(page, BUY).press("Home")
    expect(page.locator(".toast")).to_contain_text("That change could not be worked out. It broke.")
    expect(lever(page, BUY)).to_have_attribute("aria-valuetext", "5.0%")
    heading(page, ABOUT)
    assert figures(page) == FIGURES
    page.unroute("**/what-if?*")
    lever(page, BUY).press("Home")
    heading(page, "About $5,000 short after product and ads")


def test_back_to_your_plan(studio):
    page = result(studio)
    back = page.get_by_role("button", name="Back to your plan")
    lever(page, CLICK).press("Home")
    lever(page, "Price").press("Home")
    heading(page, "About $5,000 short after product and ads")
    back.click()
    heading(page, ABOUT)
    assert figures(page) == FIGURES
    assert [lever(page, x).get_attribute("aria-valuetext") for x in (CLICK, BUY, "Price", "Cost of one sale")] == [
        "0.76%", "5.0%", "$129", "$54"]


def test_the_result_is_read_out_when_the_lever_is_let_go(studio):
    page = result(studio)
    said = page.locator("main [role=status]")
    x, y, width = track(page, BUY)
    page.mouse.move(x + width * .4, y)
    page.mouse.down()
    page.mouse.move(x + 14, y)
    heading(page, re.compile("short after product and ads"))
    expect(said).to_be_empty()
    page.mouse.up()
    expect(said).to_contain_text("short after product and ads. ")


def test_no_clicks_means_no_levers(studio):
    page = result(studio, trail(campaign={"click_rate": 0, "click_rate_low": 0, "click_rate_high": 0}))
    heading(page, "About $5,000 short after product and ads")
    for name in (CLICK, BUY, "Price", "Cost of one sale"):
        expect(lever(page, name)).to_be_disabled()
    expect(page.get_by_text("With a click rate of 0 there is nothing to work out here.")).to_be_visible()


def test_what_moves_the_result_most_changes_places(studio):
    page = result(studio)
    rows = page.locator(".moves tbody th")
    assert rows.all_inner_texts()[0] == "Price"
    lever(page, "Price").press("Home")
    lever(page, "Cost of one sale").press("End")
    expect(rows).to_have_text(["Cost of one sale", "Price", CLICK, BUY])       # $81 to make, sold for $65
    lever(page, "Price").press("End")
    lever(page, "Cost of one sale").press("Home")
    expect(rows).to_have_text(["Price", CLICK, BUY, "Cost of one sale"])


# -- one at a time

def test_play_one_by_one_and_stop(studio):
    page = result(studio)
    page.get_by_role("button", name="Play them one by one").click()
    expect(page.locator(".lede")).to_contain_text(re.compile(
        r"^Launch 1 of 50: \d+\.\d\d% of views click, \d+\.\d% of those buy, \d+ sales\."))
    heading(page, re.compile(r"^\$[\d,]+ (left|short) after product and ads$"))
    expect(page.locator(".dots .on")).to_have_count(1)
    expect(page.locator(".lede")).to_contain_text("Launch 3 of 50:")
    page.get_by_role("button", name="Show all 50").click()
    heading(page, ABOUT)
    expect(page.locator(".dots .on")).to_have_count(0)


def test_moving_a_lever_ends_the_play(studio):
    page = result(studio)
    page.get_by_role("button", name="Play them one by one").click()
    expect(page.locator(".dots .on")).to_have_count(1)
    lever(page, BUY).press("Home")
    heading(page, "About $5,000 short after product and ads")
    expect(page.get_by_role("button", name="Play them one by one")).to_be_visible()


@pytest.mark.parametrize("still", [False, True])
def test_the_opening_plays_once_and_not_with_reduced_motion(studio, still):
    page = result(studio, still=still)
    opening = page.locator(".result.drop")
    expect(opening).to_have_count(0 if still else 1)
    page.get_by_role("link", name="Runs", exact=True).click()
    page.get_by_role("link", name="Trail shoe launch").click()
    heading(page, ABOUT)
    expect(opening).to_have_count(0)


def test_nothing_else_moves_when_playing_starts_or_the_table_opens(studio):
    page = result(studio)
    top = "() => [...document.querySelectorAll('.figures, #possible, .side .btn')].map(e => Math.round(e.getBoundingClientRect().top + scrollY))"
    before = page.evaluate(top)
    page.get_by_text("Show as a table").click()
    assert page.evaluate(top) == before
    page.get_by_role("button", name="Play them one by one").click()
    expect(page.locator(".lede")).to_contain_text("Launch 1 of 50")
    assert page.evaluate(top) == before


def test_keyboard_moves_without_animation(studio):
    page = result(studio, still=False)
    page.wait_for_timeout(900)
    slow = "() => document.getAnimations().filter(a => a.playState === 'running').length"
    lever(page, BUY).press("Home")
    heading(page, "About $5,000 short after product and ads")
    assert page.evaluate(slow) == 0
    x, y, width = track(page, BUY)
    page.mouse.click(x + width * .8, y)
    page.wait_for_function(f"() => ({slow})() > 0")       # bare text would need eval


# -- other plans

def test_missing_cost_says_what_to_enter_and_links_there(studio):
    page = result(studio, trail(product={"unit_cost_minor": None}))
    heading(page, "About 200 sales from ads")
    expect(page.locator(".figures")).to_contain_text("Needs what one sale costs you")
    expect(page.locator(".dots .zero")).to_have_count(0)
    assert dots(page) == (50, 0)
    expect(lever(page, "Cost of one sale")).to_have_count(0)
    page.locator(".figures").get_by_role("button", name="Needs what one sale costs you").click()
    heading(page, "What are you selling?")
    expect(page.get_by_label("Cost of one sale")).to_be_focused()
    plan, = studio.live.ok("GET", "/api/plans")["plans"]
    assert plan["name"] == "Trail shoe launch"


@pytest.mark.parametrize("plan, head, second", [
    ({"goal": "known"}, "About 38,000 people saw an ad", "About $9,700 left after product and ads. The ads pay"),
    ({"worth_it_if": "target", "target_cost_minor": 4_000}, "About $26 in ads for each sale",
     "Each sale costs less than your target at the rates you expect, but not at your low guesses."),
    ({"goal": "sign_ups"}, ABOUT, "The ads pay for themselves")])
def test_goal_target_and_sign_ups_change_the_heading(studio, plan, head, second):
    page = result(studio, trail(**plan))
    heading(page, head)
    expect(page.locator(".lede")).to_contain_text(second)
    if "target_cost_minor" in plan:
        target = page.locator(".dots .zero").evaluate("e => e.getBoundingClientRect().x")
        expect(page.locator(".dots")).to_contain_text("Your target, $40")
        red = page.locator(".dots .neg").evaluate_all("all => all.map(c => c.getBoundingClientRect().x)")
        assert len(red) > 10 and min(red) >= target
    if plan.get("goal") == "sign_ups":
        words = page.locator("main").inner_text().lower()
        assert "sign-ups from ads" in words and not re.search(r"\bsales?\b", words)


def test_launches_without_a_sale_stand_at_the_end(studio):
    few = trail(worth_it_if="target", target_cost_minor=4_000, ran={"views": 3_000, "spend_minor": 2_400, "clicks": 22.8})
    page = result(studio, few)
    expect(page.locator(".dots")).to_contain_text("No sale")
    assert {r[-1] for r in table(page)[-10:]} == {"No sale"}
    assert dots(page)[0] == 50


@pytest.mark.parametrize("ran, text, red", [
    ({"spend_minor": 90_000_000}, "The ads lose money, even at your high guesses. All 50 possible launches lose money.", 50),
    ({"spend_minor": 1_000, "clicks": 400_000}, "None of the possible launches loses money.", 0),
    ({"spend_minor": 50_000}, "Fewer than 1 in 50 possible launches lose money.", 0)])
def test_every_launch_loses_and_none_loses(studio, ran, text, red):
    page = result(studio, trail(ran=ran))
    expect(page.locator(".lede")).to_contain_text(text)
    assert dots(page) == (50, red)


def test_second_currency_shows_rate_date_and_source(studio):
    now = studio.live.ok("GET", "/api/preferences")["preferences"]
    studio.live.ok("PUT", "/api/preferences", now | {"also_show": "EUR", "rates": {
        "USD/EUR": {"value": "0.92", "as_of": "2026-12-24", "source": "ECB"}}})
    page = result(studio)
    expect(page.locator(".figures")).to_contain_text("about €4,599")
    expect(page.locator(".figures")).to_contain_text("about €8,915")
    expect(page.get_by_text("Amounts in EUR use 1 USD = 0.92 EUR. European Central Bank, December 24, 2026.")).to_be_visible()


NEVER = {"views": 0, "spend_minor": 0, "clicks": 0, "saw": 0, "top_fifth_share": None, "most_seen": 0}


@pytest.mark.parametrize("why, says, fix, field", [
    ("no budget", "There was no money to spend.", "Enter a budget", "Budget"),
    ("highest price below the market", "below the market price", "Change the most you pay", "Most you'd pay for 1,000 views"),
    ("too few simulated people for a budget this small", "Each simulated person stands for many",
     "Choose more simulated people", "Exact number of people"),
    ("no simulated person matches", "Nobody in the simulation matches", "Widen your audience", "13 to 17")])
def test_plan_without_ads(studio, why, says, fix, field):
    page = result(studio, trail(ran=NEVER | {"why_no_views": why}))
    heading(page, "The ads did not run")
    expect(page.locator("main")).to_contain_text(says)
    for gone in (".dots", ".figures", "input[type=range]", ".moves"):
        expect(page.locator(gone)).to_have_count(0)
    page.get_by_role("button", name=fix).click()
    expect(page.get_by_label(field, exact=True)).to_be_focused()


def test_plan_with_two_campaigns(studio):
    page = result(studio, two_campaigns())
    heading(page, "About $6,600 left after product and ads")
    assert figures(page)[0] == "$9,998"
    expect(page.locator("input[type=range]")).to_have_count(0)
    expect(page.get_by_text("Choose one of your ads to change its rates, price or cost.")).to_be_visible()
    assert dots(page)[0] == 50
    page.get_by_role("radio", name="Campaign 2, Sock").check()
    heading(page, "About $3,000 short after product and ads")
    expect(page.get_by_role("radio", name="Campaign 2, Sock")).to_be_focused()
    expect(page.locator("input[type=range]")).to_have_count(4)
    lever(page, "Price").press("End")
    heading(page, re.compile("^About"))
    page.get_by_role("radio", name="All ads").check()
    heading(page, "About $6,600 left after product and ads")


def test_a_campaign_that_did_not_run_beside_one_that_did(studio):
    report = two_campaigns()
    report["campaigns"][1].update(NEVER | {"why_no_views": "no budget"})
    report["campaigns"][1]["verdict"]["expected"]["clicks"] = 0
    page = result(studio, judged_again(report))
    heading(page, ABOUT)
    expect(page.locator(".risks")).to_contain_text("Campaign 2 did not run")
    page.get_by_role("radio", name="Campaign 2, Sock").check()
    heading(page, "The ads did not run")
    page.get_by_role("radio", name="All ads").check()
    heading(page, ABOUT)


def test_another_currency_without_cents(studio):
    report = trail(currency="JPY", product={"price_minor": 12_900, "unit_cost_minor": 5_400},
                   campaign={"market_cpm_minor": 800})
    page = result(studio, report)
    heading(page, "About ¥970,000 left after product and ads")
    assert figures(page)[0] == "¥499,923"
    expect(page.locator(".figures")).to_contain_text("Sales for each ¥1 spent")


# -- before you spend

def risks(page):
    return page.locator(".risks b").all_inner_texts()


def test_before_you_spend_lists_what_applies(studio):
    page = result(studio)
    assert risks(page) == ["Nobody entered the click rate", "Nobody entered the purchase rate", "A few people saw most of the ads",
                           "The comparison with ad-free people can't tell yet"]
    expect(page.locator(".risks")).to_contain_text("The top fifth got 63% of the views. One person saw 112.")
    page.get_by_role("link", name="See the spread").click()
    expect(page).to_have_url(re.compile("#/runs/trail/marketing$"))


def test_before_you_spend_leaves_out_what_does_not(studio):
    rates = {"click_rate": .01, "click_rate_low": .005, "click_rate_high": .02,
             "purchase_rate": .04, "purchase_rate_low": .02, "purchase_rate_high": .06}
    fine = {"top_fifth_share": .3, "ad_free": {"people": 44, "buyers": 3, "low": .01, "high": .03, "can_tell": True}}
    page = result(studio, trail(campaign=rates, ran=fine))
    expect(page.get_by_role("heading", name="Before you spend")).to_have_count(0)
    long = trail(campaign=rates | {"weeks": 12}, ran=fine | {"spend_minor": 310_000}) | {"weeks": 12}
    keep(studio.live.store, long, "long")
    page.goto(page.url.replace("trail/summary", "long/summary"))
    expect(page.locator(".risks b")).to_have_text(["Only 62% of the budget was spent", "Only the first 4 of 12 weeks were simulated"])


# -- around every page of a result

def test_every_page_has_tabs_name_and_actions(studio):
    page, asked = result(studio), []
    page.on("request", lambda r: asked.append(r.url) if r.url.endswith("/api/runs/trail") else None)
    tabs = page.get_by_role("navigation", name="Results")
    assert tabs.get_by_role("link").all_inner_texts() == ["Summary", "Feed", "Marketing", "Evidence"]
    expect(tabs.get_by_role("link", name="Summary")).to_have_attribute("aria-current", "page")
    expect(page.locator(".bar")).to_have_text("Trail shoe launch")
    tabs.get_by_role("link", name="Feed").click()
    expect(tabs.get_by_role("link", name="Feed")).to_have_attribute("aria-current", "page")
    tabs.get_by_role("link", name="Summary").click()
    heading(page, ABOUT)
    assert asked == []                  # changing tabs does not load the run again


def test_edit_and_run_again_makes_one_new_plan(studio):
    page = result(studio)
    page.get_by_role("button", name="Edit and run again").dblclick()
    heading(page, "What are you selling?")
    plan, = studio.live.ok("GET", "/api/plans")["plans"]
    assert as_typed(studio.live.ok("GET", f"/api/plans/{plan['id']}")["file"]) == trail_report()["scenario"]


def test_save_report_keeps_everything(studio):
    page = result(studio)
    page.get_by_role("button", name="Save report").click()
    with page.expect_download() as saved:
        page.get_by_role("menuitem", name="Everything, for a check").click()
    assert saved.value.suggested_filename == "Trail shoe launch, everything.json"
    file = json.loads(saved.value.path().read_text(encoding="utf-8"))
    assert file == {"plan": trail_report()["scenario"], "report": trail_report()}


@pytest.mark.parametrize("theme", ["light", "dark"])
@pytest.mark.parametrize("width", [1440, 320])
def test_summary_is_accessible(studio, theme, width):
    page = result(studio, theme=theme, width=width)
    page.get_by_text("Show as a table").click()
    accessible(page)
    page.get_by_role("button", name="Play them one by one").click()
    accessible(page)
    page.get_by_role("button", name="Spent on ads: $4,999. What is this?").click()
    accessible(page)
