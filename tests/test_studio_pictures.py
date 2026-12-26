"""Choosing the picture of a product, in the setup and in the feed, in a real browser."""

import io
import re

import pytest
from PIL import Image

from tests.studio import FILE, Painter, accessible
from tests.test_studio_feed import dressed, draw, only, posts, with_rival
from tests.test_studio_setup import is_saved, setup

expect = pytest.importorskip("playwright.sync_api", reason="playwright not installed").expect


@pytest.fixture
def live(start):
    return start(painter=Painter())


def photo(color="red", size=(3000, 4000), kind="JPEG", name="shoe.jpg"):
    out = io.BytesIO()
    Image.new("RGB", size, color).save(out, kind)
    return {"name": name, "mimeType": f"image/{kind.lower()}", "buffer": out.getvalue()}


def dialog(page, button="Change picture"):
    page.get_by_role("button", name=button).first.click()
    box = page.get_by_role("dialog", name=re.compile("^Picture of"))
    expect(box.get_by_role("group", name="Choose one")).to_be_visible()
    return box


def tries(studio, of="shoe"):
    return studio.live.ok("GET", f"/api/pictures/of/{of}?asked=")


def use(box):
    box.get_by_role("button", name="Use this picture").click()
    expect(box).to_have_count(0)


def test_change_picture_draw_another_use_it_and_see_it_in_the_feed(studio):
    studio.live.painter.letters = ["VAKA"]
    page = posts(studio, dressed(), still=False)
    box = dialog(page)
    expect(box.get_by_role("radio")).to_have_count(1)
    expect(box.get_by_role("radio", name="Name only")).to_be_focused()
    expect(box.get_by_role("radio", name="Name only")).to_be_checked()
    box.get_by_role("button", name="Draw a picture").click()
    first = box.get_by_role("radio", name="Drawn 1")
    expect(first).to_be_checked()                                   # what was asked for is looked at first
    expect(box).to_contain_text("Lettering found on it: “VAKA”. It may be nonsense or another brand's name.")
    studio.live.painter.go.clear()
    box.get_by_role("button", name="Draw another").click()
    expect(box).to_contain_text("Drawing, about half a minute")
    expect(box.get_by_role("progressbar")).to_have_attribute("value", "0.375")
    expect(page.locator(".post.ad .over")).to_have_text("Drawing a picture")
    studio.live.painter.go.set()
    expect(box.get_by_role("radio", name="Drawn 2")).to_be_checked()
    expect(box).to_contain_text("No lettering found. Look closely yourself: the check can miss small letters, "
                                "and shapes that look like a brand.")
    expect(box.get_by_role("img", name="Picture of Trail shoe, drawn by SocioSim")).to_be_visible()
    expect(page.locator(".post.ad .pic img")).to_have_count(0)      # not before it is used
    use(box)
    expect(page.locator(".post.ad .pic").get_by_role("img", name="Picture of Trail shoe, drawn by SocioSim")).to_be_visible()
    expect(page.locator(".post.ad .fresh")).to_have_count(1)
    expect(page.get_by_role("button", name="Change picture of Trail shoe")).to_be_focused()


def test_a_drawn_picture_waits_until_somebody_looked_at_it(studio):
    draw(studio)
    page = posts(studio, dressed())
    ad = page.locator(".post.ad")
    expect(ad.locator(".over")).to_have_text("A picture is ready")
    expect(ad.locator(".typeset")).to_be_visible()
    box = dialog(page, "Look at the picture")
    expect(box.get_by_role("radio", name="Drawn 1")).to_be_checked()
    use(box)
    expect(ad.get_by_role("img", name="Picture of Trail shoe")).to_be_visible()
    box = dialog(page)
    box.get_by_role("radio", name="Name only").check()
    use(box)
    expect(ad.locator(".typeset")).to_be_visible()
    expect(ad.locator(".over")).to_have_count(0)                    # looked at, and not wanted


def test_own_photo_replaces_the_picture_everywhere(studio):
    page, _ = setup(studio, FILE)
    box = dialog(page)
    box.get_by_label("Use my own photo").set_input_files(photo())
    expect(box.get_by_role("radio", name="Your photo")).to_be_checked()
    expect(box.locator("p.note[role=status]")).to_have_text(
        "Your photo, fitted to the shape of an ad. SocioSim changes nothing else in it.")
    expect(box).to_contain_text("Best is a photo of the product alone, without people.")
    kept = page.locator("dialog .inside > .pic img")
    page.wait_for_function("img => img.naturalWidth === 896 && img.naturalHeight === 1120", arg=kept.element_handle())
    use(box)
    expect(page.get_by_role("group", name="Picture").get_by_role("img", name="Your photo of Shoe")).to_be_visible()
    page.goto(page.url.replace("product", "advertising"))
    expect(page.locator(".your-ad").get_by_role("img", name="Your photo of Shoe")).to_be_visible()
    page = posts(studio, dressed())
    expect(page.locator(".post.ad").get_by_role("img", name="Your photo of Trail shoe")).to_be_visible()


@pytest.mark.parametrize("data, why", [
    (b"\0\0\0\x18ftypheic" + b"\0" * 9000, "SocioSim can't open HEIC pictures. Save it as JPEG first"),
    (b"%PDF-1.7" + b"\0" * 9000, "Choose a JPEG, PNG or WebP picture."),
    (b"", "Choose a JPEG, PNG or WebP picture.")])
def test_a_heic_file_is_refused_with_a_reason(studio, data, why):
    page = posts(studio, dressed())
    studio.expect_error("422")
    box = dialog(page)
    box.get_by_label("Use my own photo").set_input_files({"name": "x.heic", "mimeType": "image/heic", "buffer": data})
    expect(box.get_by_role("alert").filter(has_text=why)).to_be_visible()
    assert tries(studio)["tries"] == []
    box.get_by_label("Use my own photo").set_input_files(photo())       # and the next one works
    expect(box.get_by_role("radio", name="Your photo")).to_be_checked()
    expect(box.locator(".err", has_text="Choose")).to_have_count(0)


def test_draw_a_scene_around_a_photo_and_use_it(studio):
    page, _ = setup(studio, FILE)                                   # inside the setup's form
    box = dialog(page)
    expect(box.get_by_label("Where should it be?")).to_have_count(0)
    box.get_by_label("Use my own photo").set_input_files(photo())
    where = box.get_by_label("Where should it be?")
    studio.expect_error("422")
    where.press("Enter")
    expect(box).to_contain_text("Say where the product should be, for example: on a mossy rock.")
    where.fill("on a mossy rock by a stream")
    where.press("Enter")
    expect(box.get_by_role("radio", name="Drawn around your photo")).to_be_checked()
    expect(box).to_contain_text("No different lettering found. Compare it closely with your photo: small letters, "
                                "colors and parts can change.")
    assert "on a mossy rock by a stream" in studio.live.painter.drawn[-1][0]
    use(box)
    expect(page.get_by_role("group", name="Picture").get_by_role(
        "img", name="Picture of Shoe, drawn by SocioSim around your photo")).to_be_visible()
    assert "/product" in page.url


@pytest.mark.parametrize("how", ["Escape", "Close", "beside it"])
def test_closing_the_dialog_changes_nothing_and_gives_focus_back(studio, how):
    page = posts(studio, dressed())
    box = dialog(page)
    box.get_by_label("Use my own photo").set_input_files(photo())
    expect(box.get_by_role("radio", name="Your photo")).to_be_checked()
    if how == "Escape":
        page.keyboard.press("Escape")
    elif how == "Close":
        box.get_by_role("button", name="Close").click()
    else:
        page.mouse.click(5, 5)
    expect(box).to_have_count(0)
    assert (tries(studio)["show"], tries(studio)["chosen"]) == (None, False)
    expect(page.locator(".post.ad .typeset")).to_be_visible()
    expect(page.get_by_role("button", name="Look at the picture of Trail shoe")).to_be_focused()


def test_a_picture_that_comes_while_another_is_picked_does_not_take_over(studio):
    draw(studio)
    page = posts(studio, dressed())
    box = dialog(page, "Look at the picture")
    studio.live.painter.go.clear()
    box.get_by_role("button", name="Draw another").click()
    box.get_by_role("radio", name="Name only").check()
    studio.live.painter.go.set()
    expect(box.get_by_role("radio", name="Drawn 2")).to_be_visible()
    expect(box.get_by_role("radio", name="Name only")).to_be_checked()


def test_what_a_picture_cannot_be_drawn_from_is_said(studio):
    page = posts(studio, with_rival(dressed()))
    only(page, "Ads")
    page.get_by_role("button", name="Change picture of Peak & Co").click()
    box = page.get_by_role("dialog", name="Picture of Peak & Co")
    expect(box).to_contain_text("To draw one, say in the plan what this rival sells.")
    expect(box.get_by_role("button", name=re.compile("^Draw"))).to_have_count(0)
    expect(box.get_by_label("Use my own photo")).to_be_attached()


def test_an_app_has_no_drawing(studio):
    page = posts(studio, dressed(by="Budget Buddy", headline="Know where it went", button="Get the app",
                                 kind="app", ask=None, asked=""))
    box = dialog(page)
    expect(box.get_by_role("radio", name="On a phone")).to_be_checked()
    expect(box).not_to_contain_text("To draw one")
    expect(box.get_by_role("button", name=re.compile("^Draw"))).to_have_count(0)


@pytest.mark.parametrize("theme", ["light", "dark"])
def test_on_a_phone_the_close_button_is_not_lost_in_the_picture(studio, theme):
    page, _ = setup(studio, FILE, theme=theme, width=390)
    box = dialog(page)
    box.get_by_label("Use my own photo").set_input_files(photo("gray"))
    expect(box.get_by_role("radio", name="Your photo")).to_be_checked()
    behind, edge = box.get_by_role("button", name="Close").evaluate(
        "b => [getComputedStyle(b).backgroundColor, getComputedStyle(b.closest('dialog')).borderTopWidth]")
    assert behind == page.evaluate("getComputedStyle(document.body).backgroundColor") and edge == "1px"


def test_a_failed_drawing_says_why(studio, monkeypatch):
    def broken(*args):
        raise RuntimeError("odd")
    monkeypatch.setattr(studio.live.server.album, "_drawer", broken)
    page = posts(studio, dressed())
    box = dialog(page)
    box.get_by_role("button", name="Draw a picture").click()
    expect(box).to_contain_text("SocioSim hit a problem while drawing. Try again.")
    expect(box.get_by_role("button", name="Draw a picture")).to_have_attribute("aria-disabled", "false")


def test_a_renamed_product_keeps_its_photo(studio):
    page, plan = setup(studio)
    page.get_by_label("Product name").fill("Shoe")
    page.get_by_label("Product name").blur()
    is_saved(page)
    box = dialog(page)
    box.get_by_label("Use my own photo").set_input_files(photo())
    use(box)
    name = page.get_by_label("Product name")
    name.fill("Trail shoe")
    name.blur()
    is_saved(page)
    expect(page.get_by_role("img", name="Your photo of Trail shoe")).to_be_visible()
    page.get_by_role("button", name="Add another product").click()
    page.get_by_label("Product name").fill("Sock")
    page.get_by_label("Product name").blur()
    is_saved(page)
    one, two = plan()["products"]
    assert re.fullmatch("[0-9a-f]{16}", two["picture"]) and two["picture"] != one["picture"]
    expect(page.get_by_text("You can choose its picture once a campaign advertises it.")).to_be_visible()


@pytest.mark.parametrize("theme, width", [("light", 1440), ("dark", 1440), ("dark", 390), ("light", 320)])
def test_dialog_and_new_fields_pass_axe_in_both_themes(studio, theme, width):
    studio.live.painter.letters = ["VAKA"]
    draw(studio, "Shoe")
    page, _ = setup(studio, FILE, theme=theme, width=width)
    box = dialog(page)
    expect(box.get_by_role("radio", name="Drawn 1")).to_be_visible()
    box.get_by_role("radio", name="Drawn 1").check()
    accessible(page)
    box.get_by_label("Use my own photo").set_input_files(photo())
    expect(box.get_by_label("Where should it be?")).to_be_visible()
    accessible(page)
    page.evaluate("document.documentElement.style.fontSize = '200%'")
    accessible(page)
    use(box)
    accessible(page)
