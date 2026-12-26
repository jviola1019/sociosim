"""Request guards shared by every route: response headers, the Host allow-list,
the upload rate limit and the body-size cap."""

from __future__ import annotations

import threading
import time
from collections.abc import Collection, Mapping

from socio_sim.security import LOOPBACK_HOSTS

#: Max JSON body accepted on POST and PUT (DoS guard; ASVS V5). 2 MB is ample for configs.
MAX_BODY_BYTES = 2 * 1024 * 1024

#: Response security headers set on EVERY response (OWASP Secure Headers; MDN).
#: CSP allows only our own scripts and styles, and data: images; frames denied (clickjacking).
SECURITY_HEADERS = {
    "Content-Security-Policy": (
        "default-src 'self'; img-src 'self' data:; "
        "style-src 'self'; script-src 'self'; "
        "connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; "
        "object-src 'none'; form-action 'self'"),
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
}
#: The old page has styles written in its HTML.
OLD_PAGE_HEADERS = SECURITY_HEADERS | {"Content-Security-Policy": SECURITY_HEADERS[
    "Content-Security-Policy"].replace("style-src 'self'", "style-src 'self' 'unsafe-inline'")}


class RateLimiter:
    """Token-bucket limiter for state-changing requests.

    A DoS guard against runaway local scripts/browser loops, NOT network
    authentication (that is the access token) and NOT a security boundary.
    A server started without one is unlimited."""

    def __init__(self, rate_per_min: float = 60.0, burst: int = 20):
        self.rate_per_s = float(rate_per_min) / 60.0
        self.burst = float(burst)
        self._tokens = float(burst)
        self._last = time.monotonic()
        self._lock = threading.Lock()

    def allow(self) -> bool:
        with self._lock:
            now = time.monotonic()
            self._tokens = min(self.burst,
                               self._tokens + (now - self._last) * self.rate_per_s)
            self._last = now
            if self._tokens >= 1.0:
                self._tokens -= 1.0
                return True
            return False


def host_allowed(headers: Mapping[str, str],
                 allowed_hosts: Collection[str] = frozenset()) -> bool:
    """Host allow-list for every route, including GET.

    This closes the read side of DNS-rebinding: a browser can reach loopback, but
    a rebound page sends its attacker-controlled Host header.
    """
    raw = (headers.get("Host") or "").strip()
    if raw.startswith("["):
        # F-02: bracketed IPv6 -- "[::1]" or "[::1]:8765". Splitting on the
        # last ":" first mangles the default-port form to ":".
        host = raw[1:raw.index("]")] if "]" in raw else ""
    else:
        host = raw.rsplit(":", 1)[0]
    # F-02 fix: require a non-empty Host header. HTTP/1.1 mandates it and
    # browsers always send it; allowing absent Host lets any HTTP/1.0-style
    # client bypass the DNS-rebinding guard entirely.
    return bool(host) and (host in LOOPBACK_HOSTS or host in allowed_hosts)
