"""What surrounds every page, and Preferences, in a real browser."""

import re
import sqlite3
import urllib.request

import pytest

from socio_sim.api.models import Rate
from socio_sim.api.routes import preferences as routes
from tests.studio import FILE, Studio, accessible

expect = pytest.importorskip("playwright.sync_api", reason="playwright not installed").expect


def panel(page):
    page.get_by_role("button", name="Preferences").click()
    drawer = page.get_by_role("dialog", name="Preferences")
    expect(drawer).to_be_visible()
    return drawer


def saved(page):
    """Wait until what was changed is on the server."""
    with page.expect_response(lambda r: r.request.method == "PUT"):
        pass


def test_shell_has_no_console_errors_and_no_outside_requests(studio, no_network):
    page = studio.open()
    expect(page).to_have_title("Runs | SocioSim Studio")
    expect(page.get_by_role("link", name="Runs", exact=True)).to_have_attribute("aria-current", "page")
    assert page.evaluate("document.fonts.ready.then(() => document.fonts.check('16px \"Schibsted Grotesk\"'))")
    panel(page)
    assert no_network == []                     # and the fixture looks at the browser's side


def test_home_page_is_the_studio(live):
    def get(path):
        with urllib.request.urlopen(live.server.base + path) as answer:
            return answer.read().decode(), answer.headers["Content-Security-Policy"]

    for path in ("/", "/index.html"):
        words, policy = get(path)
        assert "<title>SocioSim Studio</title>" in words
        assert "style-src 'self';" in policy and "unsafe" not in policy
    # The old page stays until the studio shows posts with pictures. Its styles are written in its HTML.
    words, policy = get("/old")
    assert "Research Studio" in words
    assert "style-src 'self' 'unsafe-inline';" in policy and "script-src 'self';" in policy


def test_the_old_page_is_one_link_away_and_leads_back(studio):
    page = studio.open()
    panel(page).get_by_role("link", name="The old page, with its picture feed").click()
    page.wait_for_url("**/old")
    expect(page).to_have_title("SocioSim")
    page.get_by_role("link", name="Back to the new studio").click()
    expect(page).to_have_title("Runs | SocioSim Studio")
    assert re.fullmatch(r"http://[^/]+/(#/)?", page.url)


COLORS = {      # section 6 of the new look design: light, dark
    "--bg": ("#f4f6fd", "#0d1030"), "--surface": ("#ffffff", "#151a42"), "--well": ("#e4e9fa", "#1c2250"),
    "--line": ("#ccd4ee", "#2b3266"), "--edge": ("#68729e", "#727dba"), "--ink": ("#11163a", "#eef1ff"),
    "--soft": ("#4d567f", "#abb4dc"), "--accent": ("#2a4fc4", "#9bb8ff"), "--on-accent": ("#ffffff", "#0d1030"),
    "--s0": ("#7680aa", "#7a86bf"), "--s1": ("#93adf0", "#3a55b4"), "--s2": ("#5479e0", "#5f82ec"),
    "--s3": ("#2a4fc4", "#9bb8ff"), "--s4": ("#10256e", "#e0e9ff"), "--gain": ("#3a62d6", "#5f82ec"),
    "--loss": ("#c42a3c", "#f0566a"), "--ck": ("#d9600a", "#f0a04b")}


@pytest.mark.parametrize("which, theme", [(0, "light"), (1, "dark")])
def test_colors_are_the_designs(studio, which, theme):
    page = studio.open(theme=theme)
    shown = page.evaluate("""names => names.map(name => {
        const e = document.body.appendChild(document.createElement("i"));
        e.style.color = `var(${name})`;
        const rgb = getComputedStyle(e).color.match(/\\d+/g).map(Number);
        e.remove();
        return "#" + rgb.map(n => n.toString(16).padStart(2, "0")).join("");
    })""", list(COLORS))
    assert dict(zip(COLORS, shown)) == {name: pair[which] for name, pair in COLORS.items()}
    red, green, blue = (int(COLORS["--bg"][which][i:i + 2], 16) for i in (1, 3, 5))
    assert page.evaluate("getComputedStyle(document.body).backgroundColor") == f"rgb({red}, {green}, {blue})"


def test_preferences_apply_at_once_and_survive_a_reload(studio):
    page = studio.open()
    drawer = panel(page)
    before = page.evaluate("getComputedStyle(document.body).backgroundColor")
    drawer.get_by_label("Dark").check()
    drawer.get_by_label("Less motion").check()
    drawer.get_by_label("Also show amounts in").select_option("EUR")
    drawer.get_by_label("Rate").fill("0.935")

    def applied():
        assert page.evaluate("getComputedStyle(document.body).backgroundColor") != before
        assert page.evaluate("document.documentElement.dataset.motion") == "reduced"
        expect(page.get_by_text("$5,000.00 is about €4,675.00.")).to_be_attached()
    applied()
    page.reload()                               # at once: nothing waits for a timer
    page.locator("h1").wait_for()
    applied()
    kept = studio.live.ok("GET", "/api/preferences")["preferences"]
    assert (kept["theme"], kept["rates"]) == ("dark", {
        "USD/EUR": {"value": "0.935", "as_of": None, "source": "typed"}})
    drawer = panel(page)
    expect(drawer.get_by_label("Rate")).to_have_value("0.935")
    drawer.get_by_label("Match device").first.check()
    assert page.evaluate("getComputedStyle(document.body).backgroundColor") == before


def test_a_rate_is_read_the_way_people_write_it_and_never_cleared(studio):
    page = studio.open(locale="de-DE")
    drawer = panel(page)
    drawer.get_by_label("Also show amounts in").select_option("EUR")
    rate = drawer.get_by_label("Rate")
    rate.fill("0,935")
    saved(page)
    assert studio.live.ok("GET", "/api/preferences")["preferences"]["rates"]["USD/EUR"]["value"] == "0.935"
    rate.fill("0,9x")
    expect(drawer.get_by_text("Enter a rate")).to_have_count(0)         # not while typing
    for odd in ("0,9x", "0", "-1"):
        rate.fill(odd)
        rate.blur()
        expect(drawer.get_by_text("Enter a rate above 0, such as 0.93.")).to_be_visible()
        expect(rate).to_have_value(odd)
        assert rate.get_attribute("aria-invalid") == "true"
    rate.fill("1.085")                          # a dot pasted from an English page: 1,085 or 1085?
    rate.blur()
    expect(drawer.get_by_text("This could be 1,085 or 1085. Type it one of these ways.")).to_be_visible()
    assert studio.live.ok("GET", "/api/preferences")["preferences"]["rates"]["USD/EUR"]["value"] == "0.935"
    rate.fill("0,9")
    expect(rate).not_to_have_attribute("aria-invalid", "true")


def test_rate_button_offline_says_why_and_lets_you_type_one(studio, no_network):
    studio.expect_error("503")
    page = studio.open()
    drawer = panel(page)
    drawer.get_by_label("Also show amounts in").select_option("GBP")
    expect(drawer.get_by_text("No rate yet.")).to_be_visible()
    assert no_network == []                     # choosing a currency asks nobody
    drawer.get_by_role("button", name="Get today's rate").click()
    expect(drawer.get_by_role("alert").filter(has_text="Check your connection, or type a rate.")).to_be_visible()
    assert no_network == ["www.ecb.europa.eu"]
    drawer.get_by_label("Rate").fill("0.78")
    expect(drawer.get_by_text("$5,000.00 is about £3,900.00.")).to_be_visible()
    expect(drawer.get_by_text("Typed in by you.")).to_be_visible()


def test_todays_rate_shows_its_date_and_source(studio, monkeypatch):
    monkeypatch.setattr(routes, "fetch_rate", lambda base, quote: Rate(value="0.776064", as_of="2026-12-24", source="ECB"))
    drawer = panel(studio.open())
    drawer.get_by_label("Also show amounts in").select_option("GBP")
    drawer.get_by_role("button", name="Get today's rate").click()
    expect(drawer.get_by_role("status").filter(
        has_text="European Central Bank, December 24, 2026. For information only.")).to_be_visible()
    expect(drawer.get_by_label("Rate")).to_have_value("0.776064")


def test_escape_closes_preferences_and_returns_focus(studio):
    page = studio.open()
    button = page.get_by_role("button", name="Preferences")
    button.focus()
    page.keyboard.press("Enter")
    drawer = page.get_by_role("dialog", name="Preferences")
    expect(drawer).to_be_visible()
    for _ in range(25):                         # the page behind cannot be reached
        page.keyboard.press("Tab")
        assert page.evaluate("document.activeElement === document.body || !!document.activeElement.closest('dialog')")
    page.keyboard.press("Escape")
    expect(drawer).to_be_hidden()
    expect(button).to_be_focused()
    button.click()
    page.mouse.click(20, 400)                   # beside the panel
    expect(drawer).to_be_hidden()


def test_keyboard_goes_straight_to_the_page(studio):
    page = studio.open()
    page.keyboard.press("Tab")
    expect(page.get_by_role("link", name="Skip to the page")).to_be_focused()
    page.keyboard.press("Enter")
    expect(page.locator("main")).to_be_focused()
    expect(page.get_by_role("heading", name="Runs")).to_be_visible()        # the address did not change


def test_an_address_that_leads_nowhere_says_so(studio):
    page = studio.open("/plans/x/money")
    expect(page.get_by_role("heading", name="Nothing here")).to_be_visible()
    page.get_by_role("link", name="Go to your runs").click()
    expect(page.get_by_role("heading", level=1)).to_be_focused()


def test_shared_server_asks_for_the_token_in_the_page(chromium, start):
    from tests.studio import Screen
    studio = Screen(chromium, start(token="let me in", expose_token=False))
    studio.expect_error("403")
    page = studio.open()
    field = page.get_by_label("Access token")
    field.fill("a guess")
    page.get_by_role("button", name="Open SocioSim").click()
    expect(page.get_by_text("That token was not accepted.")).to_be_visible()
    field.fill(" let me in ")
    page.keyboard.press("Enter")
    expect(page.get_by_role("heading", name="Runs")).to_be_visible()
    panel(page).get_by_label("Dark").check()
    saved(page)
    page.reload()                               # not asked again in this window
    expect(page.get_by_role("heading", name="Runs")).to_be_visible()
    studio.close()


def test_page_left_open_survives_a_restart(studio, start):
    studio.expect_error("Failed to load resource")      # refused, then a new token
    page = studio.open()
    port = studio.live.server.port
    studio.live.server.stop()
    panel(page).get_by_label("Dark").check()
    expect(page.get_by_text("Your preferences were not saved. SocioSim isn't answering.")).to_be_visible()
    again = Studio(studio.live.store, token="another", port=port)
    page.get_by_label("Light").check()
    saved(page)
    expect(page.get_by_text("Your preferences were not saved.")).to_be_hidden()
    assert studio.live.store.preferences()["theme"] == "light"
    studio.live.server = again.server


def test_socio_sim_not_running_says_so_and_tries_again(studio):
    studio.expect_error("Failed to load resource")
    page = studio.open()
    page.route("**/api/meta", lambda route: route.abort())
    page.reload()
    expect(page.get_by_role("alert")).to_contain_text("SocioSim isn't answering.")
    page.unroute("**/api/meta")
    page.get_by_role("button", name="Try again").click()
    expect(page.get_by_role("heading", name="Runs")).to_be_visible()


def test_backup_and_delete_everything(studio, tmp_path):
    studio.expect_error("422")
    studio.live.plan(FILE)
    (tmp_path / "studio.db.before-studio.bak").write_text("an older copy")
    page = studio.open()
    drawer = panel(page)
    drawer.get_by_label("Dark").check()
    expect(drawer.get_by_text(str(tmp_path.resolve()))).to_be_visible()
    with page.expect_download() as download:
        drawer.get_by_role("button", name="Back up plans and runs").click()
    copy = tmp_path / "copy.db"
    download.value.save_as(copy)
    assert sqlite3.connect(copy).execute("SELECT name FROM plans").fetchall() == [("Small",)]
    expect(drawer.get_by_text(f"Saved as {download.value.suggested_filename}, in your downloads.")).to_be_visible()

    drawer.locator("summary").click()
    words = drawer.get_by_label("Type “delete everything” to confirm")
    words.fill("delete")
    drawer.get_by_role("button", name="Delete everything").click()
    expect(drawer.get_by_role("alert").filter(has_text='Type "delete everything" to confirm.')).to_be_visible()
    assert studio.live.ok("GET", "/api/plans")["plans"]
    words.fill("Delete everything")
    words.press("Enter")
    expect(drawer.get_by_role("status").filter(has_text="Everything is deleted.")).to_contain_text("before-studio.bak")
    assert studio.live.ok("GET", "/api/plans")["plans"] == []
    expect(drawer.get_by_label("Match device").first).to_be_checked()
    assert page.evaluate("document.documentElement.dataset.theme") is None


@pytest.mark.parametrize("theme", ["light", "dark"])
@pytest.mark.parametrize("width", [1440, 700, 390, 320])
def test_shell_and_preferences_are_accessible(studio, theme, width):
    page = studio.open(theme=theme, width=width)
    accessible(page)
    drawer = panel(page)
    drawer.get_by_label("Also show amounts in").select_option("EUR")
    drawer.get_by_label("Rate").fill("x")
    drawer.locator("summary").click()
    expect(drawer.get_by_text("Enter a rate above 0")).to_be_visible()
    accessible(page)
    assert drawer.evaluate("d => d.scrollWidth <= d.clientWidth")
