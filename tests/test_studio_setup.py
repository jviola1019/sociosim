"""The guided setup, in a real browser. What it saves is read back from the server."""

import re

import pytest

from tests.studio import BLANK, FILE, accessible, as_typed

expect = pytest.importorskip("playwright.sync_api", reason="playwright not installed").expect

THREE = {**FILE, "name": "Three products",
         "products": [{"name": n, "price_minor": 1000} for n in ("Shoe", "Sock", "Lace")],
         "campaigns": [{"product": 2, "budget_minor": 100, "weeks": 1}, {"product": 1, "budget_minor": 200},
                       {"product": 0, "budget_minor": 300}]}


def setup(studio, file=BLANK, step="product", **options):
    """(the page, a function that reads the plan from the server)"""
    plan_id = studio.live.plan(file)["id"]
    page = studio.open(f"/plans/{plan_id}/{step}", **options)
    return page, lambda: studio.live.ok("GET", f"/api/plans/{plan_id}")["file"]


def bare(plan):
    """Without the names that its pictures are kept under."""
    return plan | {"products": [{k: v for k, v in p.items() if k != "picture"} for p in plan["products"]]}


def is_saved(page):
    expect(page.get_by_text("Saved", exact=True)).to_be_attached()


def heading(page, text):
    expect(page.get_by_role("heading", level=1)).to_have_text(text)


def on_next(page):
    page.locator("main form button[type=submit]").click()


def section(page, title):
    """Open a closed section and return it."""
    part = page.locator("details", has=page.locator("summary", has_text=title))
    if part.get_attribute("open") is None:
        part.locator("summary").click()
    return part


def test_first_plan_without_opening_an_advanced_section(studio):
    page, plan = setup(studio)
    heading(page, "What are you selling?")
    page.get_by_label("Product name").fill("Trail shoe")
    page.get_by_label("Price", exact=True).fill("$129")
    page.get_by_label("Cost of one sale").fill("54")
    expect(page.get_by_text("$75.00")).to_be_visible()
    on_next(page)
    heading(page, "Who could see your ads?")
    page.get_by_label("How many people?").fill("50000")
    expect(page.get_by_text(re.compile(r"About [\d,]+ of your 50,000 people match\."))).to_be_visible()
    on_next(page)
    heading(page, "What will you spend?")
    page.get_by_label("Budget", exact=True).fill("5,000")
    expect(page.get_by_text("625,000")).to_be_visible()        # at our market price of $8.00
    on_next(page)
    heading(page, "Check it, then run it")
    assert page.locator("details[open]").count() == 0
    assert bare(plan()) == {"name": "Trail shoe", "currency": "USD",
                            "products": [{"name": "Trail shoe", "price_minor": 12900, "unit_cost_minor": 5400}],
                            "audience": {"people": 50000}, "campaigns": [{"budget_minor": 500000}]}


def test_every_control_is_on_some_step(studio):
    file = {**THREE, "worth_it_if": "target", "target_cost_minor": 500, "rivals": [{"name": "R", "budget_minor": 1}],
            "audience": {"people": 1000, "places": ["US", "EU"]}}
    shown = set()
    for step in ("product", "audience", "advertising", "review"):
        page, _ = setup(studio, file, step)
        ids = page.locator("main form [id]").evaluate_all("all => all.map(e => e.id)")
        shown |= {re.sub(r"\.\d+", "[]", i) for i in ids}
    known = studio.live.ok("GET", "/api/controls")["controls"]
    assert {c["path"] for c in known} - shown == set()


def test_the_seven_states_of_a_field(studio):
    page, plan = setup(studio, step="audience")
    people, connections = page.get_by_label("How many people?"), page.get_by_label("Typical connections")
    expect(people).to_have_value("")                            # empty, and not a mistake yet
    assert page.locator(".err").evaluate_all("all => all.every(e => !e.textContent)")
    section(page, "Connections")
    expect(connections).to_have_value("10")                     # our starting value, and it says so
    expect(connections).to_have_accessible_description(re.compile("Our starting value"))
    connections.fill("9")                                       # edited
    expect(connections).not_to_have_accessible_description(re.compile("Our starting value"))
    expect(page.get_by_text("Saving", exact=True)).to_be_attached()             # being checked
    expect(page.get_by_text("Enter an even number from 2 to 50.")).to_have_count(0)
    connections.blur()
    expect(page.get_by_text("Enter an even number from 2 to 50.")).to_be_visible()      # a problem
    assert connections.get_attribute("aria-invalid") == "true"
    connections.fill("12")
    expect(page.get_by_text("Enter an even number from 2 to 50.")).to_have_count(0)     # gone at once
    connections.blur()
    is_saved(page)
    assert plan()["audience"]["connections"] == 12
    connections.fill("")                                        # cleared: ours again
    connections.blur()
    expect(connections).to_have_value("10")
    is_saved(page)
    assert "connections" not in plan()["audience"]

    section(page, "The feed")
    opt_out = page.get_by_role("textbox", name="People who turn off personal feeds")
    expect(opt_out).to_be_disabled()                            # and why
    expect(opt_out).to_have_accessible_description(re.compile("Applies when the audience includes the EU"))
    page.get_by_label("European Union").check()
    expect(opt_out).to_be_enabled()


def test_what_was_typed_is_never_cleared(studio):
    page, plan = setup(studio, FILE)
    price = page.get_by_label("Price", exact=True)
    price.fill("12,x")
    on_next(page)
    expect(page.get_by_role("heading", name="Fix 1 thing to continue")).to_be_visible()
    expect(price).to_have_value("12,x")
    assert plan()["products"][0]["price_minor"] == "12,x"
    page.reload()
    expect(price).to_have_value("12,x")
    expect(page.locator(".err", has_text="Enter a price above 0.")).to_be_visible()
    page.get_by_role("link", name="Audience").click()
    heading(page, "Who could see your ads?")
    page.get_by_role("link", name="Back").click()
    expect(price).to_have_value("12,x")


def test_amount_with_too_many_decimals_says_why(studio):
    page, plan = setup(studio, {**FILE, "currency": "JPY"})
    price = page.get_by_label("Price", exact=True)
    price.fill("12.5")
    price.blur()
    expect(page.get_by_text("Amounts in JPY have no decimals.")).to_be_visible()
    assert plan()["products"][0]["price_minor"] == "12.5"


def test_german_reader_types_german_numbers(studio):
    page, plan = setup(studio, locale="de-DE")
    price = page.get_by_label("Price", exact=True)
    price.fill("1.200,50")
    price.blur()
    expect(price).to_have_value("1.200,50")
    is_saved(page)
    assert plan()["products"][0]["price_minor"] == 120050


def test_next_lists_only_this_steps_problems_and_leads_to_them(studio):
    file = {**THREE, "products": [{"name": "Shoe", "price_minor": 1000}, {"name": "Sock"}, {"price_minor": 5}]}
    page, _ = setup(studio, file)
    on_next(page)
    box = page.get_by_role("group", name="Fix 2 things to continue")
    expect(box).to_be_focused()
    expect(box.get_by_role("button")).to_have_text(["Sock: Enter a price above 0.", "Product 3: Enter a product name."])
    box.get_by_role("button").nth(1).click()
    name = page.get_by_label("Product name")
    expect(name).to_be_focused()
    name.fill("Lace")
    name.blur()
    expect(page.get_by_role("heading", name="Fix 1 thing to continue")).to_be_visible()
    page.get_by_role("button", name="Sock: Enter a price above 0.").click()
    page.get_by_label("Price", exact=True).fill("7")
    on_next(page)                                               # the click that leaves the field also counts
    heading(page, "Who could see your ads?")


def test_problem_in_a_closed_section_opens_it(studio):
    page, _ = setup(studio, {**FILE, "currency": "EUR"}, "advertising")
    market = page.get_by_label("Market price for 1,000 views")
    expect(market).to_be_visible()                              # needed, because ours is in dollars
    expect(market).to_have_value("")
    assert page.locator("details[open]").count() == 1
    on_next(page)
    page.get_by_role("button", name="Enter a market price in EUR.").click()
    expect(market).to_be_focused()


def test_reload_brings_back_the_last_change(studio):
    page, plan = setup(studio, FILE)
    page.get_by_label("Product name").fill("Road shoe")
    page.reload()                                               # at once: nothing waits for a timer
    expect(page.get_by_label("Product name")).to_have_value("Road shoe")
    assert plan()["products"][0]["name"] == "Road shoe"


def test_plan_open_in_two_tabs_offers_both_versions(studio):
    studio.expect_error("409")
    page, plan = setup(studio, FILE)
    other = page.context.new_page()
    other.goto(page.url)
    other.get_by_label("Product name").fill("From the other tab")
    other.get_by_label("Product name").blur()
    is_saved(other)

    mine = page.get_by_label("Product name")
    mine.fill("Mine")
    mine.blur()
    notice = page.get_by_role("alert").filter(has_text="This plan was changed in another window.")
    expect(notice).to_be_visible()
    assert plan()["products"][0]["name"] == "From the other tab"
    page.get_by_role("button", name="Keep mine as a copy").click()
    expect(notice).to_be_hidden()
    expect(mine).to_have_value("Mine")
    names = {p["name"] for p in studio.live.ok("GET", "/api/plans")["plans"]}
    assert names == {"Small", "Small copy"}
    assert plan()["products"][0]["name"] == "From the other tab"

    page.go_back()
    expect(mine).to_have_value("From the other tab")
    other.get_by_label("Product name").fill("Newest")
    other.get_by_label("Product name").blur()
    is_saved(other)
    mine.fill("Mine again")
    mine.blur()
    page.get_by_role("button", name="Load the newer version").click()
    expect(mine).to_have_value("Newest")


def test_server_away_for_a_moment_loses_nothing(studio):
    studio.expect_error("Failed to load resource")
    page, plan = setup(studio, FILE)
    page.route("**/api/plans/*", lambda route: route.abort())
    page.get_by_label("Product name").fill("Road shoe")
    on_next(page)
    expect(page.get_by_text("Not saved. Trying again")).to_be_visible()
    expect(page.get_by_role("alert").filter(has_text="SocioSim isn't answering.")).to_be_visible()
    heading(page, "What are you selling?")
    page.unroute("**/api/plans/*")
    expect(page.get_by_text("Saved", exact=True)).to_be_attached(timeout=9000)      # by itself
    assert plan()["products"][0]["name"] == "Road shoe"


def test_changing_currency_asks_before_it_converts(studio):
    file = {**FILE, "campaigns": [{"budget_minor": 25_000, "weeks": 1, "market_cpm_minor": 900}]}
    page, plan = setup(studio, file)
    currency = page.get_by_label("Currency", exact=True)
    currency.select_option("EUR")
    ask = page.get_by_role("group", name="Change of currency")
    expect(ask).to_contain_text("Your amounts were in US dollars.")
    expect(ask.get_by_role("button", name="Convert")).to_have_count(0)      # no rate is stated yet
    is_saved(page)
    assert plan()["products"][0]["price_minor"] == 5000         # the number stays until you say so
    assert "market_cpm_minor" not in plan()["campaigns"][0]
    ask.get_by_label("Rate").fill("0.5")
    expect(ask).to_contain_text("$50.00 would become €25.00.")
    ask.get_by_role("button", name="Convert").click()
    expect(ask).to_have_count(0)
    expect(currency).to_be_focused()
    expect(page.get_by_label("Price", exact=True)).to_have_value("25")
    is_saved(page)
    assert (bare(plan())["products"][0], plan()["campaigns"][0]["budget_minor"]) == (
        {"name": "Shoe", "price_minor": 2500, "unit_cost_minor": 1000}, 12_500)
    currency.select_option("JPY")
    ask.get_by_role("button", name="Keep the numbers").click()
    expect(page.get_by_label("Price", exact=True)).to_have_value("25")
    is_saved(page)
    assert plan()["products"][0]["price_minor"] == 25


def test_imported_file_with_three_products_shows_and_keeps_all(studio):
    page, plan = setup(studio, THREE)
    for name in ("Sock", "Lace", "Shoe"):
        page.get_by_role("radio", name=name).check()
        expect(page.get_by_label("Product name")).to_have_value(name)
    page.get_by_role("link", name="Advertising").click()
    for n, budget in ((1, "1"), (3, "3"), (2, "2")):
        page.get_by_role("radio", name=f"Campaign {n}").check()
        expect(page.get_by_label("Budget", exact=True)).to_have_value(budget)
    expect(page.locator("[id='campaigns.1.product'] option:checked")).to_have_text("Sock")
    page.get_by_label("Runs for").fill("2")
    on_next(page)
    heading(page, "Check it, then run it")
    kept = bare(plan())
    assert kept["products"] == THREE["products"]
    assert kept["campaigns"] == [THREE["campaigns"][0], {**THREE["campaigns"][1], "weeks": 2}, THREE["campaigns"][2]]


def test_removing_a_product_can_be_undone(studio):
    page, plan = setup(studio, THREE)
    before = plan()
    page.get_by_role("radio", name="Sock").check()
    remove = page.get_by_role("button", name="Remove Sock")
    expect(remove).to_have_accessible_description("Its campaign goes with it.")
    remove.click()
    expect(page.get_by_text("Sock and its campaign removed")).to_be_visible()
    expect(page.get_by_label("Product name")).to_have_value("Lace")
    is_saved(page)
    assert [c.get("product") for c in plan()["campaigns"]] == [1, 0]        # still Lace and Shoe
    undo = page.get_by_role("button", name="Undo")
    expect(undo).to_be_focused()                                # the pressed button is gone
    undo.click()
    expect(page.get_by_role("radio", name="Sock")).to_be_visible()
    is_saved(page)
    assert plan() == before


def test_removing_a_product_says_what_happens_to_its_campaigns(studio):
    ads = [{"product": 1, "budget_minor": 100}, {"product": 1, "budget_minor": 200}]
    page, plan = setup(studio, THREE | {"campaigns": [*ads, {"product": 0, "budget_minor": 300}]})
    expect(page.get_by_role("button", name="Remove Shoe")).to_have_accessible_description("Its campaign goes with it.")
    page.get_by_role("radio", name="Lace").check()
    expect(page.get_by_role("button", name="Remove Lace")).to_have_accessible_description("")
    page.get_by_role("radio", name="Sock").check()
    expect(page.get_by_text("Its 2 campaigns go with it.")).to_be_visible()

    page, plan = setup(studio, THREE | {"campaigns": ads})      # none would be left, so they stay
    page.get_by_role("radio", name="Sock").check()
    expect(page.get_by_text("Its 2 campaigns will advertise Shoe instead.")).to_be_visible()
    page.get_by_role("button", name="Remove Sock").click()
    expect(page.get_by_text("Sock removed. Its 2 campaigns now advertise Shoe.")).to_be_visible()
    is_saved(page)
    assert plan()["campaigns"] == [{"product": 0, "budget_minor": 100}, {"product": 0, "budget_minor": 200}]


def test_adding_products_campaigns_and_rivals(studio):
    page, plan = setup(studio, FILE)
    page.get_by_role("button", name="Add another product").click()
    name = page.get_by_label("Product name")
    expect(name).to_be_focused()
    name.fill("Sock")
    page.get_by_label("Price", exact=True).fill("9")
    page.get_by_role("link", name="Advertising").click()
    page.get_by_role("button", name="Add another campaign").click()
    expect(page.locator("[id='campaigns.1.product'] option:checked")).to_have_text("Sock")      # it had none
    page.get_by_label("Budget", exact=True).fill("10")
    section(page, "Ad prices and rivals")
    page.get_by_role("button", name="Add a rival").click()
    rival = page.get_by_role("group", name="Rival 1")
    rival.get_by_label("Rival's budget").fill("20")
    rival.get_by_label("Rival's budget").blur()
    is_saved(page)
    kept = plan()
    assert kept["campaigns"][1] == {"product": 1, "budget_minor": 1000}
    assert as_typed(kept)["rivals"] == [{"name": "Rival 1", "budget_minor": 2000}]
    page.get_by_role("button", name="Remove Rival 1").click()
    is_saved(page)
    assert plan()["rivals"] == []


def test_fields_side_by_side_line_up_and_the_page_names_what_is_missing(studio):
    euros = {**FILE, "currency": "EUR", "rivals": [{"name": "R", "budget_minor": 100}]}
    page, _ = setup(studio, euros, "advertising")
    expect(page.get_by_text("Enter a market price to see what this buys.")).to_be_visible()
    section(page, "Ad prices and rivals")
    pairs = [("Market price for 1,000 views", "Most you'd pay for 1,000 views"),
             ("Rival's budget", "Most the rival would pay for 1,000 views")]
    for pair in pairs:
        top = [page.get_by_label(name, exact=True).bounding_box()["y"] for name in pair]
        assert abs(top[0] - top[1]) < 1, pair
    page.set_viewport_size({"width": 390, "height": 800})
    for one, other in pairs:                                    # below each other on a phone, with room between
        above = page.get_by_label(one, exact=True).bounding_box()
        assert page.get_by_text(other, exact=True).bounding_box()["y"] - above["y"] - above["height"] >= 16


def test_an_error_never_moves_the_button_being_pressed(studio):
    page, _ = setup(studio)
    page.get_by_label("Product name").focus()
    button = page.locator("main form button[type=submit]")
    button.scroll_into_view_if_needed()
    row = page.locator(".actions")                              # a pressed button itself shrinks a little
    before, at = row.bounding_box(), button.bounding_box()
    page.mouse.move(at["x"] + 20, at["y"] + 20)
    page.mouse.down()
    page.wait_for_timeout(300)
    assert row.bounding_box() == before
    page.mouse.up()
    expect(page.get_by_role("group", name="Fix 2 things to continue")).to_be_visible()


def test_whole_setup_by_keyboard(studio):
    page, plan = setup(studio)
    key = page.keyboard

    def tab_to(name):
        for _ in range(60):
            key.press("Tab")
            here = page.evaluate("""() => { const e = document.activeElement;
                return e.labels?.length ? e.labels[0].textContent : e.textContent; }""")
            if here.startswith(name):
                assert page.evaluate("document.activeElement.getBoundingClientRect().top >= 60"), "behind the header"
                return
        raise AssertionError(f"{name} cannot be reached with Tab")

    tab_to("Product name")
    key.type("Trail shoe")
    tab_to("Price")
    key.type("129")
    tab_to("Next: Audience")
    key.press("Enter")
    expect(page.get_by_role("heading", name="Who could see your ads?")).to_be_focused()
    tab_to("How many people?")
    key.type("50000")
    tab_to("18 to 24")
    key.press("Space")
    tab_to("Next: Advertising")
    key.press("Enter")
    expect(page.get_by_role("heading", name="What will you spend?")).to_be_focused()
    tab_to("Budget")
    key.type("5000")
    key.press("Enter")                                          # from a field, the same as Next
    expect(page.get_by_role("heading", name="Check it, then run it")).to_be_focused()
    assert plan()["audience"]["ages"] == ["25-34", "35-49", "50-64", "65+"]


def test_a_name_is_only_ever_text(studio):
    name = "=1+1 <b>Shoe</b>"
    page, _ = setup(studio, {**THREE, "name": name, "products": [{"name": name, "price_minor": 1}, *THREE["products"][1:]]})
    expect(page.get_by_role("banner").get_by_text(name)).to_be_visible()
    expect(page.get_by_role("radio", name=name)).to_be_visible()
    assert page.locator("main b", has_text=re.compile("^Shoe$")).count() == 0


@pytest.mark.parametrize("theme", ["light", "dark"])
@pytest.mark.parametrize("width", [1440, 700, 390, 320])
@pytest.mark.parametrize("step", ["product", "audience", "advertising"])
def test_setup_is_accessible(studio, step, theme, width):
    file = {**THREE, "currency": "EUR", "rivals": [{"name": "Rival 1"}], "worth_it_if": "target"}
    page, _ = setup(studio, file, step, theme=theme, width=width)
    expect(page.locator("main form")).to_be_visible()
    page.locator("details").evaluate_all("all => all.forEach(d => d.open = false)")
    accessible(page)
    page.locator("details").evaluate_all("all => all.forEach(d => d.open = true)")
    if step == "advertising":
        on_next(page)
        expect(page.get_by_role("group", name="Fix 5 things to continue")).to_be_visible()
    accessible(page)


def test_says_how_the_low_and_high_guesses_are_read(studio):
    page, _ = setup(studio, FILE, "advertising")
    expect(section(page, "Clicks and purchases")).to_contain_text(
        "Pick a low and a high that the real rate is as likely to land between as outside.")
    page.goto(page.url.replace("advertising", "review"))
    expect(page.locator("main")).to_contain_text(
        "A real rate lands between its low and high guess half of the time. This is our assumption.")


def test_the_ad_changes_while_typing_and_the_estimate_does_not(studio):
    page, plan = setup(studio, FILE, "advertising")
    ad, buys = page.get_by_role("group", name="As people will see it"), page.locator(".aside")
    expect(ad.locator(".post")).to_contain_text("ShoeSponsored")
    expect(ad.locator(".offer")).to_have_text("Shoe$50Shop now")
    expect(page.get_by_role("group", name="Button").get_by_role("radio", name="Shop now")).to_be_checked()
    before = buys.inner_text()
    page.get_by_label("Headline").press_sequentially("Made for mud")
    expect(ad.locator(".offer")).to_have_text("Made for mud$50Shop now")
    expect(page.get_by_text("Saving", exact=True)).to_be_attached()                 # not saved yet, and shown already
    expect(page.get_by_label("Headline")).to_have_accessible_description("Leave it empty to use the product name. 12 of 40")
    page.get_by_label("Text", exact=True).fill("Light, with a deep grip.")
    expect(ad.locator(".says")).to_have_text("Light, with a deep grip.")
    page.get_by_role("radio", name="Book now").check()
    expect(ad.locator(".offer i")).to_have_text("Book now")
    is_saved(page)
    assert buys.inner_text() == before
    kept = plan()["campaigns"][0]
    assert (kept["headline"], kept["text"], kept["button"]) == ("Made for mud", "Light, with a deep grip.", "book")
    page.get_by_label("Headline").fill(" ")
    page.get_by_label("Headline").blur()
    expect(ad.locator(".offer b")).to_have_text("Shoe")
    is_saved(page)
    assert "headline" not in plan()["campaigns"][0]                                 # emptied: taken out of the plan


def test_a_headline_of_41_characters_says_what_to_do(studio):
    page, plan = setup(studio, FILE, "advertising")
    headline, long = page.get_by_label("Headline"), "x" * 41
    headline.fill(long)
    expect(page.get_by_text("41 of 40")).to_be_visible()
    headline.blur()
    expect(page.locator(".err", has_text="Use at most 40 characters.")).to_be_visible()
    is_saved(page)
    expect(headline).to_have_value(long)                                            # not cut
    assert plan()["campaigns"][0]["headline"] == long
    on_next(page)
    expect(page.get_by_role("group", name="Fix 1 thing to continue")).to_be_visible()
    headline.fill("Made for mud")
    on_next(page)
    heading(page, "Check it, then run it")
    expect(page.get_by_role("region", name="How the ads look")).to_contain_text("HeadlineMade for mud")


def test_an_app_needs_no_description_and_keeps_one_that_was_typed(studio):
    page, plan = setup(studio, FILE)
    looks, app = page.get_by_label("What does it look like?"), page.get_by_role("radio", name="App or website")
    app.check()
    expect(looks).to_have_count(0)
    page.get_by_role("radio", name="Something you ship").check()
    looks.fill("a gray shoe")
    app.check()
    expect(looks).to_have_value("a gray shoe")
    is_saved(page)
    assert plan()["products"][0]["looks"] == "a gray shoe"
