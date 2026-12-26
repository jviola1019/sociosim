"""The pictures of each product and rival: which there are, which one is shown, and the line
of those still to be drawn.

One is drawn at a time, and never while a simulation runs: both need most of the computer.
A run that starts ends the drawing, and the same picture is begun again afterwards."""

from __future__ import annotations

import base64
import hashlib
import io
import json
import logging
import threading
from binascii import Error as NotBase64
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from functools import cache
from pathlib import Path
from typing import TYPE_CHECKING, Literal

import numpy as np
from PIL import Image, ImageOps
from pydantic import BaseModel

from socio_sim.pictures.ask import Ask, fingerprint, plain, prompt, scene_prompt
from socio_sim.pictures.draw import CannotDraw, Drawer, LocalDrawer, Stopped
from socio_sim.pictures.parts import Installer
from socio_sim.pictures.read import Reader, Seen, judge, judge_scene
from socio_sim.storage import RunStore

if TYPE_CHECKING:
    from socio_sim.scenario.feed import Card

SIZE = (896, 1120)
MOST_PIXELS = 40_000_000
PLAIN = 12                      # how much a plain background may vary along an edge, of 255
AUTOMATIC_TRIES = 3
PHOTOS = Path(__file__).parents[1] / "web" / "static" / "photos"
_WORDS = Path(__file__).parents[1] / "data" / "post_words.json"


class Try(BaseModel):
    id: str
    made: Literal["drawn", "own", "ours", "scene"]
    letters: str                # the lettering found on it; for a scene, what differs from the photo
    fine: bool
    earlier: bool               # drawn from an earlier description


class Tries(BaseModel):
    tries: list[Try]
    show: str | None            # None: the name set large
    chosen: bool                # by a person
    drawing: float | None       # how much is done, from 0 to 1
    waiting: bool
    error: str | None


@dataclass(eq=False)
class _Job:
    of: str
    asked: str                      # what it is made from; with `of`, this tells jobs apart
    prompt: str
    tries: int
    words: str | None = None        # to be printed on the product
    photo: str | None = None        # the picture a scene is drawn around
    done: float | None = None       # None: in the line


class Album:
    """Safe to share between threads. `scenes` has the parts for scenes around a photo.
    `busy` says whether a simulation runs."""

    def __init__(self, store: RunStore, installer: Installer, scenes: Installer, busy: Callable[[], bool],
                 drawer: Drawer | None = None, reader: Callable[[Image.Image], list[Seen]] | None = None):
        self.installer, self.scenes = installer, scenes
        self._store, self._busy = store, busy
        self._drawer, self._reader = drawer or LocalDrawer(installer.folder), reader
        self._change = threading.Condition()        # held for everything below
        self._line: list[_Job] = []
        self._now: _Job | None = None               # another one here ends the drawing
        self._errors: dict[str, str] = {}
        self._closed = False
        self._thread: threading.Thread | None = None
        self._pen = threading.Lock()                # held while the program may be running

    # -- what there is -----------------------------------------------------
    def tries(self, of: str, asked: str) -> Tries:
        """`asked` is the fingerprint of today's description."""
        with self._change:          # before the pictures: one that is done by now is then among them
            job = next((j for j in (self._now, *self._line) if j and j.of == of), None)
            drawing, error = job.done if job and job is self._now else None, self._errors.get(of)
        chosen, choice = self._store.chosen_picture(of)
        ours = [Try(id=Path(file).stem, made="ours", letters="", fine=True, earlier=False)
                for description, file in _ours().items() if description == asked or Path(file).stem == choice]
        kept = [Try(id=p["id"], made=p["made"], letters=p["letters"], fine=p["fine"],
                    earlier=p["made"] == "drawn" and p["asked"] != asked) for p in self._store.pictures(of)]
        # All others wait until somebody looked at them: 14 of 50 had lettering the reader missed.
        # docs/superpowers/specs/evidence/2026-12-26-pictures/trial.md
        return Tries(tries=ours + kept, show=choice if chosen else ours[0].id if ours else None, chosen=chosen,
                     drawing=drawing, waiting=job is not None and drawing is None, error=error)

    def image(self, picture: str) -> str | None:
        """As a data: address."""
        ours = next((file for file in _ours().values() if Path(file).stem == picture), None)
        data = (PHOTOS / ours).read_bytes() if ours else self._store.picture(picture)
        return data and f"data:image/webp;base64,{base64.b64encode(data).decode()}"

    def saved(self) -> tuple[int, int]:
        """How many pictures, and their size in bytes."""
        return self._store.pictures_saved()

    # -- a person's choice -------------------------------------------------
    def choose(self, of: str, picture: str | None) -> None:
        """None: the name set large. LookupError if it is not a picture of this product."""
        known = {p["id"] for p in self._store.pictures(of)} | {Path(file).stem for file in _ours().values()}
        if picture is not None and picture not in known:
            raise LookupError(picture)
        self._store.choose_picture(of, picture)

    def own(self, of: str, data_url: str) -> str:
        """Keep a person's photo. ValueError with a reason if it can't be used."""
        return self._store.save_picture(of, asked="", made="own", seed=0, letters="", fine=True,
                                        image=_as_webp(_upright(data_url)))

    # -- the line ----------------------------------------------------------
    def draw(self, of: str, ask: Ask) -> None:
        """One more try, before all that nobody asked for."""
        _need(self.installer, "pictures")
        self._first(_Job(of, fingerprint(ask), prompt(ask), 1, ask.words))

    def scene(self, of: str, photo: str, where: str) -> None:
        """Draw a person's own photo of this product in another place. LookupError if `photo` is something else."""
        if not any(p["id"] == photo and p["made"] == "own" for p in self._store.pictures(of)):
            raise LookupError(photo)
        _need(self.installer, "pictures")
        _need(self.scenes, "scenes")
        asked = hashlib.sha256(f"{photo} {plain(where)}".encode()).hexdigest()[:16]
        self._first(_Job(of, asked, scene_prompt(where), 1, photo=photo))

    def _first(self, job: _Job) -> None:
        with self._change:
            if not self._is_drawing(job):
                self._add(job, 0)

    def draw_missing(self, cards: Iterable[Card]) -> None:
        """What has no picture and no choice yet. Does nothing without the parts."""
        if not self.installer.ready():
            return
        for card in cards:
            now = self.tries(card.picture, card.asked)
            if card.ask is None or now.chosen or any(not t.earlier for t in now.tries):
                continue
            job = _Job(card.picture, card.asked, prompt(card.ask), AUTOMATIC_TRIES, card.ask.words)
            with self._change:
                if not self._is_drawing(job) and (job.of, job.asked) not in [(j.of, j.asked) for j in self._line]:
                    self._add(job, len(self._line))

    def _is_drawing(self, job: _Job) -> bool:
        return self._now is not None and (self._now.of, self._now.asked) == (job.of, job.asked)

    def _add(self, job: _Job, place: int) -> None:
        if self._closed:
            return
        if self._now and self._now.of == job.of:
            self._now = None
        self._line = [j for j in self._line if j.of != job.of]
        self._line.insert(place, job)
        self._errors.pop(job.of, None)
        if self._thread is None:
            self._thread = threading.Thread(target=self._work, name="draw-pictures", daemon=True)
            self._thread.start()
        self._change.notify_all()

    def clear(self) -> None:
        """Delete all pictures and choices."""
        with self._change:
            self._forget()
            self._errors.clear()
            self._store.clear_pictures()

    def remove_parts(self, parts: Installer) -> None:
        with self._change:
            self._forget()
        with self._pen:             # Windows deletes no program that runs
            parts.remove()

    def close(self) -> None:
        with self._change:
            self._closed = True
            self._forget()
            self._change.notify_all()
        if self._thread:
            self._thread.join(10)

    def _forget(self) -> None:
        self._line.clear()
        self._now = None

    # -- drawing -----------------------------------------------------------
    def _work(self) -> None:
        while job := self._next():
            error = None
            try:
                with self._pen:
                    self._draw(job)
            except Stopped:
                with self._change:
                    if self._now is job:        # for a run, and not because nobody wants it any more
                        self._line.insert(0, job)
            except CannotDraw as why:
                error = str(why)
            except Exception:
                logging.getLogger(__name__).exception("Drawing failed: %s", job.prompt)
                error = "SocioSim hit a problem while drawing. Try again."
            with self._change:
                if self._now is job:
                    self._now = None
                    if error:
                        self._errors[job.of] = error

    def _next(self) -> _Job | None:
        """Wait for something to draw and for the end of a run. None when closed."""
        with self._change:
            while not self._closed and (not self._line or self._busy()):
                self._change.wait(.5 if self._line else None)
            if self._closed:
                return None
            self._now = self._line.pop(0)
            self._now.done = 0
            return self._now

    def _draw(self, job: _Job) -> None:
        photo = None
        if job.photo:
            data = self._store.picture(job.photo)
            if data is None:                    # deleted while it waited
                return
            photo = Image.open(io.BytesIO(data), formats=("WEBP",)).convert("RGB")

        def step(done: float) -> None:
            job.done = done
        while job.tries:
            seed = 1 + max((p["seed"] for p in self._store.pictures(job.of) if p["asked"] == job.asked), default=0)
            image = self._drawer(job.prompt, seed, lambda: self._now is not job or self._busy(), step, photo)
            if self._reader is None:
                self._reader = Reader(self.installer.folder)
            fine, letters = (judge_scene(self._reader(photo), self._reader(image)) if photo else
                             judge(self._reader(image), job.words))
            data = _as_webp(image)
            with self._change:
                if self._now is not job:        # deleted while it was read
                    raise Stopped
                if job.photo and self._store.picture(job.photo) is None:
                    return
                self._store.save_picture(job.of, asked=job.asked, made="scene" if photo else "drawn", seed=seed,
                                         letters=letters, fine=fine, image=data)
                job.tries, job.done = 0 if fine else job.tries - 1, 0


def _need(parts: Installer, what: str) -> None:
    state = parts.state()
    if state.status != "ready":
        raise CannotDraw(state.why_not or f"SocioSim can't draw this yet. Set up {what} in Preferences first.")


@cache
def _ours() -> dict[str, str]:
    """Our photos of the examples, by the description each belongs to."""
    return {p["of"]: p["file"] for p in json.loads(_WORDS.read_text(encoding="utf-8"))["starters"]}


def _as_webp(image: Image.Image) -> bytes:
    out = io.BytesIO()
    image.save(out, "WEBP", quality=85)
    return out.getvalue()


def _upright(data_url: str) -> Image.Image:
    """A person's photo as SocioSim keeps it: 4 to 5, and nothing in it but the picture."""
    what = "Choose a JPEG, PNG or WebP picture."
    try:
        data = base64.b64decode(data_url.partition(",")[2], validate=True)
    except (NotBase64, ValueError):
        raise ValueError(what) from None
    if data[4:8] == b"ftyp":
        raise ValueError("SocioSim can't open HEIC pictures. Save it as JPEG first: on an iPhone, "
                         "Settings, Camera, Formats, Most Compatible.")
    try:
        image = Image.open(io.BytesIO(data), formats=("JPEG", "PNG", "WEBP"))
    except Image.DecompressionBombError:
        raise ValueError("This picture is larger than 40 megapixels. Make it smaller first.") from None
    except (OSError, SyntaxError, ValueError):
        raise ValueError(what) from None
    if image.width * image.height > MOST_PIXELS:        # before anything is decoded
        raise ValueError("This picture is larger than 40 megapixels. Make it smaller first.")
    try:
        image = ImageOps.exif_transpose(image).convert("RGBA")
    except (OSError, SyntaxError, ValueError):
        raise ValueError("This picture is damaged. Choose another one.") from None
    flat = Image.new("RGBA", image.size, "white")
    flat.alpha_composite(image)
    photo = _with_room(flat.convert("RGB"))
    unit = min(photo.width / SIZE[0], photo.height / SIZE[1], 1)
    return ImageOps.fit(photo, (max(1, round(SIZE[0] * unit)), max(1, round(SIZE[1] * unit))))


def _plain(*parts: np.ndarray) -> bool:
    return all(part.reshape(-1, 3).std(axis=0).max() <= PLAIN for part in parts)


def _with_room(photo: Image.Image) -> Image.Image:
    """A wide or tall photo whose product would be cut gets more of its background, if that is plain."""
    small = photo.copy()
    small.thumbnail(SIZE)
    dots, wide, high = np.asarray(small), *small.size
    above, beside = max(0, round(wide * SIZE[1] / SIZE[0]) - high), max(0, round(high * SIZE[0] / SIZE[1]) - wide)
    if above:
        cut = max(1, (wide - round(high * SIZE[0] / SIZE[1])) // 2)
        edges, lost = (dots[0], dots[-1]), (dots[:, :cut], dots[:, wide - cut:])
    else:
        cut = max(1, (high - round(wide * SIZE[1] / SIZE[0])) // 2)
        edges, lost = (dots[:, 0], dots[:, -1]), (dots[:cut], dots[high - cut:])
    if _plain(*lost) or not _plain(*edges):
        return photo
    return Image.fromarray(np.pad(
        dots, ((above // 2, above - above // 2), (beside // 2, beside - beside // 2), (0, 0)), mode="edge"))
