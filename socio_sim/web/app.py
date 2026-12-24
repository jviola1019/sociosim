"""SocioSim local web app — Python stdlib only (no Flask/FastAPI, no install).

A localhost research console: configure a run by concept (scale, network,
content, classifier, policy, moderation, feed, ads, adversaries), the server
runs the real simulation engine in a background thread, then returns the same
analytics, aggregate-fit diagnostics, replay verification and chart series
the CLI produces.
Binds to 127.0.0.1 only; single-user research tool. When a run requests the
local-LLM content mode, the server bootstraps Ollama on demand.
"""

from __future__ import annotations

import hmac
import json
import os
import secrets
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from socio_sim import RESEARCH_USE_NOTICE, __version__
from socio_sim.ads import markets
from socio_sim.api.jobs import JobRunner
from socio_sim.api.metadata import (asset_registry, commit_sha,
                                    seed_protocol_status)
from socio_sim.api.run_request import (build_config, normalize_campaign_specs,
                                       profile_scales)
from socio_sim.api.security import (MAX_BODY_BYTES, SECURITY_HEADERS,
                                    RateLimiter, host_allowed)
from socio_sim.api.static_files import (CONTENT_TYPES, STATIC_DIR,
                                        safe_static_path)
from socio_sim.config import ADVERSARIES, HARMFUL_CATEGORIES, RunConfig
from socio_sim.llm_bootstrap import DEFAULT_HOST, server_up
from socio_sim.presets import PRESETS
from socio_sim.security import LOOPBACK_HOSTS
from socio_sim.web.store import RunStore

_JOBS = JobRunner(RunStore())  # run history lives in out/sociosim.db


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def _security_headers(self):
        for k, v in SECURITY_HEADERS.items():
            self.send_header(k, v)

    def end_headers(self):
        self._security_headers()
        super().end_headers()

    def _send_json(self, payload, status=200):
        data = json.dumps(payload, allow_nan=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _send_file(self, path: Path):
        if not path.is_file():
            self.send_error(404, "not found")
            return
        data = path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type",
                         CONTENT_TYPES.get(path.suffix, "application/octet-stream"))
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _origin_ok(self) -> bool:
        """Reject cross-origin state-changing requests (CSRF / DNS-rebinding):
        if an Origin/Referer is present it must be loopback. Non-browser clients
        (no Origin) are allowed. Also pins Host to loopback."""
        if not host_allowed(
                self.headers, getattr(self.server, "allowed_hosts", ())):
            return False
        origin = self.headers.get("Origin") or self.headers.get("Referer")
        if origin:
            h = (urlparse(origin).hostname or "")
            allowed = set(LOOPBACK_HOSTS)
            allowed.update(getattr(self.server, "allowed_hosts", set()) or set())
            if h not in allowed:
                return False
        return True

    def _token_ok(self) -> bool:
        """If the server set an access token (real `serve()`), require it on
        state-changing POSTs (constant-time). Tests constructing Handler without
        a token skip this; the Origin check still applies."""
        token = getattr(self.server, "access_token", None)
        if not token:
            return True
        sent = self.headers.get("X-SocioSim-Token", "")
        return hmac.compare_digest(sent, token)

    def _api_read_token_ok(self, route: str) -> bool:
        if getattr(self.server, "expose_token", True):
            return True
        if route == "/api/meta":
            return True
        if route == "/api/creative" or route.startswith("/api/job") or route.startswith("/api/runs"):
            return self._token_ok()
        return True

    def do_GET(self):
        if not host_allowed(
                self.headers, getattr(self.server, "allowed_hosts", ())):
            self._send_json({"error": "host rejected"}, 403)
            return
        route = self.path.split("?")[0]
        if not self._api_read_token_ok(route):
            self._send_json({"error": "missing or invalid access token"}, 403)
            return
        if route in ("/", "/index.html"):
            self._send_file(STATIC_DIR / "index.html")
        elif route == "/api/health":
            # Liveness: the process is up and serving. Deliberately cheap
            # and dependency-free.
            self._send_json({"status": "ok", "version": __version__,
                             "commit": commit_sha()})
        elif route == "/api/ready":
            # Readiness: can this instance actually accept a run? Reports
            # disk headroom and run-history DB integrity honestly; a
            # low-disk or corrupt-DB instance is NOT ready.
            from socio_sim import ops
            disk = ops.disk_status(Path("out"))
            db = ops.db_health(_JOBS.store.path)
            ready = (not disk["low_disk"]) and db["ok"]
            self._send_json({"ready": ready, "disk": disk, "database": db},
                            200 if ready else 503)
        elif route == "/api/meta":
            self._send_json({
                "version": __version__,
                "commit": commit_sha(),
                "notice": RESEARCH_USE_NOTICE,
                "token": (getattr(self.server, "access_token", None)
                          if getattr(self.server, "expose_token", True) else None),
                "token_required": bool(getattr(self.server, "access_token", None)),
                "adversaries": list(ADVERSARIES),
                "harmful_categories": list(HARMFUL_CATEGORIES),
                "defaults": RunConfig().category_base_rates,
                # A-01/A-02: these defaults are scenario assumptions, not
                # measured statistics; per-default provenance entries live
                # in socio_sim/data/scenario_assumptions.json.
                "defaults_provenance": "scenario_assumption",
                "presets": PRESETS,
                "assets": asset_registry(),
                "llm_available": server_up(DEFAULT_HOST, timeout=0.4),
                "profiles": profile_scales(),  # A-05: factory-derived
                # Honest multi-seed status for the aggregate profile (drives
                # the profile radio's label and the target-comparison chips).
                "aggregate_profile": seed_protocol_status(),
                # Named content markets + sourced advertiser verticals for
                # the campaign editor (provenance included; see
                # socio_sim/ads/markets.py for the honesty boundary).
                "markets": markets.meta_payload(),
            })
        elif route.startswith("/api/job"):
            job = _JOBS.snapshot(route.rsplit("/", 1)[-1])
            if job is None:
                self._send_json({"error": "unknown job"}, 404)
            else:
                self._send_json(job)
        elif route == "/api/runs":
            self._send_json({"runs": _JOBS.store.list(), "count": _JOBS.store.count()})
        elif route.startswith("/api/runs/"):
            parts = route[len("/api/runs/"):].split("/")
            run_id = parts[0]
            if len(parts) > 1 and parts[1] == "export":
                self._export_run(run_id)
            else:
                payload = _JOBS.store.payload(run_id)
                if payload is None:
                    self._send_json({"error": "unknown run"}, 404)
                else:
                    self._send_json({"result": payload, "meta": _JOBS.store.meta(run_id)})
        elif route == "/api/creative":
            self._send_creative()
        elif route.startswith("/static/"):
            target = safe_static_path(route[len("/static/"):])
            if target is None:
                self.send_error(404, "not found")
            else:
                self._send_file(target)
        else:
            self.send_error(404, "not found")

    def _send_creative(self):
        """Serve a deterministic registered v4 ad creative.

        The dashboard uses direct static v4 assets; this endpoint remains for
        export/backward compatibility and never generates production imagery.
        """
        import zlib
        q = parse_qs(urlparse(self.path).query)
        key = (q.get("key", ["ad"])[0] or "ad")[:200]
        assets = sorted((STATIC_DIR / "assets" / "v4").glob("ad-creative-v4-*.png"))
        if not assets:
            self.send_error(404, "no registered creative assets")
            return
        idx = zlib.crc32(key.encode("utf-8")) % len(assets)
        data = assets[idx].read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", "image/png")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "public, max-age=86400")
        self.end_headers()
        self.wfile.write(data)

    def _export_run(self, run_id: str):
        fmt = parse_qs(urlparse(self.path).query).get("fmt", ["json"])[0]
        payload = _JOBS.store.payload(run_id)
        if payload is None:
            self._send_json({"error": "unknown run"}, 404)
            return
        if fmt == "report":
            body, ctype, name = payload.get("report_md", ""), "text/markdown", "report.md"
        elif fmt == "transparency":
            body = json.dumps(payload.get("transparency") or {}, indent=2, allow_nan=False)
            ctype, name = "application/json", "transparency.json"
        else:  # json
            body = json.dumps(payload, indent=2, allow_nan=False)
            ctype, name = "application/json", "result.json"
        data = body.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Disposition", f'attachment; filename="sociosim-{run_id}-{name}"')
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        route = self.path.split("?")[0]
        if route not in ("/api/run", "/api/compare"):
            self.send_error(404, "not found")
            return
        if not self._origin_ok():                       # CSRF / DNS-rebinding guard
            self._send_json({"error": "cross-origin request rejected"}, 403)
            return
        if not self._token_ok():                        # access-token guard
            self._send_json({"error": "missing or invalid access token"}, 403)
            return
        limiter = getattr(self.server, "rate_limiter", None)
        if limiter is not None and not limiter.allow():  # DoS guard (429)
            self._send_json({"error": "rate limit exceeded; retry shortly"}, 429)
            return
        ctype = (self.headers.get("Content-Type") or "").split(";")[0].strip()
        if ctype != "application/json":
            self._send_json({"error": "Content-Type must be application/json"}, 415)
            return
        raw_length = self.headers.get("Content-Length")
        if raw_length is None:
            self._send_json({"error": "Content-Length required"}, 411)
            return
        try:
            length = int(raw_length)
        except (TypeError, ValueError):
            self._send_json({"error": "invalid Content-Length"}, 400)
            return
        if length < 0:
            self._send_json({"error": "invalid Content-Length"}, 400)
            return
        if length > MAX_BODY_BYTES:                     # DoS / oversized-body guard
            self._send_json({"error": "request body too large"}, 413)
            return
        try:
            body = json.loads(self.rfile.read(length) or b"{}")
        except json.JSONDecodeError:
            self._send_json({"error": "invalid JSON"}, 400)
            return
        try:
            build_config(body)  # validates the baseline arm
            normalize_campaign_specs(body)  # validates custom campaign rows
        except Exception as exc:
            self._send_json({"error": f"{type(exc).__name__}: {exc}"}, 400)
            return
        job_id = _JOBS.start("compare" if route == "/api/compare" else "run", body)
        self._send_json({"job_id": job_id})

    def do_DELETE(self):
        if not self._origin_ok():
            self._send_json({"error": "cross-origin request rejected"}, 403)
            return
        if not self._token_ok():
            self._send_json({"error": "missing or invalid access token"}, 403)
            return
        route = self.path.split("?")[0]
        if route.startswith("/api/runs/"):
            ok = _JOBS.store.delete(route[len("/api/runs/"):])
            self._send_json({"deleted": ok}, 200 if ok else 404)
        else:
            self.send_error(404, "not found")


def serve(host="127.0.0.1", port=8765, open_browser=True):
    server = ThreadingHTTPServer((host, port), Handler)
    # Per-session access token: defends state-changing POSTs against browser
    # CSRF / DNS-rebinding even on loopback. Served via /api/meta (same-origin
    # reads it; cross-origin pages cannot read the response) and required on POST.
    remote = host not in LOOPBACK_HOSTS
    configured_token = os.environ.get("SOCIOSIM_ACCESS_TOKEN", "")
    extra_hosts = {
        h.strip() for h in os.environ.get("SOCIOSIM_ALLOWED_HOSTS", "").split(",")
        if h.strip()
    }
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
    server.access_token = configured_token or secrets.token_urlsafe(32)
    # State-changing requests are token-bucket limited (60/min, burst 20):
    # a local DoS guard, not authentication.
    server.rate_limiter = RateLimiter()
    # F-01: do not expose the token via /api/meta when SOCIOSIM_ACCESS_TOKEN
    # is explicitly set -- the operator is supplying it out-of-band and does
    # not want it auto-revealed to any same-origin page (reverse tunnel risk).
    server.expose_token = (not remote) and not os.environ.get("SOCIOSIM_ACCESS_TOKEN")
    server.allowed_hosts = extra_hosts if remote else set()
    if host not in LOOPBACK_HOSTS:
        print(f"WARNING: binding {host} exposes the console beyond loopback — "
              "use only on a trusted host/network. All traffic (including "
              "the access token) is cleartext HTTP; front with a "
              "TLS-terminating reverse proxy on untrusted networks.")
    url = f"http://{host}:{port}"
    print(f"SocioSim web console running at {url}")
    print("Research use only. Press Ctrl+C to stop.")
    if open_browser:
        threading.Timer(0.8, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down.")
        server.shutdown()
