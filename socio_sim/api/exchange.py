"""The one request SocioSim ever makes to another computer: today's exchange rate,
when the user presses the button for it."""

from __future__ import annotations

import re
import time
from datetime import date
from decimal import Context, Decimal
from http.client import HTTPException, HTTPSConnection

from socio_sim.api.models import Rate

_HOST, _PATH = "www.ecb.europa.eu", "/stats/eurofxref/eurofxref-daily.xml"
_SECONDS = 10
_MOST_BYTES = 200_000
_DAY = re.compile(r"""<Cube time=['"](\d{4}-\d\d-\d\d)['"]""")
_RATE = re.compile(r"""<Cube currency=['"]([A-Z]{3})['"] rate=['"](\d{1,9}(?:\.\d{1,9})?)['"]""")


class RateUnavailable(Exception):
    """Its text is for the user."""


def fetch_rate(base: str, quote: str) -> Rate:
    """How much of `quote` one `base` buys, from the European Central Bank."""
    try:
        text = _download()
        day = date.fromisoformat(_DAY.search(text)[1])
        # How much one euro buys.
        per_euro = {"EUR": Decimal(1)} | {c: Decimal(r) for c, r in _RATE.findall(text)}
        if not all(per_euro.values()):
            raise ValueError("a rate of zero")
    except (OSError, HTTPException, TypeError, ValueError) as why:  # TypeError: no day in it
        raise RateUnavailable("SocioSim couldn't get a rate from the European Central Bank. "
                              "Check your connection, or type a rate.") from why
    for currency in (base, quote):
        if currency not in per_euro:
            raise RateUnavailable(
                f"The European Central Bank has no rate for {currency}. Type one instead.")
    value = Context(prec=6).divide(per_euro[quote], per_euro[base])
    return Rate(value=f"{value:f}", as_of=day, source="ECB")


def _download() -> str:
    """This one address only: http.client does not follow an answer that points elsewhere."""
    until = time.monotonic() + _SECONDS
    connection = HTTPSConnection(_HOST, timeout=_SECONDS)
    try:
        connection.request("GET", _PATH)
        answer = connection.getresponse()
        if answer.status != 200:
            raise ValueError(f"answered {answer.status}")
        body = b""
        while part := answer.read1(65_536):
            body += part
            if len(body) > _MOST_BYTES or time.monotonic() > until:
                raise ValueError("too long")
        return body.decode()
    finally:
        connection.close()
