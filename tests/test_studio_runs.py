"""The list of runs, starting a plan, and comparing two runs."""

import json
import re
import time
from functools import cache

import pytest

from socio_sim.scenario import Scenario
from tests.studio import FILE, HOME, accessible, as_typed, keep, trail, trail_report
from tests.test_report import report
from tests.test_studio_running import begin
from tests.test_studio_setup import THREE, bare, heading, is_saved

expect = pytest.importorskip("playwright.sync_api", reason="playwright not installed").expect

STARTERS = {"trail_shoe": "Trail shoe", "veg_box": "Weekly veg box", "bike_repair": "Bike repair"}
OLD = {"config": {}, "report_md": "# Report\nAll the text.", "manifest": {"config_hash": "a", "stream_hash": "b"}}
SHOWN = {"currency": "USD", "verdict": "The ads pay for themselves", "tone": "good", "views": 620_000,
         "saw": 38_000, "spend_minor": 500_000, "sales": 196.2, "sales_value_minor": 2_530_980,
         "return_on_spend": 5.06, "kept_minor": 971_500, "simulated_people": 300, "random_seed": 7,
         "low_minor": -230_000, "high_minor": 3_480_000, "losing": 11}


@cache
def real():
    return report(Scenario.model_validate(FILE), verify_replay=False).model_dump(mode="json")


def saved(store, run_id, name, file=FILE, *, views=620_000, most=112, **headline):
    """A finished run with these figures, without running it."""
    whole = {**real(), "scenario": file,
             "campaigns": [{**real()["campaigns"][0], "views": views, "most_seen": most} for _ in file["campaigns"]]}
    store.save_run(run_id, name=name, scenario=file, plan_hash=run_id, elapsed_s=60.0, report=whole,
                   headline={**SHOWN, "views": views, "currency": file["currency"], **headline})


def budget(minor, **more):
    return {**FILE, "campaigns": [{"budget_minor": minor, "weeks": 4}], **more}


def double():
    """The stored run with twice the budget."""
    return trail(name="Double budget", campaign={"budget_minor": 1_000_000},
                 ran={"views": 1_248_600, "spend_minor": 999_800, "clicks": 8020})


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
    # Started from another folder, SocioSim finds nothing. It has to say where it looked.
    folder = studio.live.ok("GET", "/api/preferences")["folder"]
    where = page.get_by_text(f"Plans and runs are read from {folder}. If yours are missing, start SocioSim once from the folder you used before. They are then copied here.")
    expect(where).to_be_visible()
    expect(page.get_by_role("table")).to_have_count(0)
    expect(page.get_by_role("heading", name="Not run yet")).to_have_count(0)
    expect(page.get_by_role("button", name=re.compile("ompare"))).to_have_count(0)
    page.get_by_role("button", name="Blank plan").click()
    heading(page, "What are you selling?")
    plan, = studio.live.ok("GET", "/api/plans")["plans"]
    file = studio.live.ok("GET", f"/api/plans/{plan['id']}")["file"]
    assert bare(file) == {"currency": "EUR", "products": [{}], "audience": {}, "campaigns": [{}]}


@pytest.mark.parametrize("starter", STARTERS)
def test_starter_opens_a_filled_in_plan(studio, starter):
    page = studio.open()
    page.get_by_role("button", name=STARTERS[starter]).click()
    heading(page, "What are you selling?")
    given = next(s["file"] for s in studio.live.ok("GET", "/api/controls")["starters"] if s["id"] == starter)
    expect(page.get_by_label("Product name")).to_have_value(given["products"][0]["name"])
    plan, = studio.live.ok("GET", "/api/plans")["plans"]
    assert as_typed(studio.live.ok("GET", f"/api/plans/{plan['id']}")["file"]) == given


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

def test_runs_show_where_8_in_10_launches_land(studio):
    keep(studio.live.store, trail_report(), "a")
    keep(studio.live.store, double(), "b")
    page = studio.open()
    expect(page.get_by_role("columnheader")).to_have_text(
        ["Run", "Spent", "Left after product and ads, 8 in 10 launches", "Expected", "Lose money", "Actions"])
    one, two = row(page, "Trail shoe launch"), row(page, "Double budget")
    expect(one.get_by_role("cell")).to_have_text(["$4,999", "", "$9,690", "11 of 50", re.compile("Edit and run again")])
    expect(two.get_by_role("cell")).to_have_text(["$9,998", "", "$20,077", "10 of 50", re.compile("Edit and run again")])
    expect(one).to_contain_text("300 people")
    expect(one.get_by_role("img", name="−$2,299 to $34,826")).to_be_visible()
    expect(two.get_by_role("img", name="−$4,298 to $71,752")).to_be_visible()

    def at(which, part):                                        # (left, right) on the screen
        box = which.locator(f".land {part}").bounding_box()
        return box["x"], box["x"] + box["width"]
    dollar = (at(two, "i")[1] - at(two, "i")[0]) / 76_050       # one scale for every bar
    assert at(one, "u")[0] == pytest.approx(at(two, "u")[0], abs=1)
    for which, low, kept, high in ((one, -2299, 9690, 34826), (two, -4298, 20077, 71752)):
        zero = at(which, "u")[0]
        assert at(which, "i") == pytest.approx((zero + low * dollar, zero + high * dollar), abs=2)
        assert sum(at(which, "b")) / 2 == pytest.approx(zero + kept * dollar, abs=2)
    expect(page.get_by_text("All runs share one scale")).to_be_visible()


def test_the_break_even_line_stays_off_the_words_on_a_phone(studio):
    saved(studio.live.store, "a", "Trail shoe launch")
    page = studio.open(width=390)
    line = page.locator(".land u").bounding_box()
    cells = [c.bounding_box() for c in row(page, "Trail shoe launch").get_by_role("cell").all()]
    assert line["y"] >= cells[1]["y"] + 18 and line["y"] + line["height"] <= cells[2]["y"]


def test_runs_in_two_currencies_have_no_shared_bar(studio):
    saved(studio.live.store, "a", "Trail shoe launch")
    saved(studio.live.store, "b", "Laufschuh", {**FILE, "currency": "EUR"})
    page = studio.open()
    expect(row(page, "Laufschuh").get_by_role("cell")).to_have_text(
        ["€5,000", "−€2,300 to €34,800", "€9,715", "11 of 50", re.compile("Edit and run again")])
    expect(row(page, "Trail shoe launch").get_by_role("cell").nth(1)).to_have_text("−$2,300 to $34,800")
    expect(page.locator(".land i")).to_have_count(0)
    expect(page.get_by_text("All runs share one scale")).to_have_count(0)


def test_a_run_saved_before_this_says_so(studio):
    unknown = dict.fromkeys(("low_minor", "high_minor", "losing"))
    saved(studio.live.store, "a", "Trail shoe launch", **unknown)
    saved(studio.live.store, "b", "No cost", kept_minor=None, **unknown)
    saved(studio.live.store, "c", "No ads", views=0, spend_minor=0, sales=0, return_on_spend=None, kept_minor=0, **unknown)
    page = studio.open()
    again = re.compile("Edit and run again")
    expect(row(page, "Trail shoe launch").get_by_role("cell")).to_have_text(["$5,000", "Not worked out", "$9,715", "", again])
    expect(row(page, "No cost").get_by_role("cell")).to_have_text(["$5,000", "Cost not entered", "", "", again])
    expect(row(page, "No ads").get_by_role("cell")).to_have_text(["$0", "The ads did not run", "", "", again])
    expect(page.get_by_text("All runs share one scale")).to_have_count(0)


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
    expect(row(page, "Small")).to_be_visible(timeout=60_000)        # the run itself takes seconds on a busy computer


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
    assert as_typed(studio.live.ok("GET", f"/api/plans/{plan['id']}")["file"]) == file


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


def test_compare_counts_the_launches(studio):
    keep(studio.live.store, trail_report(), "a")
    keep(studio.live.store, double(), "b")
    page = studio.open("/compare/b/a")                          # the older one comes first
    heading(page, "Double budget leaves more in 40 of 50 possible launches")
    expect(page.locator(".lede")).to_have_text(
        "When a launch goes wrong, it also loses more: about $4,300 on average, against $2,200.")
    assert page.locator(".dots circle").count() == 100 and page.locator(".dots .neg").count() == 21
    expect(page.get_by_role("img", name="Trail shoe launch: 11 of 50 possible launches lose money. "
                                        "Double budget: 10 of 50 possible launches lose money.")).to_be_visible()
    expect(page.locator(".dots .name")).to_have_text(["Trail shoe launch, $4,999", "Double budget, $9,998"])
    page.get_by_text("Show as a table").click()
    rows = table(page, "The same 50 launches, under each plan")
    assert len(rows) == 50 and rows[0] == ["1", "−$4,324", "−$8,648"]       # 9 and 18 sales at $75, less the ads
    assert table(page, "What is different") == [["Budget", "$5,000", "$10,000"]]
    assert table(page, "What happened") == [
        ["Spent", "$4,999", "$9,998", "+100%"], ["Ad views", "620,000", "1,248,600", "+101%"],
        ["People who saw an ad", "38,000", "38,000", "Same"],
        ["Most times one person saw the same ad", "112", "112", "Same"], ["Sales from ads", "196", "401", "+105%"],
        ["Sales for each $1 spent", "$5.05", "$5.17", "+2%"], ["Left after product and ads", "$9,690", "$20,077", "+107%"],
        ["Launches that lose money", "11 of 50", "10 of 50", ""]]
    expect(page.get_by_role("heading", name="Read the bigger budget as a best case")).to_be_visible()


def test_compare_names_the_better_plan_whichever_is_first(studio):
    keep(studio.live.store, trail_report(), "a")
    keep(studio.live.store, trail(name="Lower price", product={"price_minor": 9900}), "b")
    keep(studio.live.store, trail(product={"price_minor": 9900}), "c")
    page = studio.open("/compare/a/b")
    heading(page, "Trail shoe launch leaves more in 50 of 50 possible launches")
    expect(page.locator(".lede")).to_have_text(
        "When a launch goes wrong, it also loses less: about $2,200 on average, against $2,400.")
    assert table(page, "What is different") == [["Price", "$129", "$99"]]
    expect(page.get_by_text("Read the bigger budget as a best case")).to_have_count(0)
    page = studio.open("/compare/a/c")                          # the same name twice
    expect(page.get_by_role("heading", level=1)).to_have_text(re.compile(r"^Trail shoe launch \(.+\) leaves more in 50 of 50"))


@pytest.mark.parametrize(("clicks", "says"), [(4000, "Both plans leave about the same"),
                                              (4300, "Two runs of one plan, with only chance between them")])
def test_two_seeds_leave_about_the_same(studio, clicks, says):
    keep(studio.live.store, trail_report(), "a")
    keep(studio.live.store, trail(ran={"clicks": clicks}), "b", seed=43)
    page = studio.open("/compare/a/b")
    heading(page, says)
    expect(page.locator(".lede")).to_contain_text("Eight runs of one plan with 300 people, changing only the random seed, differed by up to 8%.")
    expect(page.get_by_text("Only the random seed. The gaps below are chance.")).to_be_visible()


def test_compare_without_product_cost_counts_sales(studio):
    keep(studio.live.store, trail_report(), "a")
    keep(studio.live.store, trail(name="No cost", product={"unit_cost_minor": None}, ran={"clicks": 4700}), "b")
    page = studio.open("/compare/a/b")
    heading(page, "No cost brings in more sales in 50 of 50 possible launches")
    expect(page.locator(".lede")).to_have_text("What one sale costs is not entered for No cost, so this counts sales instead of money.")
    expect(page.locator(".dots .zero")).to_have_count(0)
    assert page.locator(".dots .neg").count() == 0
    assert table(page, "What happened")[-1][0] == "Left after product and ads"


def test_play_a_pair_joins_the_two_dots(studio):
    keep(studio.live.store, trail_report(), "a")
    keep(studio.live.store, double(), "b")
    page = studio.open("/compare/a/b")
    expect(page.locator(".join")).to_have_count(0)
    page.get_by_role("button", name="Play them one by one").click()
    expect(page.locator(".side p")).to_have_text(re.compile(r"^Launch 1 of 50: −?\$[\d,]+ with Trail shoe launch, −?\$[\d,]+ with Double budget\.$"))
    expect(page.locator(".dots .on")).to_have_count(2)
    line, dots = page.evaluate("""() => { const at = e => { const b = e.getBoundingClientRect(); return [b.x + b.width / 2, b.y + b.height / 2]; };
        const l = document.querySelector('.join'), m = l.getScreenCTM(), end = n => { const p = l.getPointAtLength(n).matrixTransform(m); return [p.x, p.y]; };
        return [[end(0), end(l.getTotalLength())], [...document.querySelectorAll('.dots .on')].map(at)]; }""")
    for x, y in zip(line, dots, strict=True):
        assert x == pytest.approx(y, abs=1)
    expect(page.locator(".side p")).to_contain_text("Launch 2 of 50")
    page.get_by_role("button", name="Show all 50").click()
    expect(page.locator(".join")).to_have_count(0)


def test_compare_two_currencies_leaves_money_out(studio):
    keep(studio.live.store, trail(name="Dollars", campaign={"market_cpm_minor": 800}), "a")
    keep(studio.live.store, trail(name="Euros", currency="EUR", campaign={"market_cpm_minor": 800}), "b")
    page = studio.open("/compare/a/b")
    heading(page, "Two currencies, so amounts are left out")
    assert table(page, "What is different") == [["Currency", "US dollars (USD)", "Euros (EUR)"]]
    assert [r[0] for r in table(page, "What happened")] == [
        "Ad views", "People who saw an ad", "Most times one person saw the same ad", "Sales from ads"]
    expect(page.locator(".dots")).to_have_count(0)


@pytest.mark.parametrize(("seed", "said"), [(7, "Nothing. These are two runs of the same plan."),
                                            (8, "Only the random seed. The gaps below are chance.")])
def test_compare_two_runs_of_one_plan(studio, seed, said):
    for n, s in (("a", 7), ("b", seed)):
        saved(studio.live.store, n, f"Run {n}", {**FILE, "run": {**FILE["run"], "random_seed": s}}, random_seed=s)
    page = studio.open("/compare/a/b")
    expect(page.get_by_text(said)).to_be_visible()
    expect(page.get_by_role("table", name="What is different")).to_have_count(0)


def test_compare_shows_another_wording_apart_from_what_changes_a_result(studio):
    keep(studio.live.store, trail_report(), "a")
    keep(studio.live.store, trail(name="Other words", campaign={"headline": "Never slip again"}), "b")
    page = studio.open("/compare/a/b")
    expect(page.get_by_text("Nothing that changes a result.")).to_be_visible()
    expect(page.get_by_text("These change the ad, not its results.")).to_be_visible()
    assert table(page, "Ad") == [["Headline", "Made for muddy trails", "Never slip again"]]
    accessible(page)


def test_compare_with_plans_of_different_length(studio):
    saved(studio.live.store, "a", "Three", THREE, return_on_spend=None, spend_minor=0, views=0)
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
    if page == "compare":
        keep(studio.live.store, trail(name="Trail shoe launch with a rather long name, for spring"), "a")
        keep(studio.live.store, double(), "b")
        shown = studio.open("/compare/a/b", theme=theme, width=width)
        expect(shown.get_by_role("table")).to_have_count(2)
        accessible(shown)
        shown.get_by_text("Show as a table").click()
        shown.get_by_role("button", name="Play them one by one").click()
        expect(shown.locator(".join")).to_have_count(1)
        return accessible(shown)
    saved(studio.live.store, "a", "Trail shoe launch with a rather long name", budget(500_000))
    saved(studio.live.store, "b", "Double", budget(1_000_000), spend_minor=999_999_999, kept_minor=-123_456_789)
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
