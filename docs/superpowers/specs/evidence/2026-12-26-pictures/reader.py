"""Read lettering in pictures without OpenCV: find boxes, then read each one.

python reader.py MODELS PICTURES...
MODELS holds PP-OCRv6_det_small.onnx and PP-OCRv6_rec_small.onnx.
"""

import sys
import time
from pathlib import Path

import numpy as np
import onnxruntime as ort
from PIL import Image
from scipy import ndimage


def load(folder):
    options = ort.SessionOptions()
    options.intra_op_num_threads = 4
    find, read = (ort.InferenceSession(str(Path(folder) / f"PP-OCRv6_{name}_small.onnx"), options,
                                       providers=["CPUExecutionProvider"]) for name in ("det", "rec"))
    signs = ["", *read.get_modelmeta().custom_metadata_map["character"].splitlines(), " "]
    return find, read, signs


def ask(session, image):
    x = (np.asarray(image, np.float32)[:, :, ::-1] / 127.5 - 1).transpose(2, 0, 1)[None]
    return session.run(None, {session.get_inputs()[0].name: x})[0][0]


def letters(image, find, read, signs):
    """[(what it reads, score from 0 to 1)]"""
    image, found = image.convert("RGB"), []
    grow = max(1, 736 / min(image.size))
    size = [round(n * grow / 32) * 32 for n in image.size]
    likely = ask(find, image.resize(size))[0]
    sx, sy = image.width / size[0], image.height / size[1]
    places, _ = ndimage.label(likely > .3)
    for i, (ys, xs) in enumerate(ndimage.find_objects(places), 1):
        h, w = ys.stop - ys.start, xs.stop - xs.start
        if min(h, w) < 3 or likely[ys, xs][places[ys, xs] == i].mean() < .5:
            continue
        edge = w * h * 1.6 / (2 * (w + h))          # the model marks only the core of the letters
        box = image.crop((max(0, (xs.start - edge) * sx), max(0, (ys.start - edge) * sy),
                          min(image.width, (xs.stop + edge) * sx), min(image.height, (ys.stop + edge) * sy)))
        if box.height > 1.5 * box.width:
            box = box.rotate(90, expand=True)
        chance = ask(read, box.resize((max(48, round(48 * box.width / box.height)), 48)))
        best = chance.argmax(1)
        keep = (best > 0) & np.r_[True, best[1:] != best[:-1]]
        if keep.any():
            found.append(("".join(signs[j] for j in best[keep]), round(float(chance.max(1)[keep].mean()), 2)))
    return found


if __name__ == "__main__":
    models = load(sys.argv[1])
    for file in sorted(f for folder in sys.argv[2:] for f in Path(folder).glob("*.png")):
        started = time.time()
        seen = letters(Image.open(file), *models)
        stop = [t for t, score in seen if score >= .6 and sum(c.isalpha() for c in t) >= 3]
        print(f"{file.stem:16} {time.time() - started:.2f} s  lettering: {stop or 'none'}")
