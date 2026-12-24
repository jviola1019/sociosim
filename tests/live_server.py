"""One way to start a real server in tests. Every test that needs live HTTP
goes through here, so replacing the server changes this file and no test."""

from __future__ import annotations

import threading
from collections.abc import Callable
from dataclasses import dataclass
from http.server import ThreadingHTTPServer

from socio_sim.api.jobs import JobRunner
from socio_sim.web import app
from socio_sim.web.store import RunStore


@dataclass
class LiveServer:
    base: str
    port: int
    _close: Callable[[], None] | None

    def stop(self) -> None:
        """Return once the port is closed. Safe to call twice."""
        close, self._close = self._close, None
        if close:
            close()


def start_live_server(*, token: str | None = None, expose_token: bool = True,
                      store: RunStore | None = None,
                      max_body_bytes: int | None = None) -> LiveServer:
    before = app._JOBS, app.MAX_BODY_BYTES
    app._JOBS = JobRunner(store) if store else app._JOBS
    app.MAX_BODY_BYTES = max_body_bytes or app.MAX_BODY_BYTES
    server = ThreadingHTTPServer(("127.0.0.1", 0), app.Handler)
    server.access_token = token
    server.expose_token = expose_token
    threading.Thread(target=server.serve_forever, daemon=True).start()

    def close() -> None:
        server.shutdown()
        server.server_close()
        app._JOBS, app.MAX_BODY_BYTES = before

    port = server.server_address[1]
    return LiveServer(f"http://127.0.0.1:{port}", port, close)
