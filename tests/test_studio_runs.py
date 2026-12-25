"""The list of runs, starting a plan, and comparing two runs."""

import json
import re
import time
from functools import cache

import pytest

from socio_sim.scenario import Scenario
from tests.studio import FILE, HOME, accessible
from tests.test_report import report
from tests.test_studio_running import begin
from tests.test_studio_setup import THREE, heading, is_saved

expect = pytest.importorskip("playwright.sync_api", reason="playwright not installed").expect

STARTERS = {"trail_shoe": "Trail shoe", "veg_box": "Weekly veg box", "bike_repair": "Bike repair"}
OLD = {"config": {}, "report_md": "# Report\nAll the text.", "manifest": {"config_hash": "a", "stream_hash": "b"}}
SHOWN = {"currency": "USD", "verdict": "The ads pay for themselves", "tone": "good", "views": 620_000,
         "saw": 38_000, "spend_minor": 500_000, "sales": 196.2, "sales_value_minor": 2_530_980,
         "return_on_spend": 5.06, "kept_minor": 971_500, "simulated_people": 300, "random_seed": 7}


@cache
def real():
    return report(Scenario.model_validate(FILE), verify_replay=False).model_dump(mode="json")


def saved(store, run_id, name, file=FILE, *, views=620_000, most=112, **headline):
    """A finished run with these figures, without running it."""
    whole = {**real(), "scenario": file,
             "campaigns": [{**real()["campaigns"][0], "views": views, "most_seen": most}]}
    store.save_run(run_id, name=name, scenario=file, plan_hash=run_id, elapsed_s=60.0, report=whole,
                   headline={**SHOWN, "views": views, "currency": file["currency"], **headline})


def budget(minor, **more):
    return {**FILE, "campaigns": [{"budget_minor": minor, "weeks": 4}], **more}


def row(page, name):
    return page.get_by_role("row").filter(has=page.get_by_role("rowheader").filter(has_text=name))


def menu(page, name, item):
    page.get_by_role("button", name=f"More for {name}").click()
    page.get_by_role("menuitem", name=item).click()


def table(page, name):
    """[[cells of a row], ...] without the head."""
    return page.get_by_role("table", name=name).locator("tbody tr").evaluate_all(
        "all => all.map(tr => [...tr.children].map(c => c.innerText.trim()))")


# -- starting a plan

def test_empty_list_invites_a_first_plan(studio):
    studio.live.ok("PUT", "/api/preferences", {"new_currency": "EUR"})
    page = studio.open()
    heading(page, HOME)
    expect(page.get_by_text("No runs yet. Start a plan above.")).to_be_visible()
    expect(page.get_by_role("table")).to_have_count(0)
    expect(page.get_by_role("heading", name="Not run yet")).to_have_count(0)
    expect(page.get_by_role("button", name=re.compile("ompare"))).to_have_count(0)
    page.get_by_role("button", name="Blank plan").click()
    heading(page, "What are you selling?")
    plan, = studio.live.ok("GET", "/api/plans")["plans"]
    file = studio.live.ok("GET", f"/api/plans/{plan['id']}")["file"]
    assert file == {"currency": "EUR", "products": [{}], "audience": {}, "campaigns": [{}]}


@pytest.mark.parametrize("starter", STARTERS)
def test_starter_opens_a_filled_in_plan(studio, starter):
    page = studio.open()
    page.get_by_role("button", name=STARTERS[starter]).click()
    heading(page, "What are you selling?")
    given = next(s["file"] for s in studio.live.ok("GET", "/api/controls")["starters"] if s["id"] == starter)
    expect(page.get_by_label("Product name")).to_have_value(given["products"][0]["name"])
    plan, = studio.live.ok("GET", "/api/plans")["plans"]
    assert studio.live.ok("GET", f"/api/plans/{plan['id']}")["file"] == given


def test_pressing_twice_starts_one_plan(studio):
    page = studio.open()
    page.get_by_role("button", name="Blank plan").dblclick()
    heading(page, "What are you selling?")
    assert len(studio.live.ok("GET", "/api/plans")["plans"]) == 1


def test_plans_not_run_yet_can_be_continued_copied_and_deleted(studio):
    studio.live.plan({**FILE, "name": "Half done"})
    studio.live.plan({"currency": "USD", "products": [{}], "audience": {}, "campaigns": [{}]})
    page = studio.open()
    waiting = page.get_by_role("region", name="Not run yet")
    expect(waiting.get_by_role("listitem")).to_contain_text(["New plan", "Half done"])
    menu(page, "Half done", "Duplicate")
    expect(waiting.get_by_role("listitem")).to_contain_text(["Half done copy", "New plan", "Half done"])
    menu(page, "New plan", "Delete")
    expect(waiting.get_by_role("listitem")).to_have_count(2)
    page.get_by_role("button", name="Undo").click()
    expect(waiting.get_by_role("listitem")).to_have_count(3)
    waiting.get_by_role("link", name="Continue Half done", exact=True).click()
    heading(page, "What are you selling?")
    expect(page.get_by_label("Product name")).to_have_value("Shoe")


def test_many_plans_not_run_yet_do_not_push_the_runs_away(studio):
    for n in range(8):
        studio.live.plan({**FILE, "name": f"Plan {n}"})
    page = studio.open()
    waiting = page.get_by_role("region", name="Not run yet")
    expect(waiting.get_by_role("listitem")).to_have_count(5)
    waiting.get_by_role("button", name="Show all 8").click()
    expect(waiting.get_by_role("listitem")).to_have_count(8)


# -- the list

def test_the_list_shows_each_run_in_its_own_currency(studio):
    saved(studio.live.store, "a", "Trail shoe launch")
    page = studio.open()
    expect(page.get_by_role("columnheader", name="Sales for each $1")).to_be_visible()
    cells = row(page, "Trail shoe launch").get_by_role("cell")
    expect(cells).to_have_text(["$5,000", "196", "$5.06", "$9,715", re.compile("Edit and run again")])
    expect(row(page, "Trail shoe launch")).to_contain_text("300 people")
    saved(studio.live.store, "b", "Laufschuh", {**FILE, "currency": "EUR"}, kept_minor=None, sales=3.42, return_on_spend=None)
    page.reload()
    expect(row(page, "Laufschuh").get_by_role("cell")).to_have_text(
        ["€5,000", "3.4", "No ads shown", "Cost not entered", re.compile("Edit and run again")])
    expect(page.get_by_role("columnheader", name="Sales for each 1 spent")).to_be_visible()


def test_edit_and_run_again_leaves_the_old_run_alone(studio):
    run = studio.live.run({**FILE, "name": "First try"})
    page = studio.open()
    row(page, "First try").get_by_role("button", name="Edit and run again").click()
    heading(page, "What are you selling?")
    page.get_by_label("Price", exact=True).fill("60")
    page.get_by_role("link", name="Review and run").click()
    begin(page)
    page.wait_for_url("**/summary")
    page.get_by_role("link", name="Runs", exact=True).click()
    expect(page.get_by_role("rowheader").filter(has_text="First try")).to_have_count(2)
    new, old = studio.live.ok("GET", "/api/runs")["saved"]
    assert old["id"] == run["id"] and studio.live.ok("GET", f"/api/runs/{old['id']}") == {**run, "same_plan": []}
    assert studio.live.ok("GET", f"/api/runs/{new['id']}")["plan"]["products"][0]["price_minor"] == 6000


def test_a_run_that_ends_appears_in_the_list(studio):
    page = studio.open()
    expect(page.get_by_text("No runs yet.")).to_be_visible()
    studio.live.ok("POST", f"/api/plans/{studio.live.plan(FILE)['id']}/run")
    page.get_by_role("button", name="Preferences").click()              # nothing here asks for the list again
    page.keyboard.press("Escape")
    page.evaluate("location.hash = '#/nowhere'")
    page.get_by_role("link", name="Runs", exact=True).click()
    expect(row(page, "Small")).to_be_visible()


def test_rename_a_run(studio):
    saved(studio.live.store, "a", "Trail shoe launch")
    page = studio.open()
    menu(page, "Trail shoe launch", "Rename")
    name = page.get_by_label("Name of this run")
    expect(name).to_be_focused()
    name.fill("Shoes, spring")
    name.press("Escape")
    expect(page.get_by_role("link", name="Trail shoe launch")).to_be_visible()
    menu(page, "Trail shoe launch", "Rename")
    name.fill("Shoes, spring")
    name.press("Enter")
    expect(page.get_by_role("link", name="Shoes, spring")).to_be_focused()
    assert studio.live.ok("GET", "/api/runs/a")["name"] == "Shoes, spring"


def test_delete_and_undo(studio):
    saved(studio.live.store, "a", "Trail shoe launch")
    page = studio.open()
    menu(page, "Trail shoe launch", "Delete")
    expect(page.get_by_text("No runs yet.")).to_be_visible()
    undo = page.get_by_role("button", name="Undo")
    expect(undo).to_be_focused()
    undo.click()
    expect(page.get_by_role("link", name="Trail shoe launch")).to_be_focused()
    menu(page, "Trail shoe launch", "Delete")
    expect(undo).to_be_visible()
    studio.live.store.purge(older_than_s=-1)                    # as after a minute
    studio.expect_error("404")
    undo.click()
    expect(page.get_by_text("Too late to bring it back.")).to_be_visible()


def test_menu_by_keyboard(studio):
    saved(studio.live.store, "a", "Trail shoe launch")
    page = studio.open()
    more = page.get_by_role("button", name="More for Trail shoe launch")
    more.press("Enter")
    items = page.get_by_role("menuitem")
    expect(items).to_have_text(["Rename", "Duplicate as a new plan", "Save plan to a file", "Delete"])
    expect(items.first).to_be_focused()
    page.keyboard.press("ArrowUp")
    expect(items.last).to_be_focused()
    page.keyboard.press("ArrowDown")
    page.keyboard.press("ArrowDown")
    expect(items.nth(1)).to_be_focused()
    page.keyboard.press("Escape")
    expect(items.first).to_be_hidden()
    expect(more).to_be_focused()
    page.keyboard.press("Enter")
    page.keyboard.press("ArrowDown")
    page.keyboard.press("Enter")
    expect(page.get_by_role("region", name="Not run yet")).to_contain_text("Trail shoe launch copy")


def test_names_are_only_ever_text(studio):
    for n, name in enumerate(("=1+1", "<b>Shoe</b>")):
        saved(studio.live.store, f"r{n}", name, {**FILE, "name": name})
        studio.live.plan({**FILE, "name": name})
    page = studio.open()
    expect(page.get_by_role("rowheader").get_by_role("link")).to_have_text(["<b>Shoe</b>", "=1+1"])
    expect(page.get_by_role("region", name="Not run yet").locator("b b")).to_have_count(0)
    page.goto(page.url.split("#")[0] + "#/compare/r0/r1")
    expect(page.get_by_role("columnheader", name="<b>Shoe</b>").first).to_be_visible()


def test_old_run_can_be_read_but_not_run_again(studio):
    studio.live.store.save("old", OLD, label="Last year")
    saved(studio.live.store, "a", "Trail shoe launch")
    page = studio.open()
    old = row(page, "Last year")
    expect(old).to_contain_text("Saved before plans existed, so it can be read but not run again")
    expect(old.get_by_role("button", name="Edit and run again")).to_have_count(0)
    expect(old.get_by_role("checkbox")).to_have_count(0)
    page.get_by_role("button", name="More for Last year").click()
    expect(page.get_by_role("menuitem")).to_have_text(["Rename", "Delete"])
    page.keyboard.press("Escape")
    old.get_by_role("link", name="Read").click()
    heading(page, "Last year")
    expect(page.get_by_text("All the text.")).to_be_visible()
    page.goto(page.url.split("#")[0] + "#/compare/a/old")
    heading(page, "These two can't be compared")


def test_200_runs_stay_quick(studio):
    for n in range(200):
        saved(studio.live.store, f"r{n}", f"Run {n}")
    page = studio.open()
    expect(page.get_by_role("rowheader")).to_have_count(200)
    page.evaluate("location.hash = '#/nowhere'")
    heading(page, "Nothing here")
    start = time.monotonic()
    page.evaluate("location.hash = '#/'")
    expect(page.get_by_role("rowheader")).to_have_count(200)
    assert time.monotonic() - start < 1


def test_the_list_that_did_not_load_says_so(studio):
    page = studio.open("/nowhere")
    studio.expect_error("ERR_FAILED")
    page.route("**/api/plans", lambda r: r.abort())
    page.get_by_role("link", name="Runs", exact=True).click()
    expect(page.get_by_text("SocioSim isn't answering.")).to_be_visible()
    expect(page.get_by_text("No runs yet.")).to_have_count(0)
    page.unroute("**/api/plans")
    page.get_by_role("button", name="Try again").click()
    expect(page.get_by_text("No runs yet.")).to_be_visible()


# -- files

def test_plan_saved_to_a_file_opens_again_unchanged(studio, tmp_path):
    file = {**THREE, "name": 'A/B: "test" 1.5'}
    saved(studio.live.store, "a", file["name"], file)
    page = studio.open()
    with page.expect_download() as kept:
        menu(page, file["name"], "Save plan to a file")
    path = tmp_path / kept.value.suggested_filename
    assert path.suffix == ".json" and "test" in path.name
    kept.value.save_as(path)
    page.get_by_label("Open a file").set_input_files(path)
    heading(page, "What are you selling?")
    plan, = studio.live.ok("GET", "/api/plans")["plans"]
    assert studio.live.ok("GET", f"/api/plans/{plan['id']}")["file"] == file


@pytest.mark.parametrize(("content", "why"), [
    (b"\x89PNG\r\n\x1a\n\x00\xff", "This is not a plan SocioSim can open."),
    (b"", "This file is empty."),
    (b"[1, 2]", "This is not a plan SocioSim can open."),
    (json.dumps({**FILE, "a": 1}).encode(), "SocioSim has no setting called a."),
    (json.dumps({**FILE, "schema_version": 2}).encode(), "This file was made by a newer version of SocioSim."),
    (b" " * 2_100_000, "This file is too big to be a plan."),
], ids=["picture", "empty", "list", "other", "newer", "huge"])
def test_wrong_file_says_what_is_wrong_and_keeps_the_page(studio, content, why):
    page = studio.open()
    studio.expect_error("422")
    page.get_by_label("Open a file").set_input_files({"name": "x.json", "mimeType": "application/json", "buffer": content})
    expect(page.get_by_text(why)).to_be_visible()
    heading(page, HOME)
    page.get_by_label("Open a file").set_input_files({"name": "x.json", "mimeType": "application/json", "buffer": json.dumps(FILE).encode()})
    heading(page, "What are you selling?")


def test_plan_menu_in_the_setup(studio):
    plan = studio.live.plan(FILE)["id"]
    page = studio.open(f"/plans/{plan}/audience")
    page.get_by_role("button", name="Small", exact=True).click()
    page.get_by_role("menuitem", name="Rename").click()
    heading(page, "Check it, then run it")
    expect(page.get_by_label("Name", exact=True)).to_be_focused()
    page.get_by_label("Name", exact=True).fill("Smaller")
    page.get_by_role("button", name="Smaller", exact=True).click()
    with page.expect_download() as kept:
        page.get_by_role("menuitem", name="Save to a file").click()
    assert kept.value.suggested_filename == "Smaller.json"
    assert json.loads(open(kept.value.path(), "rb").read()) == {**FILE, "name": "Smaller"}
    is_saved(page)
    page.get_by_role("button", name="Smaller", exact=True).click()
    page.get_by_role("menuitem", name="Duplicate").click()
    expect(page.get_by_role("button", name="Smaller copy", exact=True)).to_be_visible()
    assert plan not in page.url
    assert studio.live.ok("GET", f"/api/plans/{plan}")["file"]["name"] == "Smaller"


# -- comparing

def test_choosing_two_runs(studio):
    for n in "abc":
        saved(studio.live.store, n, f"Run {n}")
    page = studio.open()
    page.get_by_role("button", name="Choose 2 runs to compare").press("Enter")
    expect(page.get_by_text("Choose two runs first.")).to_be_visible()
    for n in "abc":                                             # the third takes the place of the first
        page.get_by_role("checkbox", name=f"Compare Run {n}").check()
    expect(page.get_by_role("checkbox", name="Compare Run a")).not_to_be_checked()
    page.get_by_role("button", name="Compare 2 runs").click()
    page.wait_for_url("**/compare/b/c")


def test_compare_two_runs_lists_what_differs(studio):
    saved(studio.live.store, "a", "Launch", budget(500_000))
    saved(studio.live.store, "b", "Double", budget(1_000_000, run={"simulated_people": 1000}), views=1_244_000,
          spend_minor=1_000_000, sales=417.1, return_on_spend=5.39, kept_minor=2_130_000, saw=40_000)
    page = studio.open("/compare/b/a")                          # the older one comes first
    heading(page, "Each dollar brings back about the same in both")
    expect(page.get_by_text("The gap is 6.5%. Eight runs of one plan with 300 people, changing only the random seed, differed by up to 8%.")).to_be_visible()
    assert table(page, "What is different") == [["Budget", "$5,000", "$10,000"], ["Simulated people", "100 people", "1,000 people"]]
    assert table(page, "What happened") == [
        ["Spent", "$5,000", "$10,000", "+100%"], ["Ad views", "620,000", "1,244,000", "+101%"],
        ["People who saw an ad", "38,000", "40,000", "+5%"],
        ["Most times one person saw the same ad", "112", "112", "Same"], ["Sales from ads", "196", "417", "+113%"],
        ["Sales for each $1 spent", "$5.06", "$5.39", "+7%"], ["Left after costs and ads", "$9,715", "$21,300", "+119%"]]
    expect(page.get_by_text("Read the bigger budget as a best case")).to_be_visible()


def test_compare_says_which_run_does_better(studio):
    saved(studio.live.store, "a", "Launch", budget(500_000), kept_minor=-20_000)
    saved(studio.live.store, "b", "Launch", budget(500_000, products=[{**FILE["products"][0], "price_minor": 9900}]), return_on_spend=9.0)
    page = studio.open("/compare/a/b")
    expect(page.get_by_role("heading", level=1)).to_have_text(re.compile(r"^Launch \(.+\) brings back more for each dollar$"))
    expect(page.get_by_text("The gap is 78%, more than the 8% seen between eight runs of one plan.")).to_be_visible()
    assert table(page, "What is different") == [["Price", "$50", "$99"]]
    assert table(page, "What happened")[-1] == ["Left after costs and ads", "−$200", "$9,715", "+$9,915"]
    expect(page.get_by_text("Read the bigger budget as a best case")).to_have_count(0)


def test_compare_two_currencies_leaves_money_out(studio):
    saved(studio.live.store, "a", "Dollars", budget(500_000))
    saved(studio.live.store, "b", "Euros", {**FILE, "currency": "EUR", "campaigns": [
        {"budget_minor": 500_000, "weeks": 4, "market_cpm_minor": 800}]})
    page = studio.open("/compare/a/b")
    heading(page, "Two currencies, so amounts are left out")
    assert table(page, "What is different") == [["Currency", "US dollars (USD)", "Euros (EUR)"]]
    assert [r[0] for r in table(page, "What happened")] == [
        "Ad views", "People who saw an ad", "Most times one person saw the same ad", "Sales from ads"]


@pytest.mark.parametrize(("seed", "said"), [(7, "Nothing. These are two runs of the same plan."),
                                            (8, "Only the random seed. The gaps below are chance.")])
def test_compare_two_runs_of_one_plan(studio, seed, said):
    for n, s in (("a", 7), ("b", seed)):
        saved(studio.live.store, n, f"Run {n}", {**FILE, "run": {**FILE["run"], "random_seed": s}}, random_seed=s)
    page = studio.open("/compare/a/b")
    expect(page.get_by_text(said)).to_be_visible()
    expect(page.get_by_role("table", name="What is different")).to_have_count(0)


def test_compare_with_plans_of_different_length(studio):
    saved(studio.live.store, "a", "Three", THREE, return_on_spend=None, spend_minor=0)
    saved(studio.live.store, "b", "One", {**FILE, "products": THREE["products"][:1], "campaigns": [{"budget_minor": 100, "weeks": 1}]})
    page = studio.open("/compare/a/b")
    heading(page, "Three and One, side by side")                # one of them spent nothing
    different = dict((r[0], r[1:]) for r in table(page, "What is different"))
    assert different["Product 2"] == ["Sock", "None"] and different["Product 3"] == ["Lace", "None"]
    assert different["Campaign 3"] == ["$3 for Shoe", "None"]


def test_compare_with_a_run_that_is_gone(studio):
    saved(studio.live.store, "a", "Launch")
    studio.expect_error("404")
    heading(studio.open("/compare/a/zzz"), "Nothing here")


@pytest.mark.parametrize("theme", ["light", "dark"])
@pytest.mark.parametrize("width", [1440, 700, 390, 320])
@pytest.mark.parametrize("page", ["runs", "compare"])
def test_runs_and_compare_are_accessible(studio, page, theme, width):
    saved(studio.live.store, "a", "Trail shoe launch with a rather long name", budget(500_000))
    saved(studio.live.store, "b", "Double", budget(1_000_000), spend_minor=999_999_999, kept_minor=-123_456_789)
    if page == "compare":
        shown = studio.open("/compare/a/b", theme=theme, width=width)
        expect(shown.get_by_role("table")).to_have_count(2)
        return accessible(shown)
    studio.live.store.save("old", OLD, label="Last year")
    studio.live.plan(FILE)
    shown = studio.open(theme=theme, width=width)
    expect(shown.get_by_role("rowheader")).to_have_count(3)
    accessible(shown)
    shown.get_by_role("button", name="More for Double").click()
    box = shown.get_by_role("menu").bounding_box()
    assert box["x"] >= 0 and box["x"] + box["width"] <= width
    accessible(shown)
    shown.get_by_role("menuitem", name="Rename").click()
    accessible(shown)
