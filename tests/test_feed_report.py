"""What people saw: the ads as they looked, and the posts around them."""

import json
from collections import Counter, defaultdict
from pathlib import Path

import pytest

from socio_sim.pictures.ask import Ask, fingerprint
from socio_sim.scenario import iter_controls
from socio_sim.scenario.feed import build_feed, cards_of
from socio_sim.scenario.report import Report, inputs, plan_hash
from tests.test_report import ROOT, report, small, told

#: A report as it was saved before posts, headlines and pictures existed.
OLD_REPORT = Path(__file__).parent / "data" / "trail_report_plan_3.json"
SHOE = {"name": "Shoe", "price_minor": 5000}
RIVAL = {"name": "Stride", "budget_minor": 100}


def card(**changes):
    return cards_of(small(**changes))[0]


# -- the ads as they looked --------------------------------------------------
def test_empty_fields_are_filled_with_facts_only():
    c = card()
    assert (c.by, c.headline, c.text, c.button, c.price_minor) == ("Shoe", "Shoe", "", "Shop now", 5000)
    assert c.whose == "yours" and c.labeled and c.ask == Ask(kind="ship", name="Shoe") and c.asked == fingerprint(c.ask)
    empty = card(business="  ", campaigns=[{"budget_minor": 1, "headline": " ", "text": "\n"}])
    assert (empty.by, empty.headline, empty.text) == ("Shoe", "Shoe", "")


def test_what_was_typed_is_shown():
    c = card(business="Hill & Co", ads={"label_ads": False}, products=[SHOE | {"looks": "a red shoe", "words": "Hill"}],
             campaigns=[{"budget_minor": 1, "headline": "Go far", "text": "Light and dry.", "button": "learn"}])
    assert (c.by, c.headline, c.text, c.button, c.labeled) == ("Hill & Co", "Go far", "Light and dry.", "Learn more", False)
    assert c.ask == Ask(kind="ship", name="Shoe", looks="a red shoe", words="Hill")


@pytest.mark.parametrize("kind, goal, button", [
    ("ship", "sales", "Shop now"), ("subscription", "known", "Sign up"), ("service", "sales", "Book now"),
    ("app", "sales", "Get the app"), ("service", "sign_ups", "Sign up")])
def test_the_button_fits_the_goal_and_the_product(kind, goal, button):
    assert card(goal=goal, products=[SHOE | {"kind": kind}]).button == button


def test_an_app_is_not_drawn_and_neither_is_a_rival_nobody_described():
    s = small(products=[SHOE | {"kind": "app"}], rivals=[RIVAL, RIVAL | {"sells": "blue shoes"}])
    app, unknown, described = cards_of(s)
    assert app.kind == "app" and app.ask is None and app.asked == ""
    assert unknown.whose == "rival" and unknown.ask is None and unknown.price_minor is None
    assert (unknown.by, unknown.headline, unknown.text, unknown.place) == ("Stride", "Stride", "", 0)
    assert described.place == 1 and described.ask.looks == "blue shoes"


def test_a_renamed_product_keeps_its_picture_name():
    kept = SHOE | {"picture": "abc-1"}
    assert card(products=[kept]).picture == card(products=[kept | {"name": "Boot"}]).picture == "abc-1"
    without = card().picture
    assert without == card().picture != card(products=[SHOE | {"name": "Boot"}]).picture
    with pytest.raises(ValueError):
        small(products=[SHOE | {"picture": "../x"}])


def test_an_unfinished_plan_shows_stand_ins():
    c = cards_of(small(rivals=[RIVAL]), {"products.0.name", "products.0.price_minor", "rivals.0.name"})
    assert (c[0].by, c[0].price_minor, c[0].ask, c[1].by) == ("Your product", None, None, "A rival")


def test_a_new_headline_is_still_the_same_plan():
    plain, dressed = small(rivals=[RIVAL]), small(
        business="Hill", rivals=[RIVAL | {"sells": "shoes", "picture": "r"}],
        products=[SHOE | {"kind": "service", "looks": "red", "words": "Hill", "picture": "p"}],
        campaigns=[{"budget_minor": 25_000, "weeks": 1, "headline": "New", "text": "New", "button": "shop"}])
    assert plan_hash(plain) == plan_hash(dressed) != plan_hash(small())


def test_plans_and_reports_from_before_open_unchanged():
    old = json.loads(OLD_REPORT.read_text(encoding="utf-8"))
    r = Report.model_validate(old)
    assert r.model_dump(mode="json")["scenario"] == old["scenario"]
    # Stored with each run, so that runs of one plan are found together.
    assert plan_hash(r.scenario) == "d77aa6e9fe087d6725297fbec91928ed2bd9be5a518a5110d3e42901f2bee138"


def test_what_the_results_rest_on_lists_no_looks():
    s = small(business="Hill", products=[SHOE | {"looks": "red"}], campaigns=[{"budget_minor": 1, "headline": "Go"}])
    looks = {c.label for _, c in iter_controls() if c.looks}
    assert len(looks) == 8 and not looks & {i.label for i in inputs(s)}


# -- the posts around them ---------------------------------------------------
def event(kind, by, item, hour=0, **data):
    return {"kind": kind, "actor_id": by, "content_id": item, "tick": hour, "data": data}


def post(item, by=0, media="text", harm=(), parent=None, stance=.5, topic=0, hour=0):
    return event("post", by, item, hour, topic=topic, stance=stance, media_type=media,
                 true_categories=list(harm), ai_generated=False, parent_id=parent)


def made_up(posts, views=(), cards=None, visits=(), **other):
    seen = [event("impression", by, item, hour, position=n) for n, (by, item, hour) in enumerate(views)]
    return build_feed(defaultdict(list, post=posts, impression=seen, **other), list(visits),
                      cards_of(small(rivals=[RIVAL])) if cards is None else cards)


def test_a_post_is_sampled_as_often_as_it_was_seen():
    """One post has half of all views, and so half of the 24 places before repeats are joined."""
    posts = [post(f"c{i}") for i in range(101)]
    views = [(p, "c100" if p % 2 else f"c{p // 2}", 0) for p in range(200)]
    feed = made_up(posts, views)
    keys = [x.post for x in feed.everyone]
    assert keys.count("c100") == 1 and len(set(keys)) == len(keys) == 13
    places = [(2 * i + 1) * 200 // 48 for i in range(24)]
    assert keys == list(dict.fromkeys(views[n][1] for n in places))
    assert feed.posts["c100"].saw == 100


def test_each_ad_is_in_it_once_and_yours_comes_second():
    posts = [post(f"c{i}") for i in range(24)]
    views = [(p, f"c{p}", 0) for p in range(24)]
    ads = [(1, "ad-r0-1", 0), (1, "ad-c0-2", 1), (2, "ad-c0-3", 1)]
    feed = made_up(posts, views + ads)
    assert [i for i, x in enumerate(feed.everyone) if x.card is not None] == [1, 14]
    assert [x.card for x in feed.everyone if x.card is not None] == [0, 1] and len(feed.everyone) == 26
    assert [x.card for x in made_up([], ads).everyone] == [0, 1]


def test_words_follow_topic_and_stance_and_a_share_repeats_the_first_post():
    said = json.loads((ROOT / "socio_sim/data/post_words.json").read_text(encoding="utf-8"))["topics"]
    posts = [post("c1", by=7, topic=1, media="image"), post("c2", by=8, topic=1, parent="c1"),
             post("c3", by=9, topic=1, parent="c2"), post("c4", topic=2, stance=-.1), post("c5", topic=2)]
    feed = made_up(posts, [(p, f"c{n}", 0) for n in range(1, 6) for p in range(30)])
    first, second, third, against, good = (feed.posts[f"c{n}"] for n in range(1, 6))
    photo = next(p for p in said["sports"]["photos"] if p["file"] == first.photo)
    assert first.words == photo["words"] and first.alt == photo["alt"]
    assert (second.words, second.photo, second.media, second.of, second.by) == (first.words, first.photo, "image", 7, 8)
    assert third.of == 7 and third.words == first.words and (first.shares, second.shares) == (1, 1)
    assert against.words in said["technology"]["against"] and good.words in said["technology"]["for"]
    assert good.photo is None


def test_nothing_is_said_twice_while_there_is_something_left_to_say():
    posts = [post(f"c{i}", media="image" if i % 2 else "text") for i in range(22)]
    feed = made_up(posts, [(0, f"c{i}", 0) for i in range(22)])
    texts = Counter(p.words for p in feed.posts.values() if p.media == "text")
    photos = Counter(p.photo for p in feed.posts.values() if p.media == "image")
    # 11 texts for 10 lines, and 11 photos for 6.
    assert sorted(texts.values()) == [1] * 9 + [2] and len(photos) == 6


def test_a_removed_post_says_when_and_harmful_ones_are_listed_most_seen_first():
    posts = [post("c1", harm=["ai_generated", "hate"]), post("c2", harm=["fraud"], media="image"), post("c3")]
    views = [(1, "c1", 3), (1, "c2", 3), (2, "c2", 4), (2, "c3", 4), (2, "c2", 5)]
    feed = made_up(posts, views, moderation=[event("moderation", -1, "c2", 9, outcome="removed"),
                                             event("moderation", -1, "c1", 5, action="escalate")])
    assert feed.harmful == ["c2", "c1"]
    c1, c2, c3 = (feed.posts[k] for k in ("c1", "c2", "c3"))
    assert (c1.harm, c1.removed, c1.words, c1.photo) == ("hate", None, None, None)
    assert (c2.harm, c2.removed, c2.saw, c2.words, c2.photo) == ("fraud", 9, 2, None, None)
    assert c3.harm is None and c3.words


def test_counts_are_those_of_the_run(trail, trail_run):
    log = trail_run[1].result.log
    assert 40 < len(trail.feed.posts) < 125
    for key, p in trail.feed.posts.items():
        assert p.likes == sum(e["content_id"] == key for e in log.by_kind("engagement"))
        assert p.saw == len({e["actor_id"] for e in log.by_kind("impression") if e["content_id"] == key}) > 0
        assert p.shares == sum(e["data"]["parent_id"] == key for e in log.by_kind("post"))
        written = next(e for e in log.by_kind("post") if e["content_id"] == key)
        assert (p.by, p.hour, p.topic) == (written["actor_id"], written["tick"], written["data"]["topic"])


def test_a_harmful_post_has_no_words_and_only_photo_and_video_posts_have_a_photo(trail):
    posts = trail.feed.posts.values()
    assert any(p.harm for p in posts) and any(p.photo for p in posts) and any(p.of is not None for p in posts)
    for p in posts:
        assert (p.words is None) == (p.harm is not None)
        assert (p.photo is not None) == (p.media != "text" and p.harm is None) == (p.alt is not None)


def test_a_visit_lists_everything_in_the_order_seen(trail, trail_run):
    seen = trail_run[1].result.log.by_kind("impression")
    assert len(trail.feed.visits) == len(trail.visits) == 3 and trail.feed.cards == cards_of(trail.scenario)
    for visit, shown in zip(trail.visits, trail.feed.visits, strict=True):
        assert len(shown) == min(visit.shown, 24)
        then = sorted((e for e in seen if (e["actor_id"], e["tick"]) == (visit.person, visit.hour)),
                      key=lambda e: e["data"]["position"])
        assert [x.post or "ad-c0" for x in shown] == [
            e["content_id"] if e["content_id"] in trail.feed.posts else e["content_id"].rpartition("-")[0]
            for e in then[:24]]
        assert any(x.card == 0 for x in shown)


def test_one_in_how_many_views_was_your_ad(trail, trail_run):
    assert trail.feed.views == len(trail_run[1].result.log.by_kind("impression"))
    yours = sum(trail.campaigns[0].exposure.seen)
    assert yours / trail.feed.views == pytest.approx(trail.shares.ads) and round(trail.feed.views / yours) == 33
    listed = {x.post for part in (trail.feed.everyone, *trail.feed.visits) for x in part if x.post} | set(trail.feed.harmful)
    assert listed == set(trail.feed.posts)


def test_the_feed_adds_less_than_60_kb(trail):
    assert len(trail.feed.model_dump_json()) < 60_000


def test_the_same_run_gives_the_same_feed(trail, trail_run):
    assert told(trail.scenario, trail_run).feed == trail.feed


def test_a_run_in_which_nobody_saw_an_ad_still_has_a_feed():
    r = report(small(campaigns=[{"budget_minor": 0, "weeks": 1}]), verify_replay=False)
    assert r.feed.everyone and r.feed.visits == [] and all(x.card is None for x in r.feed.everyone)
    assert [c.whose for c in r.feed.cards] == ["yours"]


def test_a_report_saved_by_plan_3_opens_without_a_feed():
    assert Report.model_validate_json(OLD_REPORT.read_text(encoding="utf-8")).feed is None
