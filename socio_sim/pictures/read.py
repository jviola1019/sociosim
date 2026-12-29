"""Read the lettering in a picture, so that nonsense words are not shown on a product.

Finds what a customer would read, not everything: very small lettering and the shape
of a known brand get through. How often is in docs/superpowers/specs/evidence/2026-12-26-pictures."""

from __future__ import annotations

import unicodedata
from pathlib import Path
from typing import NamedTuple

import numpy as np
from PIL import Image
from scipy import ndimage

MIN_LETTERS = 3
MIN_SCORE = 0.6


class Seen(NamedTuple):
    text: str
    score: float        # from 0 to 1


class Reader:
    def __init__(self, parts: Path):
        import onnxruntime      # only installed where SocioSim can draw

        options = onnxruntime.SessionOptions()
        options.intra_op_num_threads = 4
        self._find, self._read = (
            onnxruntime.InferenceSession(str(Path(parts) / "reader" / f"PP-OCRv6_{name}_small.onnx"), options,
                                         providers=["CPUExecutionProvider"]) for name in ("det", "rec"))
        signs = self._read.get_modelmeta().custom_metadata_map["character"].splitlines()
        self._signs = ["", *signs, " "]

    def __call__(self, image: Image.Image) -> list[Seen]:
        image, found = image.convert("RGB"), []
        grow = max(1, 736 / min(image.size))
        size = [round(n * grow / 32) * 32 for n in image.size]
        likely = _ask(self._find, image.resize(size))[0]
        sx, sy = image.width / size[0], image.height / size[1]
        places, _ = ndimage.label(likely > .3)
        for i, (ys, xs) in enumerate(ndimage.find_objects(places), 1):
            h, w = ys.stop - ys.start, xs.stop - xs.start
            if min(h, w) < 3 or likely[ys, xs][places[ys, xs] == i].mean() < .5:
                continue
            edge = w * h * 1.6 / (2 * (w + h))      # the model marks only the core of the letters
            box = image.crop((max(0, (xs.start - edge) * sx), max(0, (ys.start - edge) * sy),
                              min(image.width, (xs.stop + edge) * sx),
                              min(image.height, (ys.stop + edge) * sy)))
            # Lettering along a bottle runs up or down it.
            ways = [box.rotate(a, expand=True) for a in (90, -90)] if box.height > 1.5 * box.width else [box]
            best = max(map(self._line, ways), key=lambda s: s.score)
            if best.text:
                found.append(best)
        return found

    def _line(self, box: Image.Image) -> Seen:
        chance = _ask(self._read, box.resize((max(48, round(48 * box.width / box.height)), 48)))
        best = chance.argmax(1)
        keep = (best > 0) & np.r_[True, best[1:] != best[:-1]]
        return Seen("".join(self._signs[j] for j in best[keep]),
                    round(float(chance.max(1)[keep].mean()), 2) if keep.any() else 0.0)


def _ask(session, image: Image.Image) -> np.ndarray:
    x = (np.asarray(image, np.float32)[:, :, ::-1] / 127.5 - 1).transpose(2, 0, 1)[None]
    return session.run(None, {session.get_inputs()[0].name: x})[0][0]


def judge(seen: list[Seen], words: str | None) -> tuple[bool, str]:
    """Is the picture fine to use, and which lettering was found?"""
    texts = [s.text for s in seen if s.score >= MIN_SCORE]
    wanted = sorted(filter(None, map(_signs_only, (words or "").split())), key=len, reverse=True)
    if not wanted:
        texts = [t for t in texts if _letters(t) >= MIN_LETTERS]
        return not texts, ", ".join(texts)
    everything = "".join(map(_signs_only, texts))
    fine = all(word in everything for word in wanted)
    for text in map(_signs_only, texts):
        for word in wanted:
            text = text.replace(word, " ")
        fine = fine and _letters(text) < MIN_LETTERS
    return fine, ", ".join(texts)


def judge_scene(photo: list[Seen], scene: list[Seen]) -> tuple[bool, str]:
    """Is the lettering of the photo in the scene, and no other? Otherwise: what differs."""
    on_photo, in_scene = ([s for s in seen if s.score >= MIN_SCORE and _letters(s.text) >= MIN_LETTERS]
                          for seen in (photo, scene))
    fine, _ = judge(scene, " ".join(s.text for s in on_photo))
    said = [", ".join(s.text for s in seen) or "nothing" for seen in (on_photo, in_scene)]
    return fine, "" if fine else f"{said[0]} on your photo, {said[1]} in the scene"


def _signs_only(text: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKC", text).casefold() if c.isalnum())


def _letters(text: str) -> int:
    return sum(c.isalpha() for c in text)
