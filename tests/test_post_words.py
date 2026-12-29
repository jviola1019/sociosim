"""The words and photos of simulated posts. All of them come with SocioSim."""

import fnmatch
import json
import re
import tomllib
import urllib.request
from pathlib import Path

import pytest
from PIL import Image

from socio_sim.content.generate import TOPICS

ROOT = Path(__file__).parents[1]
PHOTOS = ROOT / "socio_sim" / "web" / "static" / "photos"
DATA = json.loads((ROOT / "socio_sim" / "data" / "post_words.json").read_text(encoding="utf-8"))
#: Words that start with a capital inside a sentence. Anything else could be a name.
CAPITALS = {"I", "Monday", "Tuesday", "Friday", "May", "June", "Sunday", "Sundays", "TV"}


def photos():
    return [p for t in DATA["topics"].values() for p in t["photos"]] + DATA["starters"]


def lines():
    return [line for t in DATA["topics"].values()
            for line in (*t["for"], *t["against"], *(p["words"] for p in t["photos"]))]


def test_every_topic_has_enough_to_say():
    assert tuple(DATA["topics"]) == TOPICS
    for topic, t in DATA["topics"].items():
        assert (len(t["for"]), len(t["against"]), len(t["photos"])) == (10, 10, 6), topic
    assert len({line.casefold() for line in lines()}) == len(lines()) == 8 * 26


@pytest.mark.parametrize("line", lines())
def test_lines_are_short_and_name_nobody(line):
    assert 5 <= len(line) <= 90 and line == line.strip() and line[-1] in ".!?"
    assert not re.search(r"[@#$€£]|https?:|\d", line)
    inside = [w for sentence in re.split(r"(?<=[.!?:]) ", line) for w in re.findall(r"[\w']+", sentence)[1:]]
    assert {w for w in inside if w[0].isupper()} <= CAPITALS


def test_every_photo_is_there_and_described():
    for p in photos():
        with Image.open(PHOTOS / p["file"], formats=("WEBP",)) as image:
            image.load()
            assert image.size == (896, 1120), p["file"]
            assert not image.getexif() and "icc_profile" not in image.info, p["file"]
        assert 10 <= len(p["alt"]) <= 120 and p["alt"][0].isupper() and p["asked"]["prompt"] and p["asked"]["seed"]
    assert sum(f.stat().st_size for f in PHOTOS.iterdir()) < 5_000_000


def test_no_photo_is_left_over():
    assert sorted(f.name for f in PHOTOS.iterdir()) == sorted(p["file"] for p in photos())


def test_photos_are_served_and_packaged(live):
    address = f"http://127.0.0.1:{live.server.port}/static/photos/{photos()[0]['file']}"
    with urllib.request.urlopen(address) as answer:
        assert answer.headers["Content-Type"] == "image/webp" and answer.read(12)[8:] == b"WEBP"
    packaged = tomllib.loads((ROOT / "pyproject.toml").read_text())["tool"]["setuptools"]["package-data"]
    assert any(fnmatch.fnmatch("static/photos/x.webp", p) for p in packaged["socio_sim.web"])
