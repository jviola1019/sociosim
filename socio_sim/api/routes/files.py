"""The studio's own files."""

from __future__ import annotations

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


@router.get("/static/{path:path}")
def static_file(path: str):
    return _file(safe_static_path(path))
