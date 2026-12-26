"""What the user likes, today's exchange rate, a backup, and deleting everything."""

from __future__ import annotations

from datetime import date

from fastapi import APIRouter, HTTPException
from fastapi.responses import Response

from socio_sim.api.exchange import RateUnavailable, fetch_rate
from socio_sim.api.jobs import Busy
from socio_sim.api.models import Clear, Cleared, Preferences, Rate, RateWanted, Settings
from socio_sim.api.state import ServerState, State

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
def backup(state: State) -> Response:
    name = f"sociosim-backup-{date.today()}.db"
    return Response(state.store.export(), media_type="application/octet-stream",
                    headers={"Content-Disposition": f'attachment; filename="{name}"'})


@router.post("/clear")
def clear(state: State, body: Clear) -> Cleared:
    if body.confirm != _CONFIRM:
        raise HTTPException(422, f'Type "{_CONFIRM}" to confirm.')
    try:
        state.jobs.clear()
    except Busy as busy:
        raise HTTPException(409, f"{busy.name} is still running. "
                                 "Stop it first, or wait until it is done.") from None
    state.album.clear()             # one that was being drawn is not saved any more
    path = state.store.path.resolve()
    left = [*path.parent.glob(f"{path.name}.before-studio*.bak"),
            *(p for p in state.store.brought_from() if p.exists())]
    return Cleared(still_there=[str(p) for p in left])
