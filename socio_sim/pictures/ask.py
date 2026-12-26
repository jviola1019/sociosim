"""What a picture should show, and the words that ask the drawing program for it."""

from __future__ import annotations

import hashlib
import json
import unicodedata
from typing import Literal

from pydantic import BaseModel, Field

_START = {
    "ship": "{it}",
    "subscription": "What one delivery contains: {it}",
    "service": "The place where this is done, ready for the next customer, nobody in view: {it}",
}
_UNBRANDED = {
    "ship": "An original design by a small maker, in its usual colors, with plain unprinted surfaces.",
    "subscription": "In its usual colors, with plain unprinted surfaces.",
    "service": "In its usual colors, with plain unprinted walls and tools.",
}
_PRODUCT = ("The clear main subject, shown whole. "
            "Realistic commercial product photography, soft light, sharp focus.")
_END = {"ship": _PRODUCT, "subscription": _PRODUCT,
        "service": "A wide view of the whole scene, with what is used for it. "
                   "Realistic commercial photography, natural light, sharp focus."}
_SIGNS = ("Cc", "Cf", "Ps", "Pe", "Pi", "Pf")       # control characters, brackets and quotes


class Ask(BaseModel):
    kind: Literal["ship", "subscription", "service"]
    name: str = Field(max_length=200)
    looks: str | None = Field(None, max_length=200)
    words: str | None = Field(None, max_length=40)      # to be printed on it


def plain(text: str | None) -> str:
    """Without the signs that the drawing program reads as commands, such as <lora:…> and (word:1.2)."""
    kept = "".join(" " if c in '<>\\"' or (c not in "'’" and unicodedata.category(c) in _SIGNS) else c
                   for c in text or "")
    return " ".join(kept.split()).strip(" .")


def prompt(ask: Ask) -> str:
    start = _START[ask.kind].format(it=plain(ask.looks) or plain(ask.name))
    if words := plain(ask.words):
        return (f'{start}, with the words "{words}" printed on it in large level letters. '
                f"Otherwise plain and unprinted. {_END[ask.kind]}")
    return f"{start}. {_UNBRANDED[ask.kind]} {_END[ask.kind]}"


def scene_prompt(where: str) -> str:
    """For a new scene around a photo of the product."""
    return (f"Place this exact product {plain(where)}. Keep its shape, colors, materials and lettering exactly "
            "as in the photo. Realistic commercial product photography, soft light, sharp focus.")


def fingerprint(ask: Ask) -> str:
    """The same for every request that would be drawn the same way."""
    same = [ask.kind, plain(ask.looks) or plain(ask.name), plain(ask.words)]
    return hashlib.sha256(json.dumps(same).encode()).hexdigest()[:16]
