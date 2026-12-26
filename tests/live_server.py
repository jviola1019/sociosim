"""One way to start a real server in tests. Every test that needs live HTTP
goes through here, so replacing the server changes this file and no test."""

from __future__ import annotations

import socket
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass

from socio_sim.api.jobs import JobRunner
from socio_sim.api.security import MAX_BODY_BYTES, RateLimiter
from socio_sim.api.server import make_server
from socio_sim.api.state import ServerState
from socio_sim.pictures.album import Album
from socio_sim.pictures.parts import Installer, load_parts
from socio_sim.storage import RunStore


@dataclass
class LiveServer:
    base: str
    port: int
    jobs: JobRunner
    album: Album
    _close: Callable[[], None] | None

    def stop(self) -> None:
        """Return once the port is closed. Safe to call twice."""
        close, self._close = self._close, None
        if close:
            close()


def start_live_server(*, token: str | None = None, expose_token: bool = True,
                      store: RunStore | None = None,
                      max_body_bytes: int | None = None,
                      rate_limiter: RateLimiter | None = None,
                      port: int = 0, painter=None, installer: Installer | None = None,
                      scenes: Installer | None = None) -> LiveServer:
    """`painter` draws and reads in place of the real programs. Without it there are no parts."""
    store = store or RunStore()
    jobs = JobRunner(store)
    parts = store.path.parent / "parts"
    none_needed = [] if painter else None
    album = Album(store, installer or Installer(parts, none_needed),
                  scenes or Installer(parts, load_parts(photos=True) if none_needed is None else none_needed),
                  jobs.busy, painter, painter and painter.read)
    server = make_server(ServerState(
        store=store, jobs=jobs, album=album, access_token=token,
        expose_token=expose_token, max_body_bytes=max_body_bytes or MAX_BODY_BYTES,
        rate_limiter=rate_limiter))
    sock = socket.create_server(("127.0.0.1", port))
    port = sock.getsockname()[1]
    thread = threading.Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
    thread.start()
    deadline = time.monotonic() + 10
    while not server.started:
        if not thread.is_alive() or time.monotonic() > deadline:
            raise RuntimeError("the test server did not start")
        time.sleep(0.01)

    def close() -> None:
        server.should_exit = True
        thread.join(timeout=10)
        album.close()
        sock.close()

    return LiveServer(f"http://127.0.0.1:{port}", port, jobs, album, close)
