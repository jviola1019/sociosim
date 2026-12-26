"""Setting up the drawing parts and deleting pictures, in Preferences, in a real browser.
A small server on this computer stands in for the ones the parts come from."""

import threading

import pytest

from socio_sim.pictures import parts as parts_module
from socio_sim.pictures.parts import Installer
from tests.studio import FILE, accessible
from tests.test_picture_parts import FILES, Files
from tests.test_studio_pictures import dialog
from tests.test_studio_pictures_api import photo
from tests.test_studio_setup import setup
from tests.test_studio_shell import panel

expect = pytest.importorskip("playwright.sync_api", reason="playwright not installed").expect

ALL = "0.1 MB"                      # what the stand-in parts come to


@pytest.fixture
def files():
    files = Files()
    yield files
    for event in files.wait.values():
        event.set()
    files.server.shutdown()
    files.server.server_close()


@pytest.fixture
def live(start, files, tmp_path, monkeypatch):
    """On a computer that can draw, whatever the tests run on."""
    monkeypatch.setattr(parts_module, "graphics_card", lambda: ("GeForce RTX 3070", 8192))
    monkeypatch.setattr(parts_module.platform, "system", lambda: "Windows")
    files.content["/scene.bin"] = FILES["/model.bin"][::-1]
    scene = files.part("/scene.bin", "scene.bin", "Scene model")
    return start(installer=Installer(tmp_path / "parts", files.parts(), only=files.base),
                 scenes=Installer(tmp_path / "parts", [scene], only=files.base))


def hold(files, path="/model.bin", at=60_000):
    """Send only the beginning of this file, until the event that is returned is set."""
    files.cut[path], files.wait[path] = at, threading.Event()
    return files.wait[path]


def section(page):
    return panel(page).get_by_role("region", name="Pictures")


def installed(studio):
    installer = studio.live.server.album.installer
    installer.wait()
    installer.start()
    installer.wait()
    assert installer.ready()


def test_install_to_the_end_with_the_panel_closed_in_between(studio, files):
    going = hold(files)
    page = studio.open()
    pictures = section(page)
    expect(pictures.get_by_role("listitem")).to_have_text([
        "Programprogram.zip (MIT license)0.0 MB", "Modelmodel.bin (MIT license)0.1 MB", "Readerreader.whl (MIT license)0.0 MB",
        "Scene modelscene.bin (MIT license)0.1 MB"])
    expect(pictures).to_contain_text("Nothing about your plan leaves it.")
    expect(pictures).to_contain_text(f"Takes {ALL} of disk space. Found: GeForce RTX 3070, 8 GB.")
    assert files.asked == []                                        # nothing before somebody asks for it
    pictures.get_by_role("button", name=f"Download and install, {ALL}").click()
    expect(pictures).to_contain_text(f"Downloading the model, {ALL} of {ALL}")
    share = float(pictures.get_by_role("progressbar", name="Download").get_attribute("value"))
    assert .5 < share < .7
    page.keyboard.press("Escape")
    expect(page.get_by_role("dialog")).to_have_count(0)
    pictures = section(page)
    expect(pictures.get_by_role("button", name="Stop")).to_be_visible()
    files.content["/model.bin"] = FILES["/model.bin"]
    going.set()                                                     # the connection is cut here
    expect(pictures.get_by_role("alert").filter(has_text="Check your connection and try again. What has arrived is kept.")).to_be_visible()
    pictures.get_by_role("button", name="Carry on with the download").click()
    expect(pictures.get_by_text("Installed", exact=True)).to_have_count(3)
    expect(pictures.get_by_role("button", name=f"Remove, frees {ALL}")).to_be_visible()
    expect(pictures.get_by_role("alert").filter(has_text="connection")).to_have_count(0)
    assert files.asked[-2] == ("/model.bin", "bytes=60000-")
    assert studio.live.server.album.installer.ready()


def test_stop_keeps_what_has_arrived_and_it_can_be_thrown_away(studio, files):
    hold(files)
    page = studio.open()
    pictures = section(page)
    pictures.get_by_role("button", name="Download and install").click()
    pictures.get_by_role("button", name="Stop").click()
    files.wait["/model.bin"].set()
    expect(pictures.get_by_role("button", name="Carry on with the download, 0.0 MB to go")).to_be_visible()
    pictures.get_by_role("button", name=f"Throw away what has arrived, {ALL}").click()
    pictures.get_by_role("button", name="Throw it away").click()
    expect(pictures.get_by_role("button", name=f"Download and install, {ALL}")).to_be_visible()


def test_the_scenes_come_after_the_rest_and_alone(studio, files):
    page = studio.open()
    pictures = section(page)
    expect(pictures).to_contain_text("Scenes around your photos")
    expect(pictures).to_contain_text("Needs the parts above first.")
    expect(pictures.get_by_role("button", name="around your photos")).to_have_count(0)
    installed(studio)
    page.reload()
    pictures = section(page)
    pictures.get_by_role("button", name=f"Download, {ALL} for scenes around your photos").click()
    expect(pictures.get_by_text("Installed", exact=True)).to_have_count(4)
    pictures.get_by_role("button", name=f"Remove, frees {ALL} for scenes around your photos").click()
    pictures.get_by_role("group", name="Remove the parts for scenes? Your pictures stay.").get_by_role("button", name="Remove").click()
    expect(pictures.get_by_text("Installed", exact=True)).to_have_count(3)
    assert studio.live.server.album.installer.ready() and not studio.live.server.album.scenes.ready()


def test_a_computer_without_the_right_card_says_why_and_what_works(studio, files, monkeypatch):
    monkeypatch.setattr(parts_module, "graphics_card", lambda: None)
    pictures = section(studio.open())
    expect(pictures).to_contain_text("SocioSim found no NVIDIA graphics card. Drawing needs one with 8 GB of memory.")
    expect(pictures).to_contain_text("Your own photo works without it. With neither, an ad shows the product's name.")
    expect(pictures.get_by_role("button")).to_have_count(0)
    expect(pictures).not_to_contain_text("Found:")


def test_a_damaged_file_is_said_and_asked_for_again(studio, files):
    files.content["/model.bin"] = b"x" * len(FILES["/model.bin"])
    pictures = section(studio.open())
    pictures.get_by_role("button", name="Download and install").click()
    expect(pictures.get_by_role("alert").filter(has_text="model.bin arrived damaged. Try again.")).to_be_visible()
    files.content["/model.bin"] = FILES["/model.bin"]
    pictures.get_by_role("button", name="Carry on with the download").click()
    expect(pictures.get_by_text("Installed", exact=True)).to_have_count(3)


def test_delete_saved_pictures_asks_first(studio):
    for of in ("shoe", "sock"):
        studio.live.ok("POST", f"/api/pictures/of/{of}/own", {"image": photo()})
    page = studio.open()
    pictures = section(page)
    expect(pictures.get_by_text("2 pictures saved")).to_contain_text("They are in your backup.")
    delete = pictures.get_by_role("button", name="Delete saved pictures")
    delete.click()
    ask = pictures.get_by_role("group", name="Delete 2 pictures, your own photos too? This can't be undone.")
    expect(ask.get_by_role("button", name="Keep them")).to_be_focused()
    ask.get_by_role("button", name="Keep them").click()
    expect(delete).to_be_focused()
    assert studio.live.ok("GET", "/api/pictures")["count"] == 2
    delete.click()
    ask.get_by_role("button", name="Delete them").click()
    expect(pictures.get_by_text("pictures saved")).to_have_count(0)
    expect(pictures.get_by_role("heading", name="Pictures")).to_be_focused()     # the button is gone
    assert studio.live.ok("GET", "/api/pictures")["count"] == 0


def test_remove_deletes_the_parts_and_keeps_the_pictures(studio, tmp_path):
    installed(studio)
    studio.live.ok("POST", "/api/pictures/of/shoe/own", {"image": photo()})
    pictures = section(studio.open())
    expect(pictures.get_by_text("1 picture saved")).to_contain_text("It is in your backup.")
    pictures.get_by_role("button", name=f"Remove, frees {ALL}").click()
    ask = pictures.get_by_role("group", name="Remove the parts that draw? Your pictures stay.")
    ask.get_by_role("button", name="Remove").click()
    expect(pictures.get_by_role("button", name=f"Download and install, {ALL}")).to_be_visible()
    assert not (tmp_path / "parts").exists()
    assert studio.live.ok("GET", "/api/pictures")["count"] == 1


def test_set_up_pictures_leads_from_the_dialog_to_the_right_place(studio):
    page, _ = setup(studio, FILE)
    dialog(page).get_by_role("button", name=f"Set up pictures, {ALL}").click()
    drawer = page.get_by_role("dialog", name="Preferences")
    title = drawer.get_by_role("heading", name="Pictures")
    expect(title).to_be_focused()
    expect(title).to_be_in_viewport()


@pytest.mark.parametrize("theme, width", [("light", 1440), ("dark", 1440), ("light", 390), ("dark", 320)])
def test_pictures_in_preferences_are_accessible(studio, files, theme, width):
    hold(files)
    studio.live.ok("POST", "/api/pictures/of/shoe/own", {"image": photo()})
    page = studio.open(theme=theme, width=width)
    pictures = section(page)
    pictures.get_by_role("button", name="Delete saved pictures").click()
    accessible(page)
    pictures.get_by_role("button", name="Download and install").click()
    expect(pictures.get_by_role("progressbar")).to_be_visible()
    accessible(page)
    files.wait["/model.bin"].set()
    installed(studio)
    expect(pictures.get_by_role("button", name="Download, ")).to_be_visible()
    accessible(page)
    assert page.get_by_role("dialog").evaluate("d => d.scrollWidth <= d.clientWidth")
