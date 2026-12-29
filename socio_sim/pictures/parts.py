"""The drawing program and its models: what they are, and how they get here.

Nothing is downloaded before a person asks for it. Every address names a fixed
version, and nothing is used before its checksum matches."""

from __future__ import annotations

import csv
import errno
import hashlib
import json
import os
import platform
import shutil
import subprocess
import threading
import urllib.request
import zipfile
from contextlib import suppress
from functools import cached_property
from http.client import HTTPException
from pathlib import Path
from typing import Literal
from urllib.error import HTTPError

from pydantic import BaseModel

_LIST = Path(__file__).parents[1] / "data" / "picture_parts.json"
CARD_MIB = 8000                 # cards sold as 8 GB report a little less than 8,192
SPARE_BYTES = 2_000_000_000     # stays free on the disk; also holds an archive while it is unpacked
_TIMEOUT_S = 30


class Part(BaseModel):
    what: str                   # parts that belong together have the same one
    name: str
    license: str
    source: str
    url: str
    sha256: str
    bytes: int
    disk: int                   # once unpacked
    to: str                     # a file; or, with a "/" at the end, the folder an archive goes to
    keep: list[str] | None = None       # only these files of the archive
    photos: bool = False                # only for scenes around a person's own photo


class PartInfo(BaseModel):
    what: str
    made_of: str
    bytes: int
    there: bool


class PartsState(BaseModel):
    parts: list[PartInfo]
    download_bytes: int
    disk_bytes: int
    done_bytes: int
    status: Literal["none", "installing", "ready"]
    card: str | None            # the graphics card found
    why_not: str | None         # why this computer can't draw
    error: str | None


class _Problem(Exception):
    """Its text is for the user."""


def load_parts(photos: bool = False) -> list[Part]:
    """What drawing needs; or, with `photos`, what scenes around a photo need besides."""
    parts = [Part.model_validate(p) for p in json.loads(_LIST.read_text(encoding="utf-8"))]
    return [p for p in parts if p.photos == photos]


def graphics_card() -> tuple[str, int] | None:
    """Name and memory in MiB of the largest NVIDIA card."""
    # By its full path: Windows would also look in the folder SocioSim was started from.
    tool = Path(os.environ.get("SYSTEMROOT", r"C:\Windows")) / "System32" / "nvidia-smi.exe"
    try:
        said = subprocess.run(
            [tool, "--query-gpu=name,memory.total", "--format=csv,noheader,nounits"],
            capture_output=True, text=True, timeout=15, check=True,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).stdout
        cards = [(name, int(mib)) for name, mib in csv.reader(said.splitlines(), skipinitialspace=True)]
    except (OSError, subprocess.SubprocessError, ValueError):
        return None
    return max(cards, key=lambda c: c[1], default=None)


class Installer:
    """Safe to share between threads. `only` is how every address must start."""

    def __init__(self, folder: Path, parts: list[Part] | None = None, *, only: str = "https://"):
        self.folder = Path(folder)
        self._parts = load_parts() if parts is None else parts
        self._opener = urllib.request.build_opener(_SameKind(only))
        self._lock = threading.Lock()
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self._error: str | None = None

    @cached_property
    def _card(self) -> tuple[str, int] | None:
        return graphics_card()

    # -- what is there -----------------------------------------------------
    def state(self) -> PartsState:
        there = {p.sha256: self._there(p) for p in self._parts}
        rows = []
        for what in dict.fromkeys(p.what for p in self._parts):
            some = [p for p in self._parts if p.what == what]
            rows.append(PartInfo(
                what=what, made_of=", ".join(f"{p.name} ({p.license} license)" for p in some),
                bytes=sum(p.bytes for p in some), there=all(there[p.sha256] for p in some)))
        return PartsState(
            parts=rows, download_bytes=sum(p.bytes for p in self._parts),
            disk_bytes=sum(p.disk for p in self._parts),
            done_bytes=sum(p.bytes if there[p.sha256] else self._arrived(p) for p in self._parts),
            status=("installing" if self._going() else "ready" if all(there.values()) else "none"),
            card=self._card and f"{self._card[0]}, {self._card[1] / 1024:.0f} GB",
            why_not=self._why_not(), error=self._error)

    def ready(self) -> bool:
        return all(map(self._there, self._parts))

    def _why_not(self) -> str | None:
        if platform.system() != "Windows":
            return "SocioSim can draw pictures only on Windows for now."
        if self._card is None:
            return "SocioSim found no NVIDIA graphics card. Drawing needs one with 8 GB of memory."
        name, mib = self._card
        if mib < CARD_MIB:
            return f"{name} has {mib / 1024:.0f} GB of memory. Drawing needs 8 GB."
        missing = [p for p in self._parts if not self._there(p)]
        needed = SPARE_BYTES + sum(max(0, p.disk - self._arrived(p)) for p in missing)
        free = shutil.disk_usage(_existing(self.folder)).free
        if missing and free < needed:
            return (f"Drawing needs {needed / 1e9:.1f} GB of free disk space. "
                    f"This disk has {free / 1e9:.1f} GB.")
        return None

    def _files(self, part: Part) -> list[str]:
        """What this part put into the folder; empty if it is not finished."""
        try:
            return json.loads(self._mark(part).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return []

    def _there(self, part: Part) -> bool:
        files = self._files(part)
        return bool(files) and all((self.folder / f).is_file() for f in files)

    def _mark(self, part: Part) -> Path:
        return self.folder / f"{part.sha256}.done"

    def _arriving(self, part: Part) -> Path:
        return self.folder / f"{part.sha256}.part"

    def _arrived(self, part: Part) -> int:
        try:
            return min(self._arriving(part).stat().st_size, part.bytes)
        except OSError:
            return 0

    # -- getting it --------------------------------------------------------
    def start(self) -> None:
        with self._lock:
            if self._going():
                return
            self._error = self._why_not()
            if self._error:
                return
            self._stop.clear()
            self._thread = threading.Thread(target=self._install, name="install-parts", daemon=True)
            self._thread.start()

    def stop(self) -> None:
        """What is complete is kept, and so is the beginning of a file."""
        self._stop.set()

    def wait(self) -> None:
        if self._thread:
            self._thread.join()

    def _going(self) -> bool:
        return self._thread is not None and self._thread.is_alive()

    def _install(self) -> None:
        try:
            self.folder.mkdir(parents=True, exist_ok=True)
            for part in self._parts:
                if not self._there(part) and not self._stop.is_set():
                    self._get(part)
        except _Problem as why:
            self._error = str(why)
        except OSError as why:
            self._error = ("The disk is full. Make some room and try again." if why.errno == errno.ENOSPC
                           else f"SocioSim couldn't write to {self.folder}: {why.strerror or why}")

    def _get(self, part: Part) -> None:
        file, arriving = self.folder / part.to, self._arriving(part)
        if not part.to.endswith("/") and file.is_file() and self._matches(file, part):
            self._finish(part, [part.to])
            return
        self._download(part, arriving)
        if self._stop.is_set():
            return
        if not self._matches(arriving, part):
            arriving.unlink()
            raise _Problem(f"{part.name} arrived damaged. Try again.")
        if part.to.endswith("/"):
            names = _unpack(arriving, file, part.keep)
            self._finish(part, [part.to + name for name in names])
            arriving.unlink()
        else:
            os.replace(arriving, file)
            self._finish(part, [part.to])

    def _finish(self, part: Part, files: list[str]) -> None:
        self._mark(part).write_text(json.dumps(files), encoding="utf-8")

    def _matches(self, file: Path, part: Part) -> bool:
        if file.stat().st_size != part.bytes:
            return False
        with file.open("rb") as f:
            return hashlib.file_digest(f, "sha256").hexdigest() == part.sha256

    def _download(self, part: Part, to: Path) -> None:
        """Fetch what is missing of the file. Ends early when stopped."""
        have = to.stat().st_size if to.exists() else 0
        if have >= part.bytes:
            return
        lost = _Problem(f"SocioSim couldn't download {part.name}. Check your connection and try again. "
                        "What has arrived is kept.")
        request = urllib.request.Request(part.url, headers={"Range": f"bytes={have}-"} if have else {})
        try:
            answer = self._opener.open(request, timeout=_TIMEOUT_S)
        except (OSError, HTTPException) as why:
            raise lost from why
        with answer, to.open("ab" if answer.status == 206 else "wb") as out:
            have = out.tell()
            # One byte more than promised is enough to know that it is another file.
            while have <= part.bytes and not self._stop.is_set():
                try:
                    some = answer.read1(1 << 16)
                except (OSError, HTTPException) as why:
                    raise lost from why
                if not some:
                    break
                out.write(some)
                have += len(some)
        if have < part.bytes and not self._stop.is_set():
            raise lost

    # -- and away again ----------------------------------------------------
    def remove(self) -> None:
        """Delete the parts, and nothing else that may be in the folder."""
        self.stop()
        self.wait()
        self._error = None
        for part in self._parts:
            files = self._files(part)
            for path in (self._mark(part), self._arriving(part), *(self.folder / f for f in files)):
                path.unlink(missing_ok=True)
        for folder in (*{self.folder / p.to for p in self._parts if p.to.endswith("/")}, self.folder):
            with suppress(OSError):         # not empty, or never made
                folder.rmdir()


class _SameKind(urllib.request.HTTPRedirectHandler):
    def __init__(self, only: str):
        self._only = only

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not newurl.startswith(self._only):
            raise HTTPError(req.full_url, code, "leads to another kind of address", headers, fp)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _unpack(archive: Path, to: Path, keep: list[str] | None) -> list[str]:
    """Put the files of an archive into one folder, without folders of their own."""
    to.mkdir(exist_ok=True)
    names = []
    with zipfile.ZipFile(archive) as z:
        for info in z.infolist():
            if info.is_dir() or (keep is not None and info.filename not in keep):
                continue
            name = Path(info.filename).name
            with z.open(info) as inside, (to / name).open("wb") as out:
                shutil.copyfileobj(inside, out, 1 << 20)
            names.append(name)
    return names


def _existing(folder: Path) -> Path:
    while not folder.exists():
        folder = folder.parent
    return folder
