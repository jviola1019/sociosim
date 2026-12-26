"""What a picture should show, and the words that ask the drawing program for it."""

from __future__ import annotations

import hashlib
import json
import unicodedata
from typing import Literal

from pydantic import BaseModel

_START = {
    "ship": "{it}",
    "subscription": "What one delivery contains: {it}",
    "service": "A tidy place where this is done, without people: {it}",
}
_UNBRANDED = {
    "ship": "Smooth unbranded solid-color surfaces.",
    "subscription": "Smooth unbranded solid-color surfaces.",
    "service": "Plain and unbranded.",
}
_END = ("The clear main subject, shown whole. "
        "Realistic commercial product photography, soft light, sharp focus.")
_SIGNS = ("Cc", "Cf", "Ps", "Pe", "Pi", "Pf")       # control characters, brackets and quotes


class Ask(BaseModel):
    kind: Literal["ship", "subscription", "service", "app"]
    name: str
    looks: str | None = None
    words: str | None = None            # to be printed on it


def plain(text: str | None) -> str:
    """Without the signs that the drawing program reads as commands, such as <lora:…> and (word:1.2)."""
    kept = "".join(" " if c in '<>\\"' or (c not in "'’" and unicodedata.category(c) in _SIGNS) else c
                   for c in text or "")
    return " ".join(kept.split()).strip(" .")


def prompt(ask: Ask) -> str:
    if ask.kind not in _START:
        raise ValueError("an app is shown as its name, never drawn")
    start = _START[ask.kind].format(it=plain(ask.looks) or plain(ask.name))
    if words := plain(ask.words):
        return f'{start}, with the words "{words}" printed on it. Otherwise plain and unbranded. {_END}'
    return f"{start}. {_UNBRANDED[ask.kind]} {_END}"


def fingerprint(ask: Ask) -> str:
    """The same for every request that would be drawn the same way."""
    same = [ask.kind, plain(ask.looks) or plain(ask.name), plain(ask.words)]
    return hashlib.sha256(json.dumps(same).encode()).hexdigest()[:16]
