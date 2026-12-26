"""The pictures of a product: tries, choice, own photos, and the line of those still to be drawn."""

import base64
import io
import threading
import time

import pytest
from PIL import Image

from socio_sim.pictures import album as album_module
from socio_sim.pictures.album import Album
from socio_sim.pictures.ask import Ask, fingerprint
from socio_sim.pictures.draw import CannotDraw
from socio_sim.pictures.parts import Installer, load_parts
from socio_sim.scenario import Scenario
from socio_sim.scenario.feed import cards_of
from socio_sim.storage import RunStore
from tests.studio import FILE, Painter

SHOE = Ask(kind="ship", name="Shoe", looks="a gray shoe")
RED = Ask(kind="ship", name="Shoe", looks="a red shoe")
BOX = Ask(kind="subscription", name="Box")


class Studio:
    def __init__(self, folder):
        self.store, self.painter, self.running = RunStore(folder / "studio.db"), Painter(), threading.Event()
        self.album = Album(self.store, Installer(folder / "parts", []), Installer(folder / "parts", []), self.running.is_set,
                           self.painter, self.painter.read)

    def tries(self, of="shoe", ask=SHOE):
        return self.album.tries(of, fingerprint(ask))

    def wait(self, until, of="shoe", ask=SHOE):
        end = time.monotonic() + 10
        while not until(now := self.tries(of, ask)):
            assert time.monotonic() < end, now
            time.sleep(.01)
        return now

    def drawn(self, of="shoe", ask=SHOE):
        return self.wait(lambda t: t.drawing is None and not t.waiting, of, ask)


@pytest.fixture
def studio(tmp_path):
    studio = Studio(tmp_path)
    yield studio
    studio.album.close()


def cards(**product):
    file = FILE | {"products": [FILE["products"][0] | product], "rivals": [
        {"name": "Vaka", "budget_minor": 100, "sells": "a blue shoe", "picture": "vaka"},
        {"name": "Nobody described", "budget_minor": 100, "picture": "nobody"}]}
    return cards_of(Scenario.model_validate(file))


def as_url(data, kind="image/jpeg"):
    return f"data:{kind};base64,{base64.b64encode(data).decode()}"


def saved(image, kind, **options):
    out = io.BytesIO()
    image.save(out, kind, **options)
    return out.getvalue()


def opened(data_url):
    head, _, data = data_url.partition(",")
    assert head == "data:image/webp;base64"
    return Image.open(io.BytesIO(base64.b64decode(data)), formats=("WEBP",))


# -- drawing -----------------------------------------------------------------
def test_one_try_is_drawn_and_waits_until_somebody_looked_at_it(studio):
    assert studio.tries().model_dump() == {
        "tries": [], "show": None, "chosen": False, "drawing": None, "waiting": False, "error": None}
    studio.painter.go.clear()
    studio.album.draw("shoe", SHOE)
    studio.painter.begun.wait(10)
    assert studio.tries().drawing == 3 / 8 and studio.tries("box", BOX).drawing is None
    studio.painter.go.set()
    now = studio.drawn()
    [one] = now.tries
    assert (one.made, one.letters, one.fine, one.earlier, now.show, now.chosen) == ("drawn", "", True, False, None, False)
    studio.album.choose("shoe", one.id)
    assert (studio.tries().show, studio.tries().chosen) == (one.id, True)
    assert opened(studio.album.image(one.id)).size == (896, 1120)
    assert studio.album.image("none") is None


def test_a_run_goes_first(studio):
    studio.painter.go.clear()
    studio.album.draw("shoe", SHOE)
    studio.painter.begun.wait(10)
    began = time.monotonic()
    studio.running.set()
    studio.wait(lambda t: t.waiting)
    assert time.monotonic() - began < 1 and studio.painter.stopped == 1
    studio.painter.go.set()
    time.sleep(.7)
    assert len(studio.painter.drawn) == 1 and not studio.tries().tries      # nothing while it runs
    studio.running.clear()
    assert len(studio.drawn().tries) == 1
    assert [seed for _, seed in studio.painter.drawn] == [1, 1]             # the same picture, not the next


def test_three_tries_then_the_name(studio):
    studio.painter.letters = ["VAKA", "VAKO", "VOKA", "VUKA"]
    studio.album.draw_missing(cards()[:1])
    now = studio.drawn(ask=cards()[0].ask)
    assert [(t.letters, t.fine) for t in now.tries] == [("VAKA", False), ("VAKO", False), ("VOKA", False)]
    assert (now.show, now.chosen) == (None, False)
    assert [seed for _, seed in studio.painter.drawn] == [1, 2, 3]


def test_the_first_fine_try_ends_it(studio):
    studio.painter.letters = ["VAKA"]
    studio.album.draw_missing(cards()[:1])
    now = studio.drawn(ask=cards()[0].ask)
    assert [t.fine for t in now.tries] == [False, True] and now.show is None


def test_draw_another_uses_the_next_seed_even_after_a_restart(studio):
    studio.album.draw("shoe", SHOE)
    studio.drawn()
    again = Album(studio.store, studio.album.installer, studio.album.scenes, studio.running.is_set, studio.painter,
                  studio.painter.read)
    again.draw("shoe", SHOE)
    studio.wait(lambda t: len(t.tries) == 2)
    again.close()
    assert [seed for _, seed in studio.painter.drawn] == [1, 2]


def test_only_what_has_no_picture_yet_is_drawn(studio):
    red = studio.album.own("shoe", as_url(saved(Image.new("RGB", (40, 50), "red"), "PNG")))
    studio.album.draw_missing(cards())
    studio.drawn("vaka", cards()[1].ask)
    assert [p.split(".")[0] for p, _ in studio.painter.drawn] == ["a blue shoe"]        # not the rival with only a name
    studio.album.draw_missing(cards())
    studio.album.choose("shoe", None)
    studio.album.draw_missing(cards() + cards(kind="app"))
    time.sleep(.1)
    assert len(studio.painter.drawn) == 1 and studio.tries().tries[0].id == red


def test_two_ads_for_one_product_need_one_picture(studio):
    studio.painter.go.clear()
    studio.album.draw_missing([*cards()[:1], *cards()[:1]])
    studio.painter.begun.wait(10)
    studio.album.draw_missing(cards()[:1])
    studio.painter.go.set()
    studio.drawn(ask=cards()[0].ask)
    assert len(studio.painter.drawn) == 1


def test_what_a_person_asks_for_comes_before_the_rest(studio):
    studio.painter.go.clear()
    studio.album.draw_missing(cards())
    studio.painter.begun.wait(10)
    studio.album.draw("box", BOX)
    studio.painter.go.set()
    studio.drawn("vaka", cards()[1].ask)
    assert [p.split(".")[0] for p, _ in studio.painter.drawn] == [
        "Shoe", "What one delivery contains: Box", "a blue shoe"]


def test_a_new_description_ends_the_drawing_of_the_old_one(studio):
    studio.painter.go.clear()
    studio.album.draw("shoe", SHOE)
    studio.painter.begun.wait(10)
    studio.album.draw("shoe", RED)
    studio.wait(lambda t: studio.painter.stopped, ask=RED)
    studio.painter.go.set()
    [only] = studio.drawn(ask=RED).tries
    assert not only.earlier


def test_a_choice_outlives_a_new_description(studio):
    studio.album.draw("shoe", SHOE)
    [gray] = studio.drawn().tries
    assert not gray.earlier and studio.tries(ask=RED).tries[0].earlier
    studio.album.choose("shoe", gray.id)
    assert (studio.tries(ask=RED).show, studio.tries(ask=RED).chosen) == (gray.id, True)
    studio.album.choose("shoe", None)
    assert (studio.tries().show, studio.tries().chosen) == (None, True)         # the name, on purpose
    with pytest.raises(LookupError):
        studio.album.choose("box", gray.id)                                     # another product's picture


def test_a_picture_of_an_earlier_description_does_not_count_as_there(studio):
    studio.album.draw("shoe", SHOE)
    studio.drawn()
    studio.album.draw_missing(cards(looks="a red shoe")[:1])
    assert [t.earlier for t in studio.drawn(ask=RED).tries] == [True, False]


def test_a_failed_drawing_says_why_and_the_next_one_goes_on(studio, caplog):
    problems = [CannotDraw("There isn't enough memory to draw."), RuntimeError("odd")]

    def broken(*args):
        raise problems.pop(0)
    draws, studio.album._drawer = studio.album._drawer, broken
    studio.album.draw("shoe", SHOE)
    assert studio.wait(lambda t: t.error).error == "There isn't enough memory to draw."
    studio.album.draw("box", BOX)
    assert "problem while drawing" in studio.wait(lambda t: t.error, "box", BOX).error and "odd" in caplog.text
    studio.album._drawer = draws
    studio.album.draw("shoe", SHOE)
    assert studio.drawn().error is None and len(studio.tries().tries) == 1


def test_without_the_parts_nothing_is_drawn_and_it_says_what_to_do(tmp_path, monkeypatch):
    monkeypatch.setattr("socio_sim.pictures.parts.graphics_card", lambda: ("GeForce RTX 3070", 8192))
    monkeypatch.setattr("socio_sim.pictures.parts.platform.system", lambda: "Windows")
    album = Album(RunStore(tmp_path / "studio.db"), Installer(tmp_path / "parts"), Installer(tmp_path / "parts"),
                  lambda: False)
    album.draw_missing(cards())
    with pytest.raises(CannotDraw, match="Set up pictures in Preferences"):
        album.draw("shoe", SHOE)
    monkeypatch.setattr("socio_sim.pictures.parts.platform.system", lambda: "Linux")
    with pytest.raises(CannotDraw, match="only on Windows"):
        album.draw("shoe", SHOE)
    assert not album.tries("shoe", fingerprint(SHOE)).waiting
    album.close()


# -- our photos ----------------------------------------------------------------
def test_the_photo_of_an_example_is_shown_while_it_fits(studio, tmp_path, monkeypatch):
    monkeypatch.setattr(album_module, "PHOTOS", tmp_path)
    monkeypatch.setattr(album_module, "_ours", lambda: {fingerprint(SHOE): "trail-shoe.webp"})
    (tmp_path / "trail-shoe.webp").write_bytes(saved(Image.new("RGB", (896, 1120)), "WEBP"))
    now = studio.tries()
    assert [(t.id, t.made, t.earlier) for t in now.tries] == [("trail-shoe", "ours", False)] and now.show == "trail-shoe"
    assert opened(studio.album.image("trail-shoe")).size == (896, 1120)
    assert studio.tries(ask=RED).tries == []
    studio.album.choose("shoe", "trail-shoe")
    assert studio.tries(ask=RED).show == "trail-shoe" == studio.tries(ask=RED).tries[0].id
    studio.album.draw_missing(cards(looks="a gray shoe")[:1])
    own = studio.album.own("shoe", as_url(saved(Image.new("RGB", (40, 50), "red"), "PNG")))
    assert studio.tries().show == "trail-shoe" and studio.tries().tries[1].id == own and not studio.painter.drawn


# -- own photos ----------------------------------------------------------------
def test_a_phone_photo_is_turned_upright_and_loses_its_place(studio):
    """As a phone saves it: the sensor's rows, and a note to turn them."""
    image = Image.new("RGB", (4000, 3000), (20, 20, 200))
    image.paste((200, 20, 20), (0, 0, 1000, 3000))          # becomes the top
    exif = Image.Exif()
    exif[0x0112] = 6                                        # turn right by a quarter
    exif.get_ifd(0x8825)[2] = (48.0, 51.0, 30.0)            # latitude
    exif[0x9286] = b"a comment"
    photo = saved(image, "JPEG", exif=exif, comment=b"home")
    assert Image.open(io.BytesIO(photo)).getexif().get_ifd(0x8825)
    kept = opened(studio.album.image(studio.album.own("shoe", as_url(photo))))
    assert kept.size == (896, 1120) and not kept.getexif() and set(kept.info) <= {"loop", "background", "timestamp", "duration"}
    top, bottom = kept.convert("RGB").getpixel((448, 10)), kept.convert("RGB").getpixel((448, 1110))
    assert top[0] > 150 > top[2] and bottom[2] > 150 > bottom[0]
    now = studio.tries()
    assert (now.show, now.chosen, [t.made for t in now.tries]) == (None, False, ["own"])       # kept, not used yet


def test_a_small_photo_is_cut_and_not_blown_up(studio):
    image = Image.effect_noise((300, 200), 90).convert("RGB")
    kept = opened(studio.album.image(studio.album.own("shoe", as_url(saved(image, "PNG"), "image/png"))))
    assert kept.size == (160, 200)


@pytest.mark.parametrize("size, product, corner", [
    ((3000, 1000), (100, 300, 2900, 700), (448, 5)), ((500, 2000), (100, 100, 400, 1900), (5, 560))])
def test_a_product_on_a_plain_background_is_kept_whole(studio, size, product, corner):
    """A shoe from the side is much wider than a post. What is see-through turns white."""
    image = Image.new("RGBA", size, (0, 0, 0, 0))
    image.paste((200, 20, 20, 255), product)
    kept = opened(studio.album.image(studio.album.own("shoe", as_url(saved(image, "PNG"), "image/png")))).convert("RGB")
    assert kept.size == (896, 1120) and min(kept.getpixel(corner)) > 250
    red = kept.getchannel("B").point(lambda v: 255 * (v < 128)).getbbox()
    share = (red[2] - red[0]) / (red[3] - red[1])
    assert share == pytest.approx((product[2] - product[0]) / (product[3] - product[1]), rel=.02)


def test_empty_background_is_cut_so_that_the_product_stays_large(studio):
    image = Image.new("RGB", (4200, 1400), "white")
    image.paste((200, 20, 20), (1820, 420, 2380, 980))
    kept = opened(studio.album.image(studio.album.own("shoe", as_url(saved(image, "PNG"))))).convert("RGB")
    left, _, right, _ = kept.getchannel("B").point(lambda v: 255 * (v < 128)).getbbox()
    assert kept.size == (896, 1120) and right - left == pytest.approx(448, abs=4)


def huge_png():
    """40 megapixels are allowed. This file only says it has more."""
    data = bytearray(saved(Image.new("L", (1, 1)), "PNG"))
    data[16:24] = (9000).to_bytes(4, "big") + (9000).to_bytes(4, "big")
    import zlib
    data[29:33] = zlib.crc32(data[12:29]).to_bytes(4, "big")
    return bytes(data)


CUT_JPEG = saved(Image.effect_noise((400, 500), 90).convert("RGB"), "JPEG")[:9000]
HEIC = b"\0\0\0\x18ftypheic\0\0\0\0mif1heic" + bytes(200)


@pytest.mark.parametrize("bad, why", [
    ("", "JPEG, PNG or WebP"), ("nonsense", "JPEG, PNG or WebP"), ("data:image/png;base64,%%%", "JPEG, PNG or WebP"),
    (as_url(b""), "JPEG, PNG or WebP"), (as_url(b"<svg xmlns='http://www.w3.org/2000/svg'/>", "image/svg+xml"), "JPEG, PNG or WebP"),
    (as_url(saved(Image.new("RGB", (9, 9)), "TIFF")), "JPEG, PNG or WebP"),
    (as_url(HEIC), "HEIC"), (as_url(huge_png(), "image/png"), "40 megapixels"), (as_url(CUT_JPEG), "damaged")])
def test_what_is_not_a_picture_is_refused_with_a_reason(studio, bad, why):
    with pytest.raises(ValueError, match=why):
        studio.album.own("shoe", bad)
    assert studio.tries().tries == []


# -- a scene around an own photo -------------------------------------------------
RED_PHOTO = as_url(saved(Image.new("RGB", (400, 500), "red"), "PNG"))


def test_a_scene_is_shown_only_after_it_was_chosen(studio):
    photo = studio.album.own("shoe", RED_PHOTO)
    studio.album.scene("shoe", photo, "on a <mossy> rock")
    now = studio.drawn()
    assert [(t.made, t.fine, t.letters, t.earlier) for t in now.tries] == [
        ("own", True, "", False), ("scene", True, "", False)]
    [(asked, seed)], [given] = studio.painter.drawn, studio.painter.photos
    assert asked.startswith("Place this exact product on a mossy rock. Keep its shape") and seed == 1
    assert given.size == (400, 500) and given.getpixel((9, 9))[0] > 200
    assert now.show is None
    studio.album.choose("shoe", now.tries[1].id)
    assert studio.tries(ask=RED).show == now.tries[1].id
    studio.album.scene("shoe", photo, "on a mossy rock")
    studio.wait(lambda t: len(t.tries) == 3)
    assert [seed for _, seed in studio.painter.drawn] == [1, 2]             # another one of the same place


def test_a_scene_that_changed_the_lettering_says_what_differs(studio):
    photo = studio.album.own("shoe", RED_PHOTO)
    studio.painter.letters = ["ACME", "ACHE"]
    studio.album.scene("shoe", photo, "on a rock")
    scene = studio.drawn().tries[1]
    assert (scene.fine, scene.letters) == (False, "ACME on your photo, ACHE in the scene")


def test_a_scene_needs_a_photo_of_this_product(studio):
    studio.album.draw("shoe", SHOE)
    [drawn] = studio.drawn().tries
    other = studio.album.own("box", RED_PHOTO)
    for photo in (drawn.id, other, "none"):
        with pytest.raises(LookupError):
            studio.album.scene("shoe", photo, "on a rock")


def test_a_run_goes_before_a_scene(studio):
    photo = studio.album.own("shoe", RED_PHOTO)
    studio.painter.go.clear()
    studio.album.scene("shoe", photo, "on a rock")
    studio.painter.begun.wait(10)
    studio.running.set()
    studio.wait(lambda t: t.waiting)
    studio.painter.go.set()
    studio.running.clear()
    assert studio.drawn().tries[1].made == "scene" and [seed for _, seed in studio.painter.drawn] == [1, 1]


def delete_the_photo(studio):
    """With the only plan that uses it."""
    studio.store.delete_plan(studio.store.save_plan({"name": "Shoes", "products": [{"picture": "shoe"}]})["id"])
    studio.store.purge(older_than_s=-1)
    assert not [p for p in studio.store.pictures("shoe") if p["made"] == "own"]


def test_a_scene_whose_photo_was_deleted_while_it_waited_leaves_the_line(studio, monkeypatch):
    looked, look = [], studio.store.picture
    monkeypatch.setattr(studio.store, "picture", lambda picture: looked.append(picture) or look(picture))
    photo = studio.album.own("shoe", RED_PHOTO)
    studio.running.set()
    studio.album.scene("shoe", photo, "on a rock")
    delete_the_photo(studio)
    studio.running.clear()
    studio.album.draw("box", BOX)
    assert studio.drawn("box", BOX).tries and not studio.drawn().tries
    time.sleep(.1)
    assert len(looked) == 1 and len(studio.painter.drawn) == 1      # the box; the photo was looked for once


def test_a_scene_whose_photo_was_deleted_while_it_was_drawn_is_not_kept(studio):
    photo = studio.album.own("shoe", RED_PHOTO)
    studio.painter.go.clear()
    studio.album.scene("shoe", photo, "on a rock")
    studio.painter.begun.wait(10)
    delete_the_photo(studio)
    studio.painter.go.set()
    assert studio.drawn().tries == [] and studio.album.saved() == (0, 0)


def test_a_scene_without_its_parts_says_what_is_missing(studio, tmp_path, monkeypatch):
    monkeypatch.setattr("socio_sim.pictures.parts.graphics_card", lambda: ("GeForce RTX 3070", 8192))
    monkeypatch.setattr("socio_sim.pictures.parts.platform.system", lambda: "Windows")
    photo = studio.album.own("shoe", RED_PHOTO)
    studio.album.scenes = Installer(tmp_path / "parts", load_parts(photos=True))
    with pytest.raises(CannotDraw, match="Set up scenes in Preferences"):
        studio.album.scene("shoe", photo, "on a rock")
    studio.album.draw("shoe", SHOE)                             # the rest goes on without them
    assert studio.drawn().tries[1].made == "drawn"


# -- deleting --------------------------------------------------------------------
def test_deleting_all_ends_the_drawing_and_empties_the_line(studio):
    studio.album.own("box", as_url(saved(Image.new("RGB", (40, 50), "red"), "PNG")))
    count, size = studio.album.saved()
    assert count == 1 and size > 20
    studio.painter.go.clear()
    studio.album.draw_missing(cards())
    studio.painter.begun.wait(10)
    studio.album.clear()
    studio.painter.go.set()
    time.sleep(.1)
    assert studio.album.saved() == (0, 0) and len(studio.painter.drawn) == 1
    assert not studio.tries("vaka", cards()[1].ask).waiting and not studio.tries("box", BOX).chosen


def test_nothing_is_drawn_after_closing(studio):
    studio.painter.go.clear()
    studio.album.draw_missing(cards())
    studio.painter.begun.wait(10)
    began = time.monotonic()
    studio.album.close()
    assert time.monotonic() - began < 2 and studio.painter.stopped == 1
    studio.painter.go.set()
    studio.album.draw_missing(cards())
    time.sleep(.1)
    assert len(studio.painter.drawn) == 1 and studio.album.saved() == (0, 0)


def test_the_parts_are_removed_after_the_drawing_has_ended(studio):
    order = []
    studio.album.installer.remove = lambda: order.append(studio.painter.stopped)
    studio.painter.go.clear()
    studio.album.draw_missing(cards())
    studio.painter.begun.wait(10)
    studio.album.remove_parts(studio.album.installer)
    assert order == [1] and not studio.tries("vaka", cards()[1].ask).waiting
