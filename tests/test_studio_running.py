"""Checking a plan, running it, stopping it, and what happens when SocioSim is closed."""

import re

import pytest

from tests.live_server import start_live_server
from tests.studio import BLANK, FILE, HOME, accessible
from tests.test_studio_setup import heading, is_saved, section, setup

expect = pytest.importorskip("playwright.sync_api", reason="playwright not installed").expect

#: Takes minutes, so it is still going when it is stopped.
LONG = {**FILE, "name": "Long one", "campaigns": [{"budget_minor": 25_000, "weeks": 4}],
        "run": {"simulated_people": 2000, "repeat_check": False}}
#: Every control, none at our starting value.
CHANGED = {
    "name": "Everything changed", "currency": "EUR", "goal": "known", "worth_it_if": "target",
    "target_cost_minor": 1250,
    "products": [{"name": "Shoe", "category": "retail", "price_minor": 12_900,
                  "unit_cost_minor": 5400, "weekly_sales": 40}],
    "audience": {"places": ["US", "EU"], "people": 50_000, "ages": ["18-24", "25-34"],
                 "interests": ["technology", "health"], "connection_style": "communities",
                 "connections": 12, "friends_know": 0.4, "connection_change": "slowly",
                 "leaving_monthly": 0.02},
    "platform": {"harmful_level": "high", "harmful_shares": {"hate": 0.02, "fraud": 0.005},
                 "ai_share": 0.2, "flag_precision": 0.8, "flag_recall": 0.7,
                 "reviewer_accuracy": 0.9, "review_delay_hours": 12, "appeals_reversed": 0.5,
                 "feed_order": "newest", "eu_opt_out": 0.3, "posts_per_visit": 30},
    "ads": {"label_ads": False, "kept_ad_free": 0.2, "daily_limit": 2},
    "campaigns": [{"budget_minor": 10_000, "budget_is": "per_day", "weeks": 2,
                   "market_cpm_minor": 900, "max_cpm_minor": 1200,
                   "click_rate": 0.01, "click_rate_low": 0.005, "click_rate_high": 0.02,
                   "purchase_rate": 0.04, "purchase_rate_low": 0.02, "purchase_rate_high": 0.06,
                   "only_ages": ["18-24"], "only_interests": ["technology"]}],
    "rivals": [{"name": "Rival shoes", "budget_minor": 300_000, "max_cpm_minor": 1100}],
    "run": {"simulated_people": 100, "random_seed": 1234, "repeat_check": False}}


def rows(page, title):
    """What a part of the review says: {name: words}."""
    part = page.get_by_role("region", name=title, exact=True)
    expect(part).to_be_visible()
    return dict(part.locator("dl > div").evaluate_all(
        "all => all.map(d => [d.querySelector('dt').textContent, d.querySelector('dd').textContent])"))


def begin(page):
    page.get_by_role("button", name="Run simulation").click()


def test_review_shows_every_changed_setting_in_words(studio):
    page, _ = setup(studio, CHANGED, "review")
    assert rows(page, "Product") == {
        "Goal": "Get known", "Product": "Shoe", "Price and cost": "€129.00, costs you €54.00",
        "Normal sales": "40 a week without ads"}
    assert rows(page, "Audience") == {
        "People": "50,000 in the United States and the European Union",
        "Ages": "18 to 24 and 25 to 34", "Interests": "Technology and health"}
    assert rows(page, "Advertising") == {
        "Budget": "€100 a day for 2 weeks, €1,400 in all",
        "Shown only to": "Ages 18 to 24, interested in technology",
        "Worth it if": "Each sale costs less than €12.50 in ads",
        "Market price": "€9.00 for 1,000 views. You pay at most €12.00.",
        "Click rate": "1%, between 0.5% and 2%", "Purchase rate": "4%, between 2% and 6%",
        "Rival shoes": "€3,000 budget. Pays at most €11.00 for 1,000 views."}
    assert rows(page, "Changed under advanced") == {
        "Product category": "Retail", "How are people connected?": "Close communities",
        "Typical connections": "12 per person", "Friends who also know each other": "40%",
        "How fast do connections change?": "Slowly", "People leaving each month": "2%",
        "How much harmful content?": "High", "Share of one harmful type": "Hate 2%, Scams 0.5%",
        "Posts made with AI": "20%", "Of posts flagged, how many deserve it?": "80%",
        "Of harmful posts, how many get flagged?": "70%", "How often are reviewers right?": "90%",
        "Review delay": "12 hours", "Wrong removals reversed on appeal": "50%",
        "What order do posts appear in?": "Newest first", "People who turn off personal feeds": "30%",
        "Posts seen per visit": "30 posts", "Label ads as ads": "No",
        "People kept from seeing the ads": "20%", "Most ads per person per day": "2 ads"}
    page.get_by_role("link", name="Review delay").click()          # each leads to its field
    heading(page, "Who could see your ads?")
    expect(page.get_by_label("Review delay")).to_be_focused()


def test_review_of_a_plain_plan_says_what_we_assumed(studio):
    page, _ = setup(studio, {**FILE, "run": {}}, "review")
    assert rows(page, "Audience")["Ages"] == "18 and over"
    assert rows(page, "Audience")["Interests"] == "Any"
    assert rows(page, "Advertising")["Budget"] == "$250 over 1 week"
    assert rows(page, "Advertising")["Worth it if"] == "The ads pay for themselves"
    assert page.get_by_text("Changed under advanced").count() == 0
    notes = page.get_by_role("region", name="What we assumed").get_by_role("listitem").all_inner_texts()
    assert len(notes) == len(set(notes)) and any("our assumption, not a measured price" in n for n in notes)
    page.get_by_role("link", name="Edit audience").click()
    heading(page, "Who could see your ads?")


def test_review_of_several_products_and_campaigns(studio):
    file = {**FILE, "products": [{"name": "Shoe", "price_minor": 5000}, {"name": "<b>Sock</b>", "price_minor": 900}],
            "campaigns": [{"product": 1, "budget_minor": 25_000, "weeks": 1}, {"budget_minor": 10_050, "weeks": 2}]}
    page, _ = setup(studio, file, "review")
    assert rows(page, "Product") == {"Goal": "Sell more", "Shoe": "$50.00, cost not entered",
                                     "<b>Sock</b>": "$9.00, cost not entered"}
    assert rows(page, "Campaign 1, <b>Sock</b>")["Budget"] == "$250 over 1 week"
    assert rows(page, "Campaign 2, Shoe")["Budget"] == "$100.50 over 2 weeks"


def test_an_unfinished_plan_says_what_is_missing_and_where(studio):
    page, plan = setup(studio, {**BLANK, "products": [{"name": "Shoe"}], "platform": {"ai_share": "x"}}, "review")
    fix = page.get_by_role("group", name="Fix 4 things before you run this")
    assert fix.get_by_role("listitem").all_inner_texts() == [
        "Enter a price above 0.", "Enter how many people, from 100 to 1,000,000,000.",
        "Posts made with AI: Enter a percent from 0 to 100.", "Enter a budget, or 0 for no ads."]
    assert rows(page, "Product")["Price and cost"] == "Not entered"
    begin(page)
    expect(fix).to_be_focused()
    page.get_by_role("button", name="Enter a price above 0.").click()
    heading(page, "What are you selling?")
    expect(page.get_by_label("Price", exact=True)).to_be_focused()
    assert plan()["name"] == "Shoe"                             # named after its product


def test_run_size_sets_people_minutes_and_repeat(studio):
    page, plan = setup(studio, {**FILE, "campaigns": [{"budget_minor": 25_000}], "run": {}}, "review")
    size = page.get_by_role("group", name="How big a run?")
    expect(size.get_by_role("radio", name="Standard")).to_be_checked()
    expect(size.get_by_text("About 3 minutes")).to_be_visible()
    section(page, "Advanced")
    repeat, exact = page.get_by_role("switch"), page.get_by_label("Exact number of people")
    expect(repeat).to_be_checked()
    size.get_by_role("radio", name="Thorough").check()
    expect(repeat).to_be_disabled()
    expect(repeat).to_have_accessible_description("Applies when there are at most 2,000 simulated people.")
    expect(exact).to_have_value("3,000")
    exact.fill("10000")
    exact.blur()
    expect(page.get_by_text("This is a long run: about 13 minutes and 4.8 GB of memory.")).to_be_visible()
    assert size.get_by_role("radio", checked=True).count() == 0
    size.get_by_role("radio", name="Quick look").check()
    expect(repeat).to_be_enabled()
    page.get_by_label("Random seed").fill("20261224")
    page.get_by_label("Random seed").blur()
    expect(page.get_by_label("Random seed")).to_have_value("20261224")
    is_saved(page)
    assert plan()["run"] == {"simulated_people": 300, "random_seed": 20261224}


def test_run_reaches_its_summary_and_says_so(studio):
    page, _ = setup(studio, {**FILE, "run": {"simulated_people": 100}}, "review")
    page.get_by_label("Name").fill("Second try")                # not saved yet when Run is pressed
    begin(page)
    heading(page, "Running Second try")
    expect(page).to_have_url(re.compile(r"#/runs/\w+/summary$"), timeout=60_000)
    expect(page.get_by_role("status").get_by_text("Run finished")).to_be_visible()
    run_id = page.url.split("/")[-2]
    assert studio.live.ok("GET", f"/api/runs/{run_id}")["name"] == "Second try"
    page.go_back()                                              # not to a run that is over
    heading(page, "Check it, then run it")


def test_stop_returns_to_the_setup_with_the_plan_intact(studio):
    page, plan = setup(studio, LONG, "review")
    before = plan()
    begin(page)
    heading(page, "Running Long one")
    expect(page.get_by_text(re.compile(r"Week 1 of 4, day \d\. About \d+ (minutes|seconds) left\."))).to_be_visible()
    page.get_by_role("button", name="Stop run").click()
    heading(page, "Check it, then run it")
    expect(page.get_by_role("status").get_by_text("Run stopped. Your setup is kept.")).to_be_visible()
    assert plan() == before
    assert studio.live.ok("GET", "/api/runs")["saved"] == []


def test_server_restarted_mid_run_says_what_happened(studio):
    page, plan = setup(studio, LONG, "review")
    begin(page)
    heading(page, "Running Long one")
    studio.expect_error("Failed to load resource")
    live, job_id = studio.live, page.url.split("/")[-1]
    live.server.stop()
    live.server.jobs.stop(job_id)                               # a closed program takes its run with it
    expect(page.get_by_text("SocioSim isn't answering. Trying again.")).to_be_visible()
    live.server = start_live_server(store=live.store, port=live.server.port)
    heading(page, "This run was not finished")
    expect(page.get_by_text("SocioSim was closed during this run, so it was not finished. Your setup is kept.")).to_be_visible()
    page.get_by_role("link", name="Go to the setup").click()
    heading(page, "Check it, then run it")
    assert plan()["name"] == "Long one"
    begin(page)                                                 # and it can be run, with the new token
    heading(page, "Running Long one")


def test_an_old_address_of_a_finished_run_shows_its_result(studio):
    run = studio.live.run(FILE)
    studio.expect_error("Failed to load resource")
    studio.live.server.stop()
    studio.live.server = start_live_server(store=studio.live.store, port=studio.live.server.port)
    page = studio.open(f"/jobs/{run['id']}", ready=False)
    expect(page).to_have_url(re.compile(rf"#/runs/{run['id']}/summary$"))


def test_running_run_is_reachable_from_other_pages(studio):
    page, _ = setup(studio, LONG, "review")
    begin(page)
    heading(page, "Running Long one")
    assert page.get_by_role("banner").get_by_role("link", name="Running").count() == 0      # it is this page
    page.get_by_role("link", name="Runs", exact=True).click()
    heading(page, HOME)
    page.get_by_role("banner").get_by_role("link", name=re.compile(r"Running \d+%")).click()
    heading(page, "Running Long one")
    page.get_by_role("link", name="Runs", exact=True).click()
    going = page.get_by_role("banner").get_by_role("link", name=re.compile("Running"))
    expect(going).to_be_visible()
    studio.live("POST", f"/api/job/{studio.live.ok('GET', '/api/runs')['running']['id']}/stop")
    expect(going).to_have_count(0)


def test_a_run_that_ends_while_someone_is_elsewhere_is_announced(studio):
    page, _ = setup(studio, {**FILE, "run": {"simulated_people": 300}}, "review")
    begin(page)
    heading(page, "Running Small")
    page.get_by_role("link", name="Runs", exact=True).click()
    expect(page.get_by_role("status").get_by_text("Small has finished. It is under Runs.")).to_be_visible(timeout=60_000)
    heading(page, HOME)


def test_starting_a_second_run_points_to_the_first(studio):
    first = studio.live.ok("POST", f"/api/plans/{studio.live.plan(LONG)['id']}/run")
    studio.expect_error("409")
    page, _ = setup(studio, FILE, "review")
    begin(page)
    expect(page.get_by_text("Long one is still running. One run at a time.")).to_be_visible()
    page.get_by_role("link", name="See how it is going").click()
    heading(page, "Running Long one")
    assert page.url.endswith(first["id"])


def test_a_failed_run_says_why_and_leads_back(studio):
    studio.live.server.jobs._simulate_and_save = lambda *a: (_ for _ in ()).throw(MemoryError)
    page, _ = setup(studio, FILE, "review")
    begin(page)
    heading(page, "The run didn't finish")
    expect(page.get_by_text("This computer ran out of memory. Nothing was saved. Try fewer simulated people.")).to_be_visible()
    page.get_by_role("link", name="Go to the setup").click()
    heading(page, "Check it, then run it")


def pretend(page, job):
    """Answer for a run with `job`, which the test changes as it goes."""
    page.route("**/api/job/*", lambda route: route.fulfill(json=job))


JOB = {"id": "abc", "name": "Pretend", "plan_id": "p", "status": "running", "phase": "running", "progress": 0.0,
       "day": 1, "days": 28, "elapsed_s": 0.0, "expected_s": 100.0, "run_id": None, "error": None}


def test_progress_is_announced_without_flooding_a_screen_reader(studio):
    page, job = studio.open(), dict(JOB)
    pretend(page, job)
    page.clock.install()                                        # watch first: something is said as the page opens
    page.evaluate("""() => { window.told = []; window.seen = new Set();
      new MutationObserver(() => {
        seen.add(document.querySelector('main .lede')?.textContent);
        const now = [...document.querySelectorAll('main [role=status]')].map(e => e.textContent).join();
        if (now && now !== told.at(-1)?.[0]) told.push([now, Date.now()]);
      }).observe(document.body, {subtree: true, childList: true, characterData: true}); }""")
    page.evaluate("location.hash = '#/jobs/abc'")
    heading(page, "Running Pretend")
    for second in range(1, 25):                                 # a quick run: a simulated week takes six seconds
        job |= {"progress": second / 24, "day": 1 + 27 * second // 24, "elapsed_s": float(second)}
        with page.expect_response("**/api/job/*"):
            page.clock.run_for(1000)
    told, seen = page.evaluate("[told, seen.size]")
    assert seen > 10                                            # what is shown keeps moving
    assert len(told) >= 2
    assert all(b[1] - a[1] >= 10_000 for a, b in zip(told, told[1:])), told
    job |= {"phase": "repeating", "progress": 0.5}
    page.clock.run_for(1000)
    expect(page.locator("main .lede")).to_contain_text("Running it again to compare.")


@pytest.mark.parametrize("theme", ["light", "dark"])
@pytest.mark.parametrize("width", [1440, 700, 390, 320])
@pytest.mark.parametrize("name", ["review", "running"])
def test_review_and_running_are_accessible(studio, name, theme, width):
    if name == "running":
        page = studio.open(theme=theme, width=width)
        pretend(page, {**JOB, "progress": 0.4, "day": 12, "elapsed_s": 40.0})
        page.evaluate("location.hash = '#/jobs/abc'")
        heading(page, "Running Pretend")
        accessible(page)
        return
    page, _ = setup(studio, {**CHANGED, "products": [{"name": "Shoe"}]}, "review", theme=theme, width=width)
    accessible(page)
    section(page, "Advanced")
    page.get_by_label("Exact number of people").fill("9,x")
    page.get_by_label("Exact number of people").blur()
    expect(page.get_by_text("Enter 100 to 10,000 people.").first).to_be_visible()
    accessible(page)
