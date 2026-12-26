"""The files the console is made of, and the only way to reach them."""

from __future__ import annotations

import re
from pathlib import Path

STATIC_DIR = Path(__file__).parents[1] / "web" / "static"

CONTENT_TYPES = {".html": "text/html; charset=utf-8",
                  ".css": "text/css; charset=utf-8",
                  ".js": "text/javascript; charset=utf-8",
                  ".svg": "image/svg+xml",
                  ".png": "image/png",
                  ".webp": "image/webp",
                  ".woff2": "font/woff2",
                  ".txt": "text/plain; charset=utf-8",
                  # H-03: registry.json et al. must not be octet-stream
                  # under X-Content-Type-Options: nosniff.
                  ".json": "application/json; charset=utf-8"}


# Plain names separated by single slashes: no "..", drive, stream or network path.
_PLAIN_PATH = re.compile(r"\w[\w.-]*(/\w[\w.-]*)*", re.ASCII)


def safe_static_path(suffix: str) -> Path | None:
    """The file a ``/static/<suffix>`` request names, or None if the name could
    leave STATIC_DIR.

    The name is checked before the disk is: on Windows, only looking at
    ``//host/share`` already signs in to that host with the user's credentials.
    Being on localhost does not help, since any web page can request 127.0.0.1.
    """
    if not _PLAIN_PATH.fullmatch(suffix):
        return None
    base = STATIC_DIR.resolve()
    try:
        target = (base / suffix).resolve()      # follows links, which may lead out
    except (OSError, ValueError):
        return None
    return target if target.is_relative_to(base) else None
