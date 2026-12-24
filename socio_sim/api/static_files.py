"""The files the console is made of, and the only way to reach them."""

from __future__ import annotations

from pathlib import Path

STATIC_DIR = Path(__file__).parents[1] / "web" / "static"

CONTENT_TYPES = {".html": "text/html; charset=utf-8",
                  ".css": "text/css; charset=utf-8",
                  ".js": "text/javascript; charset=utf-8",
                  ".svg": "image/svg+xml",
                  ".png": "image/png",
                  # H-03: registry.json et al. must not be octet-stream
                  # under X-Content-Type-Options: nosniff.
                  ".json": "application/json; charset=utf-8"}


def safe_static_path(suffix: str):
    """Resolve a ``/static/<suffix>`` request, contained within STATIC_DIR.

    Returns the resolved Path, or None for traversal attempts (``..`` / absolute
    paths) that would escape the static directory. Localhost-only binding does
    not make traversal safe: a page in the browser can still fetch 127.0.0.1.
    """
    base = STATIC_DIR.resolve()
    try:
        target = (base / suffix).resolve()
    except (OSError, ValueError):
        return None
    if target == base or target.is_relative_to(base):
        return target
    return None
