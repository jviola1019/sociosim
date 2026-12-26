"""The routes for pictures and for the drawing parts."""

import base64
import io
import time

import pytest
from PIL import Image

from socio_sim.pictures.ask import Ask, fingerprint
from socio_sim.pictures.parts import Installer, load_parts
from socio_sim.storage import RunStore
from tests.studio import FILE, JSON, Painter

SHOE = Ask(kind="ship", name="Shoe", looks="a gray shoe")
ASKED = fingerprint(SHOE)


def photo(color="red", size=(40, 50), kind="PNG"):
    out = io.BytesIO()
    Image.new("RGB", size, color).save(out, kind)
    return f"data:image/{kind.lower()};base64,{base64.b64encode(out.getvalue()).decode()}"


@pytest.fixture
def live(start):
    return start(painter=Painter())


def tries(live, of="shoe", asked=ASKED):
    return live.ok("GET", f"/api/pictures/of/{of}?asked={asked}")


def drawn(live, of="shoe", asked=ASKED):
    end = time.monotonic() + 10
    while (now := tries(live, of, asked))["drawing"] is not None or now["waiting"]:
        assert time.monotonic() < end, now
        time.sleep(.01)
    return now


def test_draw_another_look_at_it_and_choose_it(live):
    live.ok("POST", "/api/pictures/of/shoe/draw", SHOE.model_dump())
    assert drawn(live)["show"] is None                                      # until somebody chose it
    live.ok("POST", "/api/pictures/of/shoe/draw", SHOE.model_dump())
    both = drawn(live)["tries"]
    assert len(both) == 2
    live.ok("PUT", "/api/pictures/of/shoe", {"show": both[1]["id"]})
    assert (tries(live)["show"], tries(live)["chosen"]) == (both[1]["id"], True)
    assert live.ok("GET", f"/api/pictures/{both[1]['id']}")["image"].startswith("data:image/webp;base64,UklG")
    live.ok("PUT", "/api/pictures/of/shoe", {"show": None})
    assert (tries(live)["show"], tries(live)["chosen"]) == (None, True)


@pytest.mark.parametrize("method, path, body, status", [
    ("GET", "/api/pictures/none", None, 404),
    ("PUT", "/api/pictures/of/shoe", {"show": "none"}, 404),
    ("PUT", "/api/pictures/of/shoe", {}, 422),
    ("GET", "/api/pictures/of/UP?asked=", None, 422),
    ("GET", "/api/pictures/of/shoe?asked=x", None, 422),
    ("POST", "/api/pictures/of/shoe/draw", {"kind": "app", "name": "x"}, 422),
    ("POST", "/api/pictures/of/shoe/draw", {"kind": "ship", "name": "x" * 500}, 422),
    ("POST", "/api/pictures/of/shoe/own", {"image": "data:image/gif;base64,R0lGODlh"}, 422),
    ("POST", "/api/pictures/of/shoe/scene", {"photo": "x", "where": ""}, 422),
    ("POST", "/api/pictures/of/shoe/scene", {"photo": "x", "where": " () "}, 422),
    ("POST", "/api/pictures/of/shoe/scene", {"photo": "x", "where": "x" * 201}, 422),
    ("GET", "/api/drawing/other", None, 422)])
def test_what_makes_no_sense_is_refused(live, method, path, body, status):
    answer = live(method, path, body)
    assert answer[0] == status and answer[1]["error"]


def test_own_photo_is_kept_until_somebody_uses_it(live):
    live.ok("POST", "/api/pictures/of/shoe/own", {"image": photo()})
    [one] = tries(live)["tries"]
    assert one["made"] == "own" and (tries(live)["show"], tries(live)["chosen"]) == (None, False)
    status, answer = live("POST", "/api/pictures/of/shoe/own", {"image": "data:image/jpeg;base64,aGVsbG8="})
    assert (status, answer) == (422, {"error": "Choose a JPEG, PNG or WebP picture."})


def test_without_the_parts_drawing_answers_with_the_reason(start, monkeypatch):
    monkeypatch.setattr("socio_sim.pictures.parts.graphics_card", lambda: None)
    monkeypatch.setattr("socio_sim.pictures.parts.platform.system", lambda: "Windows")
    live = start()
    status, answer = live("POST", "/api/pictures/of/shoe/draw", SHOE.model_dump())
    assert status == 409 and "NVIDIA" in answer["error"]
    for what, size in (("pictures", 7e9), ("scenes", 4e9)):
        state = live.ok("GET", f"/api/drawing/{what}")
        assert state["status"] == "none" and "NVIDIA" in state["why_not"] and state["download_bytes"] > size
        assert "NVIDIA" in live.ok("POST", f"/api/drawing/{what}")["error"]     # nothing was downloaded
        live.ok("POST", f"/api/drawing/{what}/stop")
        assert live.ok("DELETE", f"/api/drawing/{what}")["status"] == "none"


def test_a_scene_needs_a_photo_of_this_product(live):
    live.ok("POST", "/api/pictures/of/shoe/draw", SHOE.model_dump())
    [picture] = drawn(live)["tries"]
    status, answer = live("POST", "/api/pictures/of/shoe/scene", {"photo": picture["id"], "where": "on a rock"})
    assert (status, answer) == (422, {"error": "Choose a photo of your own first."})
    own = live.ok("POST", "/api/pictures/of/shoe/own", {"image": photo()})["id"]
    live.ok("POST", "/api/pictures/of/shoe/scene", {"photo": own, "where": "on a rock"})
    now = drawn(live)
    assert [t["made"] for t in now["tries"]] == ["drawn", "own", "scene"] and now["show"] is None


def test_a_scene_without_its_parts_says_what_is_missing(start, tmp_path, monkeypatch):
    monkeypatch.setattr("socio_sim.pictures.parts.graphics_card", lambda: ("GeForce RTX 3070", 8192))
    monkeypatch.setattr("socio_sim.pictures.parts.platform.system", lambda: "Windows")
    live = start(painter=Painter(), scenes=Installer(tmp_path / "parts", load_parts(photos=True)))
    own = live.ok("POST", "/api/pictures/of/shoe/own", {"image": photo()})["id"]
    status, answer = live("POST", "/api/pictures/of/shoe/scene", {"photo": own, "where": "on a rock"})
    assert status == 409 and "Set up scenes in Preferences" in answer["error"]


def test_a_finished_run_draws_what_has_no_picture_yet(live):
    file = FILE | {"rivals": [{"name": "Vaka", "budget_minor": 100, "sells": "a blue shoe"}]}
    run = live.run(file)
    [yours, rival] = run["report"]["feed"]["cards"]
    for card in (yours, rival):
        [one] = drawn(live, card["picture"], card["asked"])["tries"]
        assert one["made"] == "drawn" and one["fine"]
    assert [p.split(".")[0] for p, _ in live.painter.drawn] == ["Shoe", "a blue shoe"]
    live.run(run["plan"])                                                   # the same plan again: nothing to do
    time.sleep(.1)
    assert len(live.painter.drawn) == 2


def test_a_run_ends_the_drawing_and_starts_at_once(live):
    live.painter.go.clear()
    live.ok("POST", "/api/pictures/of/shoe/draw", SHOE.model_dump())
    live.painter.begun.wait(10)
    began = time.monotonic()
    job = live.ok("POST", f"/api/plans/{live.plan(FILE)['id']}/run")
    assert time.monotonic() - began < 1
    while not live.painter.stopped:
        assert time.monotonic() - began < 2
        time.sleep(.01)
    live.painter.go.set()
    assert live.finish(job)["status"] == "done" and live.painter.stopped == 1
    assert len(drawn(live)["tries"]) == 1


def test_a_failed_run_draws_nothing(live, monkeypatch):
    monkeypatch.setattr("socio_sim.api.jobs.build_report", lambda *a: 1 / 0)
    job = live.finish(live.ok("POST", f"/api/plans/{live.plan(FILE)['id']}/run"))
    assert job["status"] == "error" and not live.painter.drawn


def test_how_many_are_saved_and_delete_them(live):
    assert live.ok("GET", "/api/pictures") == {"count": 0, "bytes": 0}
    live.ok("POST", "/api/pictures/of/shoe/own", {"image": photo()})
    saved = live.ok("GET", "/api/pictures")
    assert saved["count"] == 1 and saved["bytes"] > 20
    assert live.ok("DELETE", "/api/pictures") == {"count": 0, "bytes": 0}
    assert tries(live) | {"error": None} == {
        "tries": [], "show": None, "chosen": False, "drawing": None, "waiting": False, "error": None}


def test_delete_everything_deletes_pictures_and_keeps_the_parts(live, tmp_path):
    (tmp_path / "parts").mkdir()
    (tmp_path / "parts" / "model").write_text("large")
    own = live.ok("POST", "/api/pictures/of/shoe/own", {"image": photo()})["id"]
    data = base64.b64decode(live.ok("GET", f"/api/pictures/{own}")["image"].partition(",")[2])
    assert data in live.store.path.read_bytes()
    live.ok("POST", "/api/clear", {"confirm": "delete everything"})
    assert live.ok("GET", "/api/pictures")["count"] == 0 and data not in live.store.path.read_bytes()
    assert (tmp_path / "parts" / "model").read_text() == "large"


def test_the_backup_has_the_pictures(live, tmp_path):
    shown = live.ok("POST", "/api/pictures/of/shoe/own", {"image": photo()})["id"]
    live.ok("PUT", "/api/pictures/of/shoe", {"show": shown})
    (tmp_path / "copy.db").write_bytes(live.raw("GET", "/api/backup", headers={})[1])
    copy = RunStore(tmp_path / "copy.db")
    assert copy.chosen_picture("shoe") == (True, shown) and copy.picture(shown) == live.store.picture(shown)


def test_every_picture_route_needs_the_operators_token(start):
    live = start(painter=Painter(), token="s3cret", expose_token=False)
    routes = [("GET", "/api/pictures/of/shoe?asked="), ("POST", "/api/pictures/of/shoe/draw"),
              ("POST", "/api/pictures/of/shoe/own"), ("PUT", "/api/pictures/of/shoe"), ("GET", "/api/pictures/x"),
              ("POST", "/api/pictures/of/shoe/scene"), ("GET", "/api/pictures"), ("DELETE", "/api/pictures"),
              ("GET", "/api/drawing/pictures"), ("POST", "/api/drawing/pictures"), ("DELETE", "/api/drawing/scenes"),
              ("POST", "/api/drawing/scenes/stop")]
    for method, path in routes:
        assert live(method, path)[0] == 403, (method, path)
        assert live(method, path, headers=JSON | {"X-SocioSim-Token": "s3cret"})[0] != 403, (method, path)


def test_nothing_is_drawn_after_closing(live):
    live.painter.go.clear()
    live.ok("POST", "/api/pictures/of/shoe/draw", SHOE.model_dump())
    live.painter.begun.wait(10)
    live.server.stop()
    assert live.painter.stopped == 1 and live.store.pictures_saved() == (0, 0)
