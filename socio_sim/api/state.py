"""Everything one running server owns. No module-level globals, so two servers
in one process (as in the tests) never share runs, limits or tokens."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends, Request

from socio_sim.api.jobs import JobRunner
from socio_sim.api.security import MAX_BODY_BYTES, RateLimiter
from socio_sim.pictures.album import Album
from socio_sim.storage import RunStore


@dataclass
class ServerState:
    store: RunStore
    jobs: JobRunner
    album: Album
    access_token: str | None = None
    #: False when the operator supplied the token: /api/meta must not reveal it.
    expose_token: bool = True
    allowed_hosts: frozenset[str] = frozenset()
    rate_limiter: RateLimiter | None = None
    max_body_bytes: int = MAX_BODY_BYTES

    def __post_init__(self) -> None:
        self.jobs.on_saved = lambda report: self.album.draw_missing(report.feed.cards)


def _server_state(request: Request) -> ServerState:
    return request.app.state.server


State = Annotated[ServerState, Depends(_server_state)]
