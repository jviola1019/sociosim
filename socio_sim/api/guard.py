"""The outermost layer: every request passes these checks before any route runs,
and every response, including a crash, leaves with the security headers.

It wraps the whole application. FastAPI's own `add_middleware` would sit inside
the crash handler, and a 500 would go out without the headers.
"""

from __future__ import annotations

import asyncio
import hmac
from urllib.parse import urlparse

from starlette.datastructures import Headers
from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from socio_sim.api.security import OLD_PAGE_HEADERS, SECURITY_HEADERS, host_allowed
from socio_sim.api.state import ServerState
from socio_sim.security import LOOPBACK_HOSTS

_HEADERS, _OLD_PAGE = ([(k.lower().encode(), v.encode()) for k, v in every.items()]
                       for every in (SECURITY_HEADERS, OLD_PAGE_HEADERS))
#: Everything else under /api/ needs the token on a shared server.
_OPEN_READS = ("/api/health", "/api/ready", "/api/meta")
_DISCARD_SECONDS = 2


class Guard:
    def __init__(self, app: ASGIApp, state: ServerState):
        self.app = app
        self.state = state

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] == "lifespan":
            await self.app(scope, receive, send)
            return
        if scope["type"] != "http":
            # No route uses websockets, and the checks below cannot read them.
            await send({"type": "websocket.close", "code": 1008})
            return

        uploading = True

        async def tracked_receive() -> Message:
            nonlocal uploading
            message = await receive()
            uploading = message.get("more_body", False)
            return message

        async def discard_upload() -> None:
            """Closing on a client that is still sending reaches it as a dropped
            connection, not as our answer. The time limit stops a stalled one."""
            try:
                async with asyncio.timeout(_DISCARD_SECONDS):
                    while uploading:
                        await tracked_receive()
            except TimeoutError:
                pass

        async def send_with_headers(message: Message) -> None:
            if message["type"] == "http.response.start":
                await discard_upload()
                message = {**message, "headers": [*message.get("headers", []), *(_OLD_PAGE if scope["path"] == "/old" else _HEADERS)]}
            await send(message)

        refusal = self._refusal(scope["method"], scope["path"], Headers(scope=scope))
        if refusal:
            status, error = refusal
            await JSONResponse({"error": error}, status)(scope, tracked_receive, send_with_headers)
        else:
            await self.app(scope, tracked_receive, send_with_headers)

    def _refusal(self, method: str, path: str, headers: Headers) -> tuple[int, str] | None:
        s = self.state
        if method in ("GET", "HEAD"):
            if not host_allowed(headers, s.allowed_hosts):
                return 403, "host rejected"
            if (not s.expose_token and path.startswith("/api/") and path not in _OPEN_READS
                    and not self._token_ok(headers)):
                return 403, "missing or invalid access token"
            return None

        if not host_allowed(headers, s.allowed_hosts) or not self._origin_ok(headers):
            return 403, "cross-origin request rejected"     # CSRF / DNS-rebinding
        if not self._token_ok(headers):
            return 403, "missing or invalid access token"
        if method not in ("POST", "PUT"):
            return None
        if s.rate_limiter is not None and not s.rate_limiter.allow():
            return 429, "rate limit exceeded; retry shortly"
        if headers.get("content-type", "").split(";")[0].strip() != "application/json":
            return 415, "Content-Type must be application/json"
        # A chunked upload has no size to check up front, and overrides any
        # Content-Length sent beside it.
        if "transfer-encoding" in headers or "content-length" not in headers:
            return 411, "Content-Length required"
        # uvicorn has already refused a Content-Length that is not a number.
        if int(headers["content-length"]) > s.max_body_bytes:
            return 413, "request body too large"
        return None

    def _origin_ok(self, headers: Headers) -> bool:
        """A browser names the page a request came from; it must be this console.
        Other clients send neither header and are allowed."""
        origin = headers.get("origin") or headers.get("referer")
        if not origin:
            return True
        try:
            host = urlparse(origin).hostname or ""
        except ValueError:
            return False
        return host in LOOPBACK_HOSTS or host in self.state.allowed_hosts

    def _token_ok(self, headers: Headers) -> bool:
        token = self.state.access_token
        sent = headers.get("x-sociosim-token", "")
        return not token or hmac.compare_digest(sent.encode(), token.encode())
