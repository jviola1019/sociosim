"""The studio's own files, the old page and the registered ad pictures."""

from __future__ import annotations

import zlib
from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import Response

from socio_sim.api.static_files import CONTENT_TYPES, STATIC_DIR, safe_static_path

router = APIRouter()


def _file(path: Path | None) -> Response:
    if path is None or not path.is_file():
        raise HTTPException(404)
    # Not FileResponse: its validators let a browser reuse an old script after
    # an upgrade without asking.
    ctype = CONTENT_TYPES.get(path.suffix, "application/octet-stream")
    return Response(path.read_bytes(), headers={"Content-Type": ctype})


@router.get("/")
@router.get("/index.html")
def index():
    return _file(STATIC_DIR / "app" / "index.html")


@router.get("/old")
def old_page():
    """Stays until the studio shows posts with pictures."""
    return _file(STATIC_DIR / "index.html")


@router.get("/static/{path:path}")
def static_file(path: str):
    return _file(safe_static_path(path))


@router.get("/api/creative")
def creative(key: str = "ad"):
    """A registered v4 ad picture, always the same one for the same key. Kept for
    exports and old links; it never generates pictures."""
    assets = sorted((STATIC_DIR / "assets" / "v4").glob("ad-creative-v4-*.png"))
    if not assets:
        raise HTTPException(404, "no registered creative assets")
    chosen = assets[zlib.crc32((key or "ad")[:200].encode("utf-8")) % len(assets)]
    return Response(chosen.read_bytes(), headers={
        "Content-Type": "image/png", "Cache-Control": "public, max-age=86400"})
