"""What people saw: posts, and your ads and the rivals' as they looked.

The run decides who posted, about what, who saw it and who liked it. The words and
photos here are put to it afterwards, so none of them changes a result."""

from __future__ import annotations

import hashlib
import json
import zlib
from collections import Counter
from collections.abc import Container, Iterable
from functools import cache
from pathlib import Path
from typing import Literal, NamedTuple

from pydantic import BaseModel

from socio_sim.analytics.metrics import HARMFUL
from socio_sim.content.generate import TOPICS
from socio_sim.pictures.ask import Ask, fingerprint
from socio_sim.scenario.definition import BUTTONS, ProductKind, Scenario

MOST_SHOWN = 24                 # posts in each list
_WORDS = Path(__file__).parents[1] / "data" / "post_words.json"
_BUTTON = {"ship": "shop", "subscription": "sign_up", "service": "book", "app": "get_app"}


class Card(BaseModel):
    """One ad as it looks in a feed."""
    whose: Literal["yours", "rival"]
    place: int                      # in the list of campaigns or rivals
    by: str
    headline: str
    text: str
    button: str
    price_minor: int | None
    labeled: bool
    kind: ProductKind
    picture: str                    # the name its pictures are kept under
    ask: Ask | None                 # None: never drawn, or there is no description yet
    asked: str                      # fingerprint(ask), or ""


class Post(BaseModel):
    by: int                         # a person
    hour: int                       # from the start of the run
    topic: int
    media: Literal["text", "image", "video"]
    ai_made: bool
    harm: str | None
    removed: int | None             # the hour it was taken down
    likes: int                      # by the end of the run, like the next two
    shares: int
    saw: int                        # simulated people
    of: int | None                  # who wrote it, when this is a shared post
    words: str | None               # None for a harmful post
    photo: str | None
    alt: str | None


class Shown(BaseModel):
    """One of the two: a key of `posts`, or a place in `cards`."""
    post: str | None = None
    card: int | None = None


class Feed(BaseModel):
    views: int                      # of posts and ads, by the simulated people
    posts: dict[str, Post]
    cards: list[Card]               # yours first, then the rivals'
    everyone: list[Shown]           # a fair sample of all views of posts, with each ad once
    visits: list[list[Shown]]       # like `Report.visits`, with everything in them
    harmful: list[str]              # most seen first


class SeenBy(NamedTuple):
    """Whose visit to list, and when it was."""
    person: int
    hour: int


def cards_of(s: Scenario, missing: Container[str] = ()) -> list[Card]:
    """Yours first, one for each campaign. What was left empty is filled with facts only.
    `missing` are places in the file that have no value yet, such as "products.0.name"."""
    cards = []
    for i, c in enumerate(s.campaigns):
        at, p = f"products.{c.product}.", s.products[c.product]
        named = at + "name" not in missing
        name = p.name if named else "Your product"
        drawn = p.kind != "app" and (named or _typed(p.looks))
        cards.append(_card(
            "yours", i, by=_typed(s.business) or name, headline=_typed(c.headline) or name, text=_typed(c.text),
            button=c.button or ("sign_up" if s.goal == "sign_ups" else _BUTTON[p.kind]),
            price_minor=None if at + "price_minor" in missing else p.price_minor, labeled=s.ads.label_ads,
            kind=p.kind, picture=p.picture or _kept_under(p.name),
            ask=Ask(kind=p.kind, name=name, looks=p.looks, words=p.words) if drawn else None))
    for i, r in enumerate(s.rivals):
        name = "A rival" if f"rivals.{i}.name" in missing else r.name
        # Without a description there is only a name, and that may be a real brand.
        cards.append(_card(
            "rival", i, by=name, headline=name, text="", button="learn", price_minor=None, labeled=s.ads.label_ads,
            kind="ship", picture=r.picture or _kept_under(r.name),
            ask=Ask(kind="ship", name=name, looks=r.sells) if _typed(r.sells) else None))
    return cards


def _card(whose: str, place: int, *, button: str, ask: Ask | None, **fields) -> Card:
    return Card(whose=whose, place=place, button=BUTTONS[button], ask=ask,
                asked=fingerprint(ask) if ask else "", **fields)


def _typed(text: str | None) -> str:
    return (text or "").strip()


def _kept_under(name: str) -> str:
    """For a plan from before pictures had names."""
    return "n-" + hashlib.sha256(name.encode()).hexdigest()[:16]


def build_feed(events: dict[str, list[dict]], visits: Iterable[SeenBy], cards: list[Card]) -> Feed:
    posts = {e["content_id"]: e for e in events["post"]}
    ads = {f"ad-{'c' if c.whose == 'yours' else 'r'}{c.place}": i for i, c in enumerate(cards)}

    def shown(e: dict) -> Shown:
        item = e["content_id"]      # an ad is called "ad-c0-12": campaign, number
        return Shown(post=item) if item in posts else Shown(card=ads[item.rpartition("-")[0]])

    seen = [shown(e) for e in events["impression"]]
    views = [x.post for x in seen if x.post]
    # Even steps through all views in their order: a post seen by twice as many people is twice as
    # likely to be in it, and no chance is involved.
    sample = list(dict.fromkeys(
        views[(2 * i + 1) * len(views) // (2 * MOST_SHOWN)] for i in range(MOST_SHOWN))) if views else []
    ads_seen = sorted({x.card for x in seen if x.card is not None})
    # The first ad comes after the first post, the others at even steps.
    ranked = [(i, Shown(post=p)) for i, p in enumerate(sample)] + [
        (i * len(sample) / len(ads_seen) + .5, Shown(card=ad)) for i, ad in enumerate(ads_seen)]
    everyone = [x for _, x in sorted(ranked, key=lambda r: r[0])]

    wanted = {(v.person, v.hour): [] for v in visits}
    for e in events["impression"]:
        if (e["actor_id"], e["tick"]) in wanted:
            wanted[e["actor_id"], e["tick"]].append(e)
    lists = [[shown(e) for e in sorted(found, key=lambda e: e["data"]["position"])[:MOST_SHOWN]]
             for found in wanted.values()]

    people = Counter(item for item, _ in {(e["content_id"], e["actor_id"]) for e in events["impression"]})
    harmful = sorted((k for k, e in posts.items() if _harm(e) and people[k]), key=lambda k: -people[k])[:MOST_SHOWN]
    listed = dict.fromkeys([*sample, *(x.post for one in lists for x in one if x.post), *harmful])
    return Feed(views=len(seen), posts=_posts(events, posts, listed, people), cards=cards, everyone=everyone,
                visits=lists, harmful=harmful)


def _posts(events: dict, posts: dict[str, dict], listed: Iterable[str], people: Counter) -> dict[str, Post]:
    likes = Counter(e["content_id"] for e in events["engagement"])
    shares = Counter(e["data"]["parent_id"] for e in posts.values())
    removed = {}
    for e in events["moderation"]:
        if e["data"].get("action") == "remove" or e["data"].get("outcome") == "removed":
            removed.setdefault(e["content_id"], e["tick"])
    said, used = {}, set()          # the words of each first post, and the lines taken so far

    def first(key: str) -> str:
        while parent := posts[key]["data"]["parent_id"]:
            key = parent
        return key

    def one(key: str) -> Post:
        start = first(key)
        d, harm = posts[start]["data"], _harm(posts[key])
        if harm is None and start not in said:
            said[start] = _say(start, d, used)
        words, photo, alt = (None, None, None) if harm else said[start]
        return Post(
            by=posts[key]["actor_id"], hour=posts[key]["tick"], topic=d["topic"], media=d["media_type"],
            ai_made=d["ai_generated"], harm=harm, removed=removed.get(key), likes=likes[key], shares=shares[key],
            saw=people[key], of=None if key == start else posts[start]["actor_id"], words=words, photo=photo, alt=alt)

    return {key: one(key) for key in listed}


def _harm(post: dict) -> str | None:
    return next((x for x in post["data"]["true_categories"] if x in HARMFUL), None)


@cache
def _lines() -> dict:
    return json.loads(_WORDS.read_text(encoding="utf-8"))["topics"]


def _say(key: str, d: dict, used: set[str]) -> tuple[str, str | None, str | None]:
    """Words, photo and its description. The same post always starts at the same line, and
    takes the next one if that is already in this feed."""
    topic = _lines()[TOPICS[d["topic"]]]
    lines = [(p["words"], p["file"], p["alt"]) for p in topic["photos"]] if d["media_type"] != "text" else [
        (line, None, None) for line in topic["for" if d["stance"] >= 0 else "against"]]
    start = zlib.crc32(key.encode()) % len(lines)
    turned = lines[start:] + lines[:start]
    line = next((x for x in turned if x[0] not in used), turned[0])
    used.add(line[0])
    return line
