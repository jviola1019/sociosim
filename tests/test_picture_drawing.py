"""Ask for a picture, draw it, and read its lettering back. Without a graphics card
and without the models: a small script stands in for the drawing program."""

import ast
import json
import os
import sys
import tempfile
import time
from pathlib import Path

import pytest
from PIL import Image, ImageDraw, ImageFont

from socio_sim.pictures import draw
from socio_sim.pictures.ask import Ask, fingerprint, prompt, scene_prompt
from socio_sim.pictures.draw import CannotDraw, LocalDrawer, Stopped
from socio_sim.pictures.parts import load_parts
from socio_sim.pictures.read import Reader, Seen, judge, judge_scene

SOURCE = Path(__file__).parents[1] / "socio_sim"
SHEETS = Path(__file__).parents[1] / "docs/superpowers/specs/evidence/2026-12-26-pictures"


# -- asking ------------------------------------------------------------------
def test_commands_in_a_name_reach_the_program_as_plain_words():
    text = prompt(Ask(kind="ship", name='<lora:x:1> (shoe:2) "a" \\ [b] {c}\x00\n（d）'))
    assert not set('<>()[]{}\\"\x00\n（）') & set(text)
    assert "shoe" in text and "  " not in text


def test_every_kind_has_its_own_wording():
    bike = prompt(Ask(kind="ship", name="Racer", looks="a red bicycle"))
    assert bike.startswith("a red bicycle. ") and "unprinted" in bike and "Racer" not in bike
    assert prompt(Ask(kind="ship", name="Racer")).startswith("Racer. ")
    assert "a box of vegetables" in prompt(Ask(kind="subscription", name="x", looks="a box of vegetables"))
    assert "nobody in view" in prompt(Ask(kind="service", name="Bike repair"))


def test_words_on_the_product_are_asked_for_in_quotes():
    text = prompt(Ask(kind="ship", name="Coffee", looks="a paper bag", words='Harbor "Roast"'))
    assert 'with the words "Harbor Roast" printed on it' in text
    assert '""' not in prompt(Ask(kind="ship", name="Coffee", words="  ()  "))


def test_one_picture_for_the_same_request():
    ask = Ask(kind="ship", name="Racer", looks="a red bicycle")
    assert fingerprint(ask) == fingerprint(Ask(kind="ship", name="Renamed", looks=" a  red bicycle "))
    assert len(fingerprint(ask)) == 16 and int(fingerprint(ask), 16)
    others = [Ask(kind="service", name="Racer", looks="a red bicycle"), Ask(kind="ship", name="a blue bicycle"),
              Ask(kind="ship", name="Racer", looks="a red bicycle", words="Racer")]
    assert len({fingerprint(a) for a in [ask, *others]}) == 4


# -- drawing -----------------------------------------------------------------
@pytest.fixture
def fake_program(tmp_path, monkeypatch):
    """A drawer that starts a Python script in place of the drawing program."""
    scratch = tmp_path / "temporary"
    scratch.mkdir()
    monkeypatch.setattr(tempfile, "tempdir", str(scratch))

    def drawer(script):
        file = tmp_path / "program.py"
        file.write_text("import sys, time, json\n"
                        "def say(text): sys.stdout.write(text); sys.stdout.flush()\n" + script, encoding="utf-8")
        made = LocalDrawer(tmp_path / "parts")
        made.program = [sys.executable, str(file)]
        return made
    drawer.scratch = scratch
    return drawer


def never():
    return False


def test_the_picture_comes_back_and_nothing_stays_behind(fake_program, tmp_path):
    draw_it = fake_program(
        "from PIL import Image\n"
        f"json.dump(sys.argv[1:], open({str(tmp_path / 'asked.json')!r}, 'w'))\n"
        "Image.new('RGB', (896, 1120), 'red').save(sys.argv[sys.argv.index('-o') + 1])")
    image = draw_it("a red bicycle; & calc.exe", 7, never, lambda part: None)
    assert image.size == (896, 1120) and image.getpixel((5, 5)) == (255, 0, 0)
    asked = json.loads((tmp_path / "asked.json").read_text())
    assert asked[asked.index("-p") + 1] == "a red bicycle; & calc.exe"
    assert asked[asked.index("--seed") + 1] == "7"
    parts = {p.to for p in load_parts()}
    for option in ("--diffusion-model", "--vae", "--llm"):
        assert Path(asked[asked.index(option) + 1]).name in parts
    assert not list(fake_program.scratch.iterdir())


def test_the_photo_reaches_the_program_and_its_folder_is_removed(fake_program, tmp_path):
    draw_it = fake_program(
        "from PIL import Image\n"
        f"json.dump(sys.argv[1:], open({str(tmp_path / 'asked.json')!r}, 'w'))\n"
        "say('\\r | 2/4 -   1.56s/it')\ntime.sleep(.8)\n"
        "Image.open(sys.argv[sys.argv.index('-r') + 1]).rotate(180).save('out.png')")
    photo, steps = Image.new("RGB", (400, 500), "blue"), []
    image = draw_it(scene_prompt('at "home"'), 3, never, steps.append, photo)
    assert image.size == (400, 500) and image.getpixel((5, 5)) == (0, 0, 255) and steps == [.5]
    asked = json.loads((tmp_path / "asked.json").read_text())
    assert asked[asked.index("--steps") + 1] == "4" and asked[asked.index("--cfg-scale") + 1] == "1.0"
    parts = {p.to for p in (*load_parts(), *load_parts(photos=True))}
    for option in ("--diffusion-model", "--vae", "--llm"):
        assert Path(asked[asked.index(option) + 1]).name in parts
    assert not list(fake_program.scratch.iterdir())


def test_progress_follows_the_steps(fake_program):
    draw_it = fake_program(
        "say('\\r  |##   | 8/37 - 142.98MB/s\\x1b[K')\n"      # loading, not drawing
        "for n in range(1, 9): say(f'\\r  |==>  | {n}/8 -   1.56s/it - ETA 00:27\\x1b[K'); time.sleep(.02)\n"
        "from PIL import Image\nImage.new('RGB', (8, 8)).save('out.png')")
    seen = []
    draw_it("x", 1, never, seen.append)
    assert seen == sorted(seen) and seen[-1] == 1 and all(n * 8 == int(n * 8) for n in seen)


def test_stopping_ends_the_program_and_leaves_no_file(fake_program, tmp_path):
    alive = tmp_path / "alive"
    draw_it = fake_program(
        "say('\\r | 3/8 -   1.56s/it')\nopen('half.png', 'w').write('x')\n"
        f"while True: open({str(alive)!r}, 'w').write(str(time.time())); time.sleep(.05)")
    steps, started = [], time.monotonic()
    with pytest.raises(Stopped):
        draw_it("x", 1, lambda: bool(steps), steps.append)
    assert steps == [3 / 8] and time.monotonic() - started < 8
    last = alive.read_text()
    time.sleep(.3)
    assert alive.read_text() == last, "the program is still running"
    assert not list(fake_program.scratch.iterdir())


@pytest.mark.parametrize("says", ["cudaMalloc failed: out of memory", "failed to allocate CUDA0 buffer of size 5"])
def test_too_little_memory_is_said_in_plain_words(fake_program, says):
    draw_it = fake_program(f"say('E ' * 40000 + {says!r}); sys.exit(1)")
    with pytest.raises(CannotDraw, match="Close other programs that use the graphics card and try again"):
        draw_it("x", 1, never, lambda part: None)


@pytest.mark.parametrize("script", [
    "say('some other problem'); sys.exit(3)", "pass", "open('out.png', 'w').write('not a picture')"])
def test_any_other_failure_is_said_too(fake_program, script):
    with pytest.raises(CannotDraw) as why:
        fake_program(script)("x", 1, never, lambda part: None)
    assert "other problem" not in str(why.value) and "try again" in str(why.value).lower()


def test_a_missing_program_and_one_that_hangs(fake_program, tmp_path, monkeypatch):
    with pytest.raises(CannotDraw):
        LocalDrawer(tmp_path / "nothing")("x", 1, never, lambda part: None)
    monkeypatch.setattr(draw, "LONGEST_S", .6)
    with pytest.raises(CannotDraw, match="too long"):
        fake_program("time.sleep(60)")("x", 1, never, lambda part: None)


# -- reading -----------------------------------------------------------------
@pytest.mark.parametrize("seen, words, fine, found", [
    ([], None, True, ""), ([Seen("VAN", .67)], None, False, "VAN"), ([Seen("VA", .9)], None, True, ""),
    ([Seen("CRAL", .42)], None, True, ""), ([Seen("111222", .99)], None, True, ""),
    ([Seen("Harbor", 1.), Seen("Roast", 1.)], "Harbor Roast", True, "Harbor, Roast"),
    ([Seen("HARBOR-ROAST", 1.)], "Harbor Roast!", True, "HARBOR-ROAST"),
    ([Seen("Harbor", 1.)], "Harbor Roast", False, "Harbor"),
    ([], "Harbor Roast", False, ""),
    ([Seen("No", .9), Seen("5", .9)], "No 5", True, "No, 5"),
    ([Seen("CAFÉ", 1.)], "Café", True, "CAFÉ"),
    ([Seen("GREEN CRATE", 1.), Seen("ORGANC", .8)], "Green Crate", False, "GREEN CRATE, ORGANC")])
def test_judge(seen, words, fine, found):
    assert judge(seen, words) == (fine, found)


@pytest.mark.parametrize("photo, scene, fine, differs", [
    ([], [], True, ""), ([Seen("ACME", .9)], [Seen("Acme", .8)], True, ""),
    ([Seen("ACME CO", .9), Seen("5", .9)], [Seen("co", .9), Seen("ACME!", .8)], True, ""),
    ([Seen("ACME", .9)], [], False, "ACME on your photo, nothing in the scene"),
    ([Seen("blur", .3)], [Seen("VAKA", .9)], False, "nothing on your photo, VAKA in the scene")])
def test_judge_scene(photo, scene, fine, differs):
    assert judge_scene(photo, scene) == (fine, differs)


def test_reader_on_the_real_models():
    parts = Path(os.environ.get("SOCIOSIM_TEST_PARTS", Path.home() / "SocioSim" / "parts"))
    if not (parts / "reader").is_dir():
        pytest.skip("the drawing parts are not on this computer")
    reader = Reader(parts)
    sheet = Image.open(SHEETS / "asked-words.jpg", formats=("JPEG",))
    text = " ".join(s.text for s in reader(sheet) if s.score >= .6).upper()
    assert "HARBOR" in text and "ROAST" in text and "GREEN CRATE" in text
    assert judge(reader(Image.new("RGB", (896, 1120), "white")), None) == (True, "")
    for turned in (0, 90, -90):         # along the product, up a bottle, down a bottle
        label = Image.new("RGB", (700, 160), "white")
        ImageDraw.Draw(label).text((40, 20), "Casa Verde", "black", ImageFont.load_default(100))
        page = Image.new("RGB", (896, 1120), "gray")
        page.paste(label.rotate(turned, expand=True), (90, 90))
        assert judge(reader(page), "Casa Verde") == (True, "Casa Verde"), turned


# -- why CVE-2026-137940 of Pillow can't be reached (.github/workflows/ci.yml) -----
def test_pillow_opens_three_formats_and_never_uses_imagemath():
    opened = 0
    for file in SOURCE.rglob("*.py"):
        text = file.read_text(encoding="utf-8")
        assert "ImageMath" not in text, file
        for call in ast.walk(ast.parse(text)):
            if isinstance(call, ast.Call) and ast.unparse(call.func).endswith("Image.open"):
                opened += 1
                given = [k.value for k in call.keywords if k.arg == "formats"]
                assert given and set(ast.literal_eval(given[0])) <= {"JPEG", "PNG", "WEBP"}, file
    assert opened
