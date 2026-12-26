"""Draw a picture with the program and the models that `parts` downloads."""

from __future__ import annotations

import logging
import re
import subprocess
import tempfile
import threading
import time
from collections.abc import Callable
from pathlib import Path
from typing import IO, Protocol

from PIL import Image

STEPS = 8                       # what this model is made for
LONGEST_S = 600                 # a picture takes about half a minute
_STEP = re.compile(rf"(\d+)/{STEPS} - +[\d.]+(?:s/it|it/s)")
_MEMORY = re.compile("out of memory|failed to allocate|bad_alloc", re.IGNORECASE)


class Stopped(Exception):
    pass


class CannotDraw(Exception):
    """Its text is for the user."""


class Drawer(Protocol):
    def __call__(self, prompt: str, seed: int, stop: Callable[[], bool],
                 step: Callable[[float], None]) -> Image.Image:
        """Asks `stop` now and then, and tells `step` how much is done, from 0 to 1."""


class LocalDrawer:
    def __init__(self, parts: Path):
        self._parts = Path(parts).absolute()
        self.program = [str(self._parts / "program" / "sd-cli.exe")]

    def __call__(self, prompt: str, seed: int, stop: Callable[[], bool],
                 step: Callable[[float], None]) -> Image.Image:
        command = [
            *self.program,
            "--diffusion-model", str(self._parts / "z_image_turbo-Q4_K.gguf"),
            "--vae", str(self._parts / "ae.safetensors"),
            "--llm", str(self._parts / "Qwen3-4B-Q4_K_M.gguf"),
            "-p", prompt, "--seed", str(seed), "--steps", str(STEPS), "--cfg-scale", "1.0",
            "-W", "896", "-H", "1120", "--offload-to-cpu", "-o", "out.png"]
        with tempfile.TemporaryDirectory(prefix="sociosim-", ignore_cleanup_errors=True) as folder:
            said = _run(command, folder, stop, step)
            try:
                with Image.open(Path(folder) / "out.png", formats=("PNG",)) as image:
                    return image.convert("RGB")
            except (OSError, SyntaxError) as why:
                logging.getLogger(__name__).warning("No picture came back. The program said: %s", said)
                raise CannotDraw(
                    "There isn't enough memory to draw. Close other programs that use the graphics card "
                    "and try again." if _MEMORY.search(said) else
                    "The drawing program ended without a picture. Try again.") from why


def _run(command: list[str], folder: str, stop: Callable[[], bool], step: Callable[[float], None]) -> str:
    """Run the program to its end and return the last of what it said."""
    try:
        program = subprocess.Popen(
            command, cwd=folder, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except OSError as why:
        raise CannotDraw("The drawing program couldn't be started. Remove the parts under Pictures in "
                         "Preferences, download them again and try again.") from why
    said = [""]
    listener = threading.Thread(target=_listen, args=(program.stdout, said), daemon=True)
    listener.start()
    ends, done, over = time.monotonic() + LONGEST_S, 0, False
    try:
        while not over:
            try:
                program.wait(.5)
                listener.join()
                over = True
            except subprocess.TimeoutExpired:
                pass
            steps = _STEP.findall(said[0])
            if steps and int(steps[-1]) != done:
                done = int(steps[-1])
                step(done / STEPS)
            if not over and stop():
                raise Stopped
            if not over and time.monotonic() > ends:
                raise CannotDraw("Drawing took too long and was ended. Try again.")
    finally:
        program.kill()
        program.wait()
        listener.join()
        program.stdout.close()
    return said[0]


def _listen(output: IO[bytes], said: list[str]) -> None:
    while some := output.read1(1 << 12):
        said[0] = (said[0] + some.decode("utf-8", "replace"))[-4000:]
