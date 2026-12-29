"""Draw the photos that come with SocioSim: those of the posts and of the example plans.

python scripts/draw_photos.py PARTS OUT

Requests and seeds are in socio_sim/data/post_words.json. Draws what is not in OUT yet, says which
lettering was read, and writes WebP files. Look at each one at full size before it is copied to
socio_sim/web/static/photos: a photo with lettering, a face or a mistake gets another seed.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from socio_sim.pictures.draw import LocalDrawer
from socio_sim.pictures.read import Reader, judge

WORDS = Path(__file__).parents[1] / "socio_sim" / "data" / "post_words.json"


def main(parts: str, out: str) -> None:
    folder = Path(out)
    folder.mkdir(parents=True, exist_ok=True)
    drawer, reader = LocalDrawer(Path(parts)), Reader(Path(parts))
    data = json.loads(WORDS.read_text(encoding="utf-8"))
    for photo in [p for t in data["topics"].values() for p in t["photos"]] + data["starters"]:
        prompt, seed = photo["asked"]["prompt"], photo["asked"]["seed"]
        file = folder / f"{Path(photo['file']).stem}-{seed}.webp"
        if file.exists():
            continue
        image = drawer(prompt, seed, lambda: False, lambda part: None)
        image.save(file, quality=75, method=6)
        fine, letters = judge(reader(image), None)
        print(f"{file.name:26} {file.stat().st_size // 1000:4} kB  lettering: {letters or 'none'}", flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:])
