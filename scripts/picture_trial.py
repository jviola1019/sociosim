"""Draw a fixed list of products and services, so that a person can count what is wrong.

python scripts/picture_trial.py PARTS OUT adjust|count
python scripts/picture_trial.py PARTS OUT scenes PHOTOS

PARTS is the folder with the drawing parts. OUT gets every picture, results.json and contact
sheets; pictures that are already there are not drawn again. `adjust` holds requests for trying
the wording of socio_sim/pictures/ask.py. `count` holds the 50 that are drawn only after the
wording is final. `scenes` puts each photo of the folder PHOTOS, named as in SCENES, in two places.
What was counted: trial.md and own-photos.md in docs/superpowers/specs/evidence/2026-12-26-pictures/
"""

from __future__ import annotations

import base64
import io
import json
import sys
import time
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from socio_sim.pictures.album import _as_webp, _upright
from socio_sim.pictures.ask import Ask, prompt, scene_prompt
from socio_sim.pictures.draw import LocalDrawer
from socio_sim.pictures.read import Reader, judge, judge_scene

# kind, name, looks, words
ADJUST = [
    ("ship", "City backpack", "a dark green canvas backpack with leather straps", None),
    ("ship", "Wireless earbuds", "white wireless earbuds in an open charging case", None),
    ("ship", "Cast iron skillet", None, None),
    ("ship", "Winter parka", "a mustard yellow winter parka with a hood", None),
    ("ship", "Board game", "a wooden board game with colored pieces on a table", None),
    ("ship", "Vitamin C serum", "a small amber glass bottle with a dropper", None),
    ("ship", "Basketball", None, None),
    ("ship", "Baby stroller", "a light gray baby stroller", None),
    ("ship", "Olive oil", "a tall dark glass bottle of olive oil", "Casa Verde"),
    ("ship", "Skateboard", "a skateboard with a turquoise deck", None),
    ("subscription", "Snack box", "nuts, dried fruit and crackers in a small cardboard box", None),
    ("subscription", "Flower delivery", "a bunch of tulips wrapped in brown paper", None),
    ("subscription", "Razor refills", None, None),
    ("subscription", "Tea club", "four tins of loose tea", "Leaf Letter"),
    ("service", "House cleaning", None, None),
    ("service", "Dog grooming", "a dog grooming salon with a tub and towels", None),
    ("service", "Yoga classes", "a bright yoga studio with rolled mats", None),
    ("service", "Barber shop", "a barber shop with two leather chairs", "Oak Barbers"),
    ("service", "Car repair", None, None),
    ("service", "Piano lessons", "a living room with an upright piano", None),
]
COUNT = [
    ("ship", "Office chair", "a black mesh office chair with armrests", None),
    ("ship", "Rain boots", "red rubber rain boots", None),
    ("ship", "Electric kettle", "a matte white electric kettle with a wooden handle", None),
    ("ship", "Acoustic guitar", None, None),
    ("ship", "Desk lamp", "a brass desk lamp with a round shade", None),
    ("ship", "Sunglasses", "tortoiseshell sunglasses with green lenses", None),
    ("ship", "Tennis racket", None, None),
    ("ship", "Linen shirt", "a light blue linen shirt on a hanger", None),
    ("ship", "Smart watch", "a round smart watch with a dark gray band", None),
    ("ship", "Garden shears", "garden shears with orange handles", None),
    ("ship", "Wool blanket", "a folded cream wool blanket with a brown stripe", None),
    ("ship", "Chef's knife", None, None),
    ("ship", "Camping tent", "an orange two-person tent on grass", None),
    ("ship", "Perfume", "a square clear glass perfume bottle with a gold cap", None),
    ("ship", "Toy train", "a wooden toy train in red and blue", None),
    ("ship", "Laptop stand", "an aluminum laptop stand", None),
    ("ship", "Leather wallet", None, None),
    ("ship", "Cat tree", "a beige cat tree with two platforms", None),
    ("ship", "Espresso machine", "a stainless steel espresso machine", None),
    ("ship", "Suitcase", "a navy blue hard-shell suitcase with four wheels", None),
    ("ship", "Honey", "a glass jar of golden honey with a paper label", "Maple Hill"),
    ("ship", "Scented candle", "a candle in a white ceramic jar", "Quiet Night"),
    ("ship", "Craft beer", "a brown beer bottle with a cream label", "North Pier"),
    ("ship", "Tote bag", "a natural cotton tote bag", "Book Club"),
    ("ship", "Dog food", "a large paper bag of dry dog food", "Happy Tail"),
    ("subscription", "Meal kit", "fresh ingredients for a pasta dinner in a cardboard box", None),
    ("subscription", "Coffee every month", "a plain bag of coffee beans and a white cup", None),
    ("subscription", "Sock club", "three pairs of patterned socks", None),
    ("subscription", "Contact lenses", None, None),
    ("subscription", "Pet treat box", "dog treats and a rope toy in a box", None),
    ("subscription", "Wine club", "two bottles of red wine in a wooden crate", None),
    ("subscription", "Craft kit for children", "colored paper, scissors, glue and paint in a box", None),
    ("subscription", "Fruit delivery", "apples, oranges and pears in a crate", None),
    ("subscription", "Bread subscription", "a round sourdough loaf in a paper bag", "Daily Loaf"),
    ("subscription", "Skin care box", "three small white bottles in a gift box", "Clear Day"),
    ("service", "Lawn care", "a freshly mown lawn with a red lawn mower", None),
    ("service", "Dental checkup", None, None),
    ("service", "Moving help", "stacked moving boxes next to an open truck", None),
    ("service", "Haircuts for children", "a small colorful salon chair in front of a mirror", None),
    ("service", "Accounting", "a tidy desk with a calculator and folders", None),
    ("service", "Swimming lessons", "an indoor pool with lane ropes", None),
    ("service", "Window cleaning", None, None),
    ("service", "Wedding photography", "a camera on a table with white flowers", None),
    ("service", "Plumbing", "a wrench and copper pipes under a kitchen sink", None),
    ("service", "Personal training", "a small gym with dumbbells and a bench", None),
    ("service", "Pet sitting", "a cozy living room with a dog bed and a bowl", None),
    ("service", "Guitar lessons", None, None),
    ("service", "Flower shop", "a flower shop counter with bouquets", "Rose and Fern"),
    ("service", "Laundry service", "washing machines and folded towels", "Fresh Fold"),
    ("service", "Bakery catering", "a table with pastries and small cakes", "Sweet Corner"),
]
SCENES = {                                  # photo, two places
    "backpack": ("on a wooden bench at a train station", "against a rock on a mountain trail"),
    "black-shoe": ("on a stone step in front of a city building", "on a wooden shelf in a closet"),
    "box-camera": ("on a stack of old books by a window", "on a picnic blanket in a park"),
    "camera": ("on a cafe table next to a cup of coffee", "on a mossy stone in a forest"),
    "dropper-bottle": ("on a marble bathroom shelf next to a plant", "on a beach towel in the sun"),
    "headphones": ("on a desk next to a laptop", "hanging on a hook on a brick wall"),
    "perfume": ("on a dressing table in front of a mirror", "on black slate with rose petals"),
    "tracker": ("on a gym bench next to a towel", "on a running track at sunrise"),
    "whiskey": ("on a bar counter with warm light", "on a wooden barrel in a cellar"),
    "wooden-watch": ("on a leather notebook", "on driftwood at the beach"),
}


def scenes(parts: str, out: str, photos: str) -> None:
    folder = Path(out)
    folder.mkdir(parents=True, exist_ok=True)
    kept = folder / "results.json"
    results = json.loads(kept.read_text(encoding="utf-8")) if kept.exists() else {}
    drawer, reader, font = LocalDrawer(Path(parts)), Reader(Path(parts)), ImageFont.load_default(15)
    for name, places in SCENES.items():
        # As the studio keeps a photo somebody adds.
        added = base64.b64encode((Path(photos) / f"{name}.jpg").read_bytes()).decode()
        photo = Image.open(io.BytesIO(_as_webp(_upright(f"data:image/jpeg;base64,{added}"))), formats=("WEBP",)).convert("RGB")
        photo.save(folder / f"{name}.png")
        row = [photo]
        for n, where in enumerate(places, 1):
            file = folder / f"{name}-{n}.png"
            if file.name not in results:
                started = time.monotonic()
                image = drawer(scene_prompt(where), 1, lambda: False, lambda part: None, photo=photo)
                fine, differs = judge_scene(reader(photo), reader(image))
                image.save(file)
                results[file.name] = {"where": where, "fine": fine, "differs": differs,
                                      "seconds": round(time.monotonic() - started, 1)}
                kept.write_text(json.dumps(results, indent=1, ensure_ascii=False), encoding="utf-8")
                print(file.name, results[file.name], flush=True)
            with Image.open(file, formats=("PNG",)) as image:
                row.append(image.convert("RGB"))
        sheet = Image.new("RGB", (3 * 448, 560 + 24), "white")
        for i, (image, said) in enumerate(zip(row, ("the photo", *places), strict=True)):
            sheet.paste(image.resize((448, 560)), (i * 448, 24))
            ImageDraw.Draw(sheet).text((i * 448 + 4, 3), said, "black", font)
        sheet.save(folder / f"sheet-{name}.jpg", quality=85)


def main(parts: str, out: str, which: str, photos: str = "") -> None:
    if which == "scenes":
        return scenes(parts, out, photos)
    folder = Path(out)
    folder.mkdir(parents=True, exist_ok=True)
    kept = folder / "results.json"
    results = json.loads(kept.read_text(encoding="utf-8")) if kept.exists() else {}
    drawer, reader = LocalDrawer(Path(parts)), Reader(Path(parts))
    rows = {"adjust": ADJUST, "count": COUNT}[which]
    for n, (kind, name, looks, words) in enumerate(rows, 1):
        if str(n) in results:
            continue
        ask, tries = Ask(kind=kind, name=name, looks=looks, words=words), []
        for seed in (1, 2, 3):              # the seeds SocioSim itself uses
            started = time.monotonic()
            image = drawer(prompt(ask), seed, lambda: False, lambda part: None)
            fine, letters = judge(reader(image), words)
            tries.append({"file": f"{n:02}-{seed}.png", "fine": fine, "letters": letters,
                          "seconds": round(time.monotonic() - started, 1)})
            image.save(folder / tries[-1]["file"])
            if fine:
                break
        results[str(n)] = {"asked": prompt(ask), "name": name, "words": words, "tries": tries}
        kept.write_text(json.dumps(results, indent=1, ensure_ascii=False), encoding="utf-8")
        print(n, name, [(t["fine"], t["letters"], t["seconds"]) for t in tries], flush=True)
    sheets(folder, results)


def sheets(folder: Path, results: dict, across: int = 5, down: int = 2, w: int = 320, h: int = 400) -> None:
    """Ten pictures a sheet, the ones that would be shown; a gray one was refused by the reader."""
    rows, font = list(results.items()), ImageFont.load_default(15)
    for start in range(0, len(rows), across * down):
        sheet = Image.new("RGB", (across * w, down * (h + 24)), "white")
        for i, (n, row) in enumerate(rows[start:start + across * down]):
            last = row["tries"][-1]
            with Image.open(folder / last["file"], formats=("PNG",)) as image:
                small = image.convert("RGB").resize((w, h))
            x, y = i % across * w, i // across * (h + 24)
            sheet.paste(small if last["fine"] else small.convert("L"), (x, y + 24))
            ImageDraw.Draw(sheet).text((x + 4, y + 3), f"{n}  {row['name']}", "black", font)
        sheet.save(folder / f"sheet-{start // (across * down) + 1}.jpg", quality=82)


if __name__ == "__main__":
    main(*sys.argv[1:])
