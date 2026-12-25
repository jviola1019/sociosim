"""What the user likes, today's exchange rate, a backup, and deleting everything."""

from __future__ import annotations

import os
import tempfile
from datetime import date
from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from starlette.background import BackgroundTask

from socio_sim.api.exchange import RateUnavailable, fetch_rate
from socio_sim.api.models import Clear, Cleared, Preferences, Rate, RateWanted, Settings
from socio_sim.api.state import ServerState, State
from socio_sim.storage import RunStore

router = APIRouter(prefix="/api")

_CONFIRM = "delete everything"


def _settings(state: ServerState) -> Settings:
    return Settings(preferences=Preferences.model_validate(state.store.preferences()),
                    folder=str(state.store.path.resolve().parent))


@router.get("/preferences")
def get_preferences(state: State) -> Settings:
    return _settings(state)


@router.put("/preferences")
def set_preferences(state: State, body: Preferences) -> Settings:
    state.store.set_preferences(body.model_dump(mode="json"))
    return _settings(state)


@router.post("/preferences/rate")
def todays_rate(body: RateWanted) -> Rate:
    try:
        return fetch_rate(body.base, body.quote)
    except RateUnavailable as why:
        raise HTTPException(503, str(why)) from None


@router.get("/backup")
def backup(state: State) -> FileResponse:
    handle, name = tempfile.mkstemp(prefix="sociosim-backup-", suffix=".db")
    os.close(handle)
    copy = Path(name)
    try:
        state.store.backup(copy)
        RunStore(copy).purge(0)     # without what was deleted; the original keeps it for Undo
    except BaseException:
        copy.unlink()
        raise
    return FileResponse(copy, media_type="application/octet-stream",
                        filename=f"sociosim-backup-{date.today()}.db",
                        background=BackgroundTask(copy.unlink))


@router.post("/clear")
def clear(state: State, body: Clear) -> Cleared:
    if body.confirm != _CONFIRM:
        raise HTTPException(422, f'Type "{_CONFIRM}" to confirm.')
    if going := state.jobs.current():
        raise HTTPException(
            409, f"{going['name']} is still running. Stop it first, or wait until it is done.")
    state.store.clear()
    path = state.store.path.resolve()
    return Cleared(still_there=[str(p) for p in path.parent.glob(f"{path.name}.before-studio*.bak")])
