"""Assemble the server: routes inside, the security guard outside."""

from __future__ import annotations

from http import HTTPStatus

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException
from starlette.types import ASGIApp

from socio_sim import __version__
from socio_sim.api.guard import Guard
from socio_sim.api.routes import files, meta, pictures, plans, preferences, runs
from socio_sim.api.state import ServerState


async def _http_error(_: Request, exc: HTTPException) -> JSONResponse:
    phrase = HTTPStatus(exc.status_code).phrase
    error = phrase.lower() if exc.detail == phrase else exc.detail
    return JSONResponse({"error": error}, exc.status_code, headers=exc.headers)


async def _bad_request(_: Request, exc: RequestValidationError) -> JSONResponse:
    first = exc.errors()[0]
    where = ".".join(str(x) for x in first["loc"][1:])
    return JSONResponse({"error": ": ".join(filter(None, [where, first["msg"]]))}, 422)


async def _crash(_: Request, exc: Exception) -> JSONResponse:
    return JSONResponse({"error": "internal error"}, 500)   # traceback: server log only


def create_app(state: ServerState) -> FastAPI:
    """Routes only. Serve `build_asgi`, which adds the guard."""
    # The interactive docs load scripts from another site, which our own
    # Content-Security-Policy forbids.
    app = FastAPI(title="SocioSim", version=__version__, docs_url=None, redoc_url=None,
                  openapi_url=None, redirect_slashes=False)
    app.state.server = state
    app.add_exception_handler(HTTPException, _http_error)
    app.add_exception_handler(RequestValidationError, _bad_request)
    app.add_exception_handler(Exception, _crash)
    for module in (meta, plans, runs, pictures, preferences, files):
        app.include_router(module.router)
    return app


def build_asgi(state: ServerState) -> ASGIApp:
    return Guard(create_app(state), state)
