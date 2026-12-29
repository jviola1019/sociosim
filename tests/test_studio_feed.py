"""Feed: what people saw, post by post, and the run day by day."""

import re

import pytest

from socio_sim.pictures.ask import Ask, fingerprint
from tests.studio import Painter, accessible, trail, trail_report
from tests.test_studio_setup import heading
from tests.test_studio_summary import result, two_campaigns

expect = pytest.importorskip("playwright.sync_api", reason="playwright not installed").expect

SEEN_BY = "Three in four people who saw the ad had seen it by day 6"
AGES = ["18 to 24", "25 to 34", "35 to 49", "50 to 64", "65 and over"]


@pytest.fixture
def live(start):
    return start(painter=Painter())


def posts(studio, report=None, **options):
    return result(studio, report, tab="feed", **options)


def feed(studio, report=None, **options):
    """Day by day."""
    page = posts(studio, report, **options)
    page.get_by_role("radio", name="Day by day").check()
    return page


def days(page):
    return page.get_by_role("slider", name="Day")


def go_to(page, day):
    days(page).fill(str(day))


def now(page):
    return int(days(page).input_value())


def figures(page):
    return page.locator(".play dd").all_inner_texts()


def table(page):
    return page.locator(".byage tbody tr").evaluate_all(
        "all => all.map(r => [...r.cells].map(c => c.innerText.trim()).filter(Boolean))")


def on(*days_with_ads, views=1_000):
    """The stored run as if its ads were seen on these days only (1 is the first)."""
    x = trail_report()["campaigns"][0]["exposure"]
    first = days_with_ads[0]
    return x | {
        "views": [views if d in days_with_ads else 0 for d in range(1, 29)],
        "first": [views if d == first else 0 for d in range(1, 29)],
        "most_by_day": first, "repeats_after": 1.0 if len(days_with_ads) > 1 else None}


# -- the posts

EVERYONE = 25                                           # what the stored run's list for everyone has


def dressed(report=None, **card):
    """The stored run with another ad in its feed, for a product without a picture."""
    report = report or trail_report()
    ask = Ask(kind="ship", name="Trail shoe")
    report["feed"]["cards"][0].update({"picture": "shoe", "ask": ask.model_dump(), "asked": fingerprint(ask)} | card)
    return report


def with_rival(report):
    """The same, and a rival's ad after its last post."""
    report["scenario"]["rivals"] = [{"name": "Peak & Co", "budget_minor": 100_000}]
    mine = report["feed"]["cards"][0]
    report["feed"]["cards"].append(mine | {
        "whose": "rival", "by": "Peak & Co", "headline": "Peak & Co", "text": "", "button": "Learn more",
        "price_minor": None, "picture": "peak", "ask": None, "asked": ""})
    report["feed"]["everyone"].append({"post": None, "card": 1})
    return report


def draw(studio, name="Trail shoe"):
    studio.live.ok("POST", "/api/pictures/of/shoe/draw", {"kind": "ship", "name": name})


def only(page, name):
    page.get_by_role("group", name="Show only").get_by_role("radio", name=name).check()


def test_the_feed_shows_posts_photos_and_each_ad_once(studio):
    page, feed = posts(studio), trail_report()["feed"]
    heading(page, "Your ad was 1 in 33 of everything people saw")
    cards, more = page.locator(".posts > li"), page.get_by_role("button", name="Show more")
    expect(cards).to_have_count(9)
    more.click()
    expect(cards).to_have_count(18)
    more.click()
    expect(cards).to_have_count(EVERYONE)
    expect(more).to_have_count(0)
    expect(page.locator(".post.ad")).to_have_count(1)
    expect(cards.nth(1)).to_have_text(re.compile(
        r"^TTrail shoeSponsoredMade for muddy trails\$129Shop nowA light shoe with deep grip, .*"
        r"Your ad\. 93% of the people who could see it did, about 16 times each\.Change picture of Trail shoe$"))
    for at, shown in enumerate(feed["everyone"]):
        if shown["post"]:
            post = feed["posts"][shown["post"]]
            if post["harm"] is None:
                expect(cards.nth(at).locator(".says")).to_have_text(post["words"])
                expect(cards.nth(at).locator(".counts")).to_contain_text(f"Seen by {post['saw']} of 300")
    photos = page.locator(".posts img")
    assert photos.count() > 3
    for photo in photos.all():
        photo.scroll_into_view_if_needed()
        assert len(photo.get_attribute("alt")) > 10
        page.wait_for_function("(img) => img.complete && img.naturalWidth > 500", arg=photo.element_handle())


def test_a_visit_shows_what_that_person_saw_in_order(studio):
    page, feed = posts(studio), trail_report()["feed"]
    asked = page.get_by_role("group", name="Whose feed?").get_by_role("radio")
    expect(asked).to_have_count(4)
    expect(asked.first).to_be_checked()
    expect(page.locator(".asks")).to_contain_text("A fair sample of all 121,451 views, with each ad once.")
    page.get_by_role("radio", name="Person 10, day 3").check()
    page.get_by_role("button", name="Show more").click()
    page.get_by_role("button", name="Show more").click()
    names = page.locator(".posts > li").evaluate_all("all => all.map(li => li.querySelector('b').textContent)")
    assert names == ["Trail shoe" if x["post"] is None
                     else "Covered: " + {"adult": "adult content", "hate": "hate", "misinfo": "false claims",
                                         "illegal_goods": "illegal goods"}[h] if (h := feed["posts"][x["post"]]["harm"])
                     else f"Person {feed['posts'][x['post']]['by']}" for x in feed["visits"][0]]
    page.get_by_role("radio", name="Person 3, day 1").check()
    expect(page.locator(".posts > li")).to_have_count(1)
    expect(page.locator(".asks")).to_contain_text("50 to 64, follows technology most. Saw 112 ads, the most of anyone.")


def test_an_ad_that_comes_again_is_one_line_and_a_shared_post_names_both(studio):
    report = dressed()
    mine, feed = {"post": None, "card": 0}, report["feed"]
    shared = next(k for k, p in feed["posts"].items() if p["of"] is not None and not p["harm"])
    feed["posts"][shared].update(by=5, of=27, hour=26, ai_made=False)
    feed["visits"][0] = [mine, {"post": shared, "card": None}, mine]
    report["visits"][0]["shown"] = 30
    page = posts(studio, report)
    page.get_by_role("radio", name="Person 10, day 3").check()
    expect(page.locator(".posts > li")).to_have_count(3)
    expect(page.locator(".post.ad")).to_have_count(1)
    expect(page.locator(".posts > li").nth(2)).to_have_text("Trail shoe again, sponsored")
    expect(page.locator(".posts > li").nth(1)).to_contain_text("Person 5Shared this on day 2, 02:00Person 27")
    expect(page.get_by_text("These are the first 3 of 30 in this visit.")).to_be_visible()


def test_harmful_posts_are_covered_and_have_no_words(studio):
    report = trail_report()
    feed = report["feed"]
    first, second = (feed["posts"][k] for k in feed["harmful"][:2])
    first.update(harm="fraud", saw=18, removed=130)
    second.update(harm="self_harm", saw=1, removed=None)
    page = posts(studio, report)
    only(page, "Harmful posts")
    cards = page.locator(".posts > li")
    expect(cards).to_have_count(min(9, len(feed["harmful"])))
    assert page.locator(".posts .covered").count() == cards.count() and page.locator(".posts img, .says").count() == 0
    why = "Marked as harmful in the simulation, so SocioSim writes no words for it. Seen by "
    expect(cards.nth(0)).to_have_text(f"Covered: scams{why}18 of 300 before it was removed on day 6, 10:00.")
    expect(cards.nth(1)).to_have_text(f"Covered: self-harm{why}1 of 300, and never removed.")


def test_show_only_ads_and_harmful_posts(studio):
    report = with_rival(dressed(labeled=False))
    page = posts(studio, report)
    heading(page, "Your ad was 1 in 33 of everything people saw")
    only(page, "Ads")
    cards = page.locator(".posts > li")
    expect(cards).to_have_count(2)
    expect(cards.nth(0)).to_contain_text("Not labeled as an ad")
    expect(cards.nth(1)).to_contain_text("Peak & CoA rival's adLearn more")
    expect(cards.nth(1)).not_to_contain_text("Your ad")
    page.get_by_role("radio", name="Person 3, day 1").check()       # the choice stays, for the feed that is shown
    expect(cards).to_have_count(1)
    only(page, "Harmful posts")
    expect(page.locator(".rail-side + div")).to_have_text("There are none in this visit.")
    page.get_by_role("radio", name="Everyone").check()
    expect(page.locator(".covered").first).to_be_visible()


@pytest.mark.parametrize("name", [
    "Trail shoe", "All-weather trail running shoe with a deep rubber sole, reflective laces and a spare pair of insoles!",
    "全天候越野跑鞋" * 14 + "鞋鞋", "<b>Shoe</b>", "Donaudampfschifffahrtsgesellschaftskapitänsmütze"])
@pytest.mark.parametrize("width", [1280, 320])
def test_without_a_picture_the_name_is_set_large_and_fits(studio, name, width):
    ask = {"kind": "ship", "name": name, "looks": None, "words": None}
    page = posts(studio, dressed(by=name, headline=name, ask=ask), width=width)
    large = page.locator(".typeset b")
    expect(large).to_have_text(name)
    box = page.locator(".post.ad .pic").bounding_box()
    text = large.evaluate("""e => { const r = document.createRange(); r.selectNodeContents(e);
        const b = r.getBoundingClientRect(); return [b.left, b.top, b.right, b.bottom, parseFloat(getComputedStyle(e).fontSize)]; }""")
    assert box["x"] < text[0] and text[2] < box["x"] + box["width"]
    assert box["y"] < text[1] and text[3] < box["y"] + box["height"]
    assert text[4] >= (18 if width == 320 else 28)
    accessible(page)


def test_an_app_is_a_phone_with_real_text(studio):
    page = posts(studio, dressed(by="Budget Buddy", headline="Know where it went", button="Get the app",
                                 kind="app", ask=None, asked=""))
    expect(page.locator(".phone")).to_have_text("Budget BuddyKnow where it wentGet the app")
    accessible(page)


def test_a_picture_that_is_being_drawn_is_announced_when_it_is_ready(studio):
    painter = studio.live.painter
    painter.go.clear()
    draw(studio)
    page = posts(studio, dressed(), still=False)
    ad = page.locator(".post.ad .pic")
    expect(ad).to_have_text("$129Trail shoeDrawing a picture")
    painter.go.set()
    expect(ad).to_have_text("$129Trail shoeA picture is ready")
    expect(page.get_by_role("button", name="Look at the picture of Trail shoe")).to_be_visible()
    asked = []
    page.on("request", lambda r: asked.append(r.url) if "/api/pictures/" in r.url else None)
    page.wait_for_timeout(2600)
    assert asked == []                                              # nothing is being drawn, so it stops asking


def test_your_own_photo_is_called_that(studio):
    from tests.test_studio_pictures_api import photo
    kept = studio.live.ok("POST", "/api/pictures/of/shoe/own", {"image": photo()})
    studio.live.ok("PUT", "/api/pictures/of/shoe", {"show": kept["id"]})
    page = posts(studio, dressed(), still=False)
    expect(page.get_by_role("img", name="Your photo of Trail shoe")).to_be_visible()
    expect(page.locator(".post.ad .fresh")).to_have_count(0)        # it was there before, so it doesn't move


def test_day_by_day_is_still_there(studio):
    page = posts(studio)
    view = page.get_by_role("group", name="Show", exact=True)
    expect(view.get_by_role("radio")).to_have_count(2)
    view.get_by_role("radio", name="The posts").focus()
    page.keyboard.press("ArrowRight")
    heading(page, SEEN_BY)
    expect(view.get_by_role("radio", name="Day by day")).to_be_focused()
    page.get_by_role("link", name="Summary").click()
    page.locator(".figures").wait_for()
    page.get_by_role("link", name="Feed").click()
    heading(page, SEEN_BY)                                          # the choice stays while the run is open


def test_more_posts_are_reached_by_keyboard(studio):
    page = posts(studio)
    page.get_by_role("button", name="Show more").press("Enter")
    expect(page.locator(".posts > li").nth(9)).to_be_focused()


def test_a_run_saved_before_posts_were_kept(studio):
    page = posts(studio, trail_report() | {"feed": None})
    heading(page, "What people saw")
    expect(page.locator(".lede")).to_have_text(
        "This run was saved before SocioSim kept the posts. Run it again to see them.")
    expect(page.get_by_role("button", name="Edit and run again")).to_be_visible()
    expect(page.locator(".posts, .asks")).to_have_count(0)
    page.get_by_role("radio", name="Day by day").check()
    heading(page, SEEN_BY)


def test_a_run_in_which_nobody_saw_your_ad(studio):
    report = nobody(trail(ran={"views": 0, "spend_minor": 0, "clicks": 0})) | {"visits": [], "saw": 0}
    feed = report["feed"]
    feed.update(visits=[], everyone=[x for x in feed["everyone"] if x["post"]])
    page = posts(studio, report)
    heading(page, "What people saw")
    expect(page.locator(".lead")).to_contain_text("Nobody saw your ad.")
    expect(page.locator(".lead")).to_contain_text("below the market price")
    expect(page.get_by_role("group", name="Whose feed?")).to_have_count(0)      # there is only one
    only(page, "Ads")
    expect(page.locator(".rail-side + div")).to_have_text("Nobody saw an ad.")


def test_a_run_without_photos_and_one_without_posts(studio):
    report = trail_report()
    for post in report["feed"]["posts"].values():
        post.update(media="text", photo=None, alt=None)
    page = posts(studio, report)
    expect(page.locator(".post").first).to_be_visible()
    assert page.locator(".post:not(.ad) .pic").count() == 0
    studio.live.store.delete_run("trail")
    studio.live.store.purge(-1)
    report["feed"].update(posts={}, everyone=[], visits=[], harmful=[])
    page = posts(studio, report | {"visits": []})
    expect(page.locator(".rail-side + div")).to_have_text("Nobody posted anything.")


def test_two_campaigns_are_counted_together(studio):
    report = two_campaigns()
    report["feed"]["cards"].append(report["feed"]["cards"][0] | {"place": 1, "by": "Sock", "picture": "sock"})
    report["feed"]["everyone"].append({"post": None, "card": 1})
    page = posts(studio, report)
    heading(page, "Your ads were 1 in 16 of everything people saw")
    only(page, "Ads")
    expect(page.locator(".post.ad")).to_have_count(2)


@pytest.mark.parametrize("theme, width", [("light", 1440), ("dark", 1440), ("light", 768), ("dark", 390), ("light", 320)])
def test_the_posts_are_accessible_and_fit(studio, theme, width):
    page = posts(studio, with_rival(dressed()), theme=theme, width=width)
    page.get_by_role("button", name="Show more").click()
    accessible(page)
    only(page, "Harmful posts")
    accessible(page)
    only(page, "Everything")
    page.evaluate("document.documentElement.style.fontSize = '200%'")
    accessible(page)


# -- the replay

def test_heading_names_the_day_three_in_four_had_seen_it(studio):
    page = feed(studio)
    heading(page, SEEN_BY)
    expect(page.locator(".lede")).to_have_text(
        "From then on, 98 of 100 views went to someone who had already seen it. "
        "Play the four weeks, or drag to any day.")


@pytest.mark.parametrize("day", [1, 14, 28])
def test_the_day_slider_moves_every_part_together(studio, day):
    report = trail_report()
    c = report["campaigns"][0]
    x, i = c["exposure"], day - 1
    page = feed(studio)
    assert now(page) == 28
    go_to(page, day)
    expect(page.locator(".when")).to_have_text(f"Day {day}of 28")
    so_far = sum(x["views"][:day])
    sales = c["verdict"]["expected"]["sales"] * so_far / c["views"]
    assert figures(page) == [f"{so_far:,}", f"${sum(x['spend_minor'][:day]) / 100:,.0f}",
                             f"{sales:,.{1 if sales < 10 else 0}f}"]
    expect(page.get_by_role("heading", name=f"{sum(x['first'][:day]):,} people had seen the ad by day {day}")).to_be_visible()
    again = 100 - round(100 * x["first"][i] / x["views"][i])
    expect(page.get_by_role("heading", name=f"On day {day}, {again} of 100 views were repeats")).to_be_visible()
    saw, seen, could = x["saw_by_age"][i], x["views_by_age"][i], x["could_by_age"]
    assert table(page) == [
        [age, f"{saw[a] / could[a]:.0%}", f"{seen[a] / could[a]:.1f}", f"{seen[a] / sum(seen):.0%}"]
        for a, age in enumerate(AGES, start=1)]
    assert page.locator(".cols .now").count() == 1
    assert page.locator(".cols > :not(.later)").count() == day
    assert page.locator(".heat").first.locator(":scope > :not(.later)").count() == day


def test_the_last_day_is_what_summary_says(studio):
    page = feed(studio)
    assert figures(page) == ["620,000", "$4,999", "196"]
    expect(page.get_by_role("heading", name="38,000 people had seen the ad by day 28")).to_be_visible()
    expect(page.locator(".reach")).to_contain_text("Everyone who could see it: 40,833")
    expect(page.get_by_text("Expected sales are spread evenly over the views")).to_be_visible()


def test_the_mark_stands_on_the_line(studio):
    """The dot is where the line is on that day, and the line ends there."""
    page = feed(studio)
    for day in (1, 9, 28):
        go_to(page, day)
        dot = page.locator(".reach .cur circle").bounding_box()
        x, y = page.locator(".reach .ghost").evaluate(
            """(line, i) => { const p = line.points ? line.points[i] : null, m = line.getScreenCTM();
                return [p.x * m.a + m.e, p.y * m.d + m.f]; }""", day)
        assert dot["x"] + dot["width"] / 2 == pytest.approx(x, abs=1)
        assert dot["y"] + dot["height"] / 2 == pytest.approx(y, abs=1)
        cut = page.locator(".reach rect").evaluate(          # it is never drawn, so it has no box
            "e => e.ownerSVGElement.getBoundingClientRect().x + new DOMMatrix(getComputedStyle(e).transform).a * e.width.baseVal.value")
        assert cut == pytest.approx(x, abs=1)


@pytest.mark.parametrize("width", [1280, 1024, 390, 320])
def test_nothing_shifts_while_the_days_pass(studio, width):
    report = trail(ran={"views": 124_000_000, "spend_minor": 99_984_600})
    x = report["campaigns"][0]["exposure"]
    x.update({k: [200 * n for n in x[k]] for k in ("views", "first", "spend_minor")})
    page = feed(studio, report, width=width)
    parts = [".scrub", ".play dl > :nth-child(2)", ".reach", ".cols", ".byage", ".byage th:nth-child(4)"]
    where = "all => all.map(s => { const b = document.querySelector(s).getBoundingClientRect(); return [s, b.x, b.y + scrollY, b.width]; })"
    end = page.evaluate(where, parts)
    for day in (1, 2, 9, 10, 13, 27):
        go_to(page, day)
        assert page.evaluate(where, parts) == end, f"day {day}"


def test_the_handle_covers_its_day(studio):
    page = feed(studio)
    boxes = [page.locator(at).bounding_box() for at in (".scrub", ".scrub input")]
    assert boxes[0] == boxes[1]


def test_every_day_as_a_table(studio):
    x = trail_report()["campaigns"][0]["exposure"]
    page = feed(studio)
    page.get_by_text("Show as a table").click()
    rows = page.locator(".as-table tbody tr")
    expect(rows).to_have_count(28)
    expect(rows.nth(1).locator("th, td")).to_have_text(
        ["2", f"{sum(x['first'][:2]):,}", f"{x['views'][1]:,}", f"{x['first'][1]:,}", f"${x['spend_minor'][1] / 100:,.0f}"])


def test_replay_plays_pauses_and_stops_at_the_end(studio):
    page = feed(studio)
    play = page.get_by_role("button", name="Play the four weeks")
    play.click()                                        # from the last day it starts again at the first
    page.wait_for_function("() => { const d = +document.querySelector('.play input').value; return d > 2 && d < 20; }")
    page.get_by_role("button", name="Pause").click()
    stopped = now(page)
    assert 2 < stopped < 28
    page.wait_for_timeout(700)
    assert now(page) == stopped
    go_to(page, 25)
    play.click()                                        # and from any other day it goes on
    page.wait_for_function("() => +document.querySelector('.play input').value === 28")
    expect(play).to_be_visible()


def test_dragging_and_choosing_stop_the_replay(studio):
    page = feed(studio)
    page.get_by_role("button", name="Play the four weeks").click()
    go_to(page, 12)
    expect(page.get_by_role("button", name="Play the four weeks")).to_be_visible()
    page.wait_for_timeout(600)
    assert now(page) == 12


def test_nothing_starts_by_itself_with_reduced_motion(studio):
    page = feed(studio)
    page.wait_for_timeout(1500)
    assert now(page) == 28
    expect(page.get_by_role("button", name="Play the four weeks")).to_be_visible()


def test_the_replay_opens_by_itself_once(studio):
    page = feed(studio, still=False)
    page.get_by_role("button", name="Pause").wait_for()
    page.wait_for_function("() => +document.querySelector('.play input').value === 3")
    page.get_by_role("button", name="Pause").click()
    page.get_by_role("link", name="Summary").click()
    page.locator(".figures").wait_for()
    page.get_by_role("link", name="Feed").click()
    heading(page, SEEN_BY)
    page.wait_for_timeout(1500)
    assert now(page) == 28


def test_whoever_acts_first_is_not_interrupted(studio):
    page = feed(studio, still=False)
    go_to(page, 9)
    page.wait_for_timeout(1500)
    assert now(page) == 9


# -- other runs

def test_a_long_plan_says_the_rest_is_scaled_up(studio):
    report = trail(campaign={"weeks": 12, "budget_minor": 1_500_000},
                   ran={"views": 1_860_000, "spend_minor": 1_499_769, "clicks": 11_751}) | {"weeks": 12}
    page = feed(studio, report)
    heading(page, SEEN_BY)
    expect(page.locator(".lede")).to_contain_text(
        "These are the first four of 12 weeks. The rest was not simulated but scaled up from them.")
    views, _, sales = figures(page)
    assert views == "620,000"                           # of the weeks that are shown
    assert float(sales) == pytest.approx(report["campaigns"][0]["verdict"]["expected"]["sales"] / 3, abs=1)


@pytest.mark.parametrize("exposure, says, more", [
    (on(3), "The ads ran on day 3 only", "Nobody saw them on any other day."),
    (on(1, 2), "Three in four people who saw the ad had seen it by the end of day 1", "From then on, 100 of 100 views"),
    (on(28) | {"views": [0] * 26 + [500, 500], "first": [0] * 26 + [100, 400]},
     "Three in four people who saw the ad had seen it by day 28", "Play the four weeks")])
def test_ads_on_few_days(studio, exposure, says, more):
    page = feed(studio, trail(ran={"exposure": exposure}))
    heading(page, says)
    expect(page.locator(".lede")).to_contain_text(more)
    go_to(page, 14)
    expect(page.locator(".pair h2").nth(1)).to_have_text("Nobody saw the ad on day 14")


def nobody(report, i=0):
    """The stored run as if this campaign's ads were never shown."""
    c = report["campaigns"][i]
    people, x = len(c["exposure"]["seen"]), c["exposure"]
    x.update(seen=[0] * people, clicked=[0] * people, bought=[0] * people, views=[0] * 28, first=[0] * 28,
             spend_minor=[0] * 28, saw_by_age=[[0] * 6] * 28, views_by_age=[[0] * 6] * 28,
             most_by_day=None, repeats_after=None, group=["none" if g == "saw" else g for g in x["group"]])
    c.update(views=0, spend_minor=0, saw=0, why_no_views="highest price below the market")
    return report


def test_feed_without_ads(studio):
    page = feed(studio, nobody(trail(ran={"views": 0, "spend_minor": 0, "clicks": 0})) | {"visits": [], "saw": 0})
    heading(page, "The ads did not run")
    expect(page.locator(".lede")).to_contain_text("below the market price")
    for part in (".play", ".reach", ".byage"):
        expect(page.locator(part)).to_have_count(0)


def test_feed_with_two_campaigns(studio):
    page = feed(studio, nobody(two_campaigns(), 1))
    heading(page, SEEN_BY)
    asked = page.get_by_role("group", name="Campaign")
    expect(asked.get_by_role("radio")).to_have_count(2)
    expect(asked.get_by_role("radio", name="Campaign 1, Trail shoe")).to_be_checked()
    asked.get_by_role("radio", name="Campaign 2, Sock").check()
    heading(page, "The ads did not run")
    expect(page.locator(".play")).to_have_count(0)
    above, below = page.locator(".lead .btn").first.bounding_box(), page.locator("fieldset").first.bounding_box()
    assert below["y"] - (above["y"] + above["height"]) >= 24


def test_a_plan_for_sign_ups_counts_sign_ups(studio):
    page = feed(studio, trail(goal="sign_ups"))
    expect(page.locator(".play dt").nth(2)).to_have_text("Expected sign-ups so far")


def test_the_slider_by_keyboard(studio):
    page = feed(studio)
    days(page).press("Home")
    assert now(page) == 1
    days(page).press("ArrowRight")
    expect(days(page)).to_have_attribute("aria-valuetext", "Day 2")
    page.get_by_role("button", name="Play the four weeks").press("Enter")
    expect(page.get_by_role("button", name="Pause")).to_be_focused()


def test_focus_is_never_under_the_bar(studio):
    """The bar stays on the screen while the page moves below it."""
    page = feed(studio, height=700)
    page.get_by_role("region", name="Table by age").focus()
    for _ in range(3):
        page.keyboard.press("Shift+Tab")
        top, bar = page.evaluate("[document.activeElement.getBoundingClientRect().top, document.querySelector('.play').getBoundingClientRect().bottom]")
        inside = page.evaluate("document.activeElement.closest('.play, .top') !== null")
        assert inside or top >= bar - 1


def test_on_a_phone_the_two_charts_are_below_each_other(studio):
    page = feed(studio, width=390)
    left, right = (page.locator(".pair > *").nth(n).bounding_box() for n in (0, 1))
    assert left["x"] == right["x"] and left["width"] > 300


@pytest.mark.parametrize("theme, width", [("light", 1280), ("dark", 1280), ("light", 390), ("dark", 320)])
def test_feed_is_accessible(studio, theme, width):
    page = feed(studio, theme=theme, width=width)
    accessible(page)
    go_to(page, 5)
    page.get_by_text("Show as a table").click()
    accessible(page)
