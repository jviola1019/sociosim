"""Start and stop the web console."""

from __future__ import annotations

import errno
import os
import secrets
import socket
import sqlite3
import threading
import webbrowser
from pathlib import Path

import uvicorn

from socio_sim.api.app import build_asgi
from socio_sim.api.jobs import JobRunner
from socio_sim.api.security import RateLimiter
from socio_sim.api.state import ServerState
from socio_sim.pictures.album import Album
from socio_sim.pictures.parts import Installer, load_parts
from socio_sim.security import LOOPBACK_HOSTS
from socio_sim.storage import NewerDatabase, RunStore


def build_state(host: str) -> ServerState:
    """The access rules for one server. Reads SOCIOSIM_ACCESS_TOKEN and
    SOCIOSIM_ALLOWED_HOSTS, and refuses a public address without both."""
    remote = host not in LOOPBACK_HOSTS
    configured_token = os.environ.get("SOCIOSIM_ACCESS_TOKEN", "")
    extra_hosts = frozenset(
        h.strip() for h in os.environ.get("SOCIOSIM_ALLOWED_HOSTS", "").split(",")
        if h.strip())
    if remote and not configured_token:
        raise RuntimeError(
            "Non-loopback bind requires SOCIOSIM_ACCESS_TOKEN. The built-in "
            "token is a CSRF guard, not network authentication. Note (F-04): "
            "there is no TLS in this stack -- the token travels as a "
            "cleartext HTTP header. Put a TLS-terminating reverse proxy in "
            "front for any non-trusted network.")
    if remote and not extra_hosts:
        raise RuntimeError(
            "Non-loopback bind requires explicit SOCIOSIM_ALLOWED_HOSTS "
            "(comma-separated hostnames or IPs clients will use).")
    store = RunStore()
    jobs = JobRunner(store)
    parts = store.path.parent / "parts"
    return ServerState(
        store=store,
        jobs=jobs,
        album=Album(store, Installer(parts), Installer(parts, load_parts(photos=True)), jobs.busy),
        # Defends state-changing requests against browser CSRF / DNS-rebinding
        # even on loopback: other sites cannot read /api/meta, which carries it.
        access_token=configured_token or secrets.token_urlsafe(32),
        # F-01: an operator who sets a token hands it out themselves; revealing
        # it to any page that asks would defeat it behind a reverse tunnel.
        expose_token=not configured_token,
        allowed_hosts=extra_hosts if remote else frozenset(),
        # 60/min, burst 20: a local DoS guard, not authentication.
        rate_limiter=RateLimiter())


def bring_old_data(store: RunStore) -> None:
    """Plans and runs used to be in the folder SocioSim was started from."""
    old = (Path("out") / "sociosim.db").resolve()
    try:
        came = store.bring_over(old)
    except (sqlite3.Error, NewerDatabase, OSError) as exc:
        print(f"Your earlier plans and runs in {old} could not be copied: {exc}")
        return
    if came:
        print(f"Copied {came} earlier plans and runs to {store.path}. "
              f"The old file stays where it is: {old}")


def make_server(state: ServerState) -> uvicorn.Server:
    return uvicorn.Server(uvicorn.Config(
        build_asgi(state), log_level="warning", access_log=False, server_header=False,
        timeout_graceful_shutdown=3))


def _listen(host: str, port: int) -> socket.socket:
    sock = socket.socket(socket.AF_INET6 if ":" in host else socket.AF_INET)
    # On Windows, SO_REUSEADDR would let a second console take over a port that
    # is in use; elsewhere it only skips the wait after a restart.
    option = getattr(socket, "SO_EXCLUSIVEADDRUSE", socket.SO_REUSEADDR)
    try:
        sock.setsockopt(socket.SOL_SOCKET, option, 1)
        sock.bind((host, port))
        sock.listen()
    except OSError:
        sock.close()
        raise
    return sock


def serve(host: str = "127.0.0.1", port: int = 8765, open_browser: bool = True) -> int:
    """Run the console until Ctrl+C. Returns the process exit code."""
    host = host.strip("[]")
    address = f"[{host}]:{port}" if ":" in host else f"{host}:{port}"
    try:
        state = build_state(host)
    except RuntimeError as exc:
        print(exc)
        return 1
    try:
        sock = _listen(host, port)
    except OSError as exc:
        if exc.errno == errno.EADDRINUSE:
            print(f"Port {port} is already in use, perhaps by another SocioSim window. "
                  f"Close it, or choose another port: --port {port + 1}")
        else:
            print(f"Could not start on {address}: {exc.strerror or exc}")
        return 1
    bring_old_data(state.store)
    if host not in LOOPBACK_HOSTS:
        print(f"WARNING: binding {host} exposes the console beyond loopback — "
              "use only on a trusted host/network. All traffic (including "
              "the access token) is cleartext HTTP; front with a "
              "TLS-terminating reverse proxy on untrusted networks.")
    url = f"http://{address}"
    print(f"SocioSim web console running at {url}")
    print("Research use only. Press Ctrl+C to stop.", flush=True)
    if open_browser:
        threading.Timer(0.8, lambda: webbrowser.open(url)).start()
    try:
        make_server(state).run(sockets=[sock])
    except KeyboardInterrupt:
        pass        # uvicorn has already shut down; it passes Ctrl+C on
    finally:
        state.album.close()
    print("\nStopped.")
    return 0
