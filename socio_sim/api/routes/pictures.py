"""The pictures of products and rivals, and the parts that draw them."""

from __future__ import annotations

from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException, Path, Query

from socio_sim.api.models import OwnPhoto, PictureData, PicturesSaved, Scene, Show
from socio_sim.api.state import ServerState, State
from socio_sim.pictures.album import Tries
from socio_sim.pictures.ask import Ask, plain
from socio_sim.pictures.draw import CannotDraw
from socio_sim.pictures.parts import Installer, PartsState
from socio_sim.scenario.definition import PICTURE

router = APIRouter(prefix="/api")

#: The name a plan keeps the pictures of a product or rival under.
Of = Annotated[str, Path(pattern=PICTURE)]
#: The fingerprint of its description, or "" without one.
Asked = Annotated[str, Query(pattern=r"^([0-9a-f]{16})?$")]


@router.get("/pictures/of/{of}")
def tries(state: State, of: Of, asked: Asked = "") -> Tries:
    return state.album.tries(of, asked)


@router.put("/pictures/of/{of}")
def choose(state: State, of: Of, body: Show) -> dict[str, bool]:
    try:
        state.album.choose(of, body.show)
    except LookupError:
        raise HTTPException(404, "unknown picture") from None
    return {"chosen": True}


@router.post("/pictures/of/{of}/draw", status_code=202)
def draw(state: State, of: Of, body: Ask) -> dict[str, bool]:
    try:
        state.album.draw(of, body)
    except CannotDraw as why:
        raise HTTPException(409, str(why)) from None
    return {"waiting": True}


@router.post("/pictures/of/{of}/own", status_code=201)
def own(state: State, of: Of, body: OwnPhoto) -> dict[str, str]:
    try:
        return {"id": state.album.own(of, body.image)}
    except ValueError as why:
        raise HTTPException(422, str(why)) from None


@router.post("/pictures/of/{of}/scene", status_code=202)
def scene(state: State, of: Of, body: Scene) -> dict[str, bool]:
    if not plain(body.where):
        raise HTTPException(422, "Say where the product should be, for example: on a mossy rock.")
    try:
        state.album.scene(of, body.photo, body.where)
    except LookupError:
        raise HTTPException(422, "Choose a photo of your own first.") from None
    except CannotDraw as why:
        raise HTTPException(409, str(why)) from None
    return {"waiting": True}


@router.get("/pictures/{picture}")
def image(state: State, picture: str) -> PictureData:
    found = state.album.image(picture)
    if found is None:
        raise HTTPException(404, "unknown picture")
    return PictureData(image=found)


@router.get("/pictures")
def saved(state: State) -> PicturesSaved:
    count, size = state.album.saved()
    return PicturesSaved(count=count, bytes=size)


@router.delete("/pictures")
def delete_all(state: State) -> PicturesSaved:
    state.album.clear()
    return saved(state)


#: Two sets of parts: for pictures, and for scenes around a person's own photo.
What = Literal["pictures", "scenes"]


def _parts(state: ServerState, what: What) -> Installer:
    return state.album.installer if what == "pictures" else state.album.scenes


@router.get("/drawing/{what}")
def parts(state: State, what: What) -> PartsState:
    return _parts(state, what).state()


@router.post("/drawing/{what}")
def install(state: State, what: What) -> PartsState:
    """The only route besides today's rate that leads to another computer."""
    _parts(state, what).start()
    return _parts(state, what).state()


@router.post("/drawing/{what}/stop")
def stop(state: State, what: What) -> PartsState:
    _parts(state, what).stop()
    return _parts(state, what).state()


@router.delete("/drawing/{what}")
def remove(state: State, what: What) -> PartsState:
    state.album.remove_parts(_parts(state, what))
    return _parts(state, what).state()
