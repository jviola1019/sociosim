"""One finished run as one typed document. Every result page reads only this.

Counts called "people" here are simulated people unless a field says otherwise;
`views`, `match`, `could_see` and `saw` are at the size of the real audience, and so
are the views, first views and spending of each day.
"""

from __future__ import annotations

import hashlib
import json
from collections import Counter, defaultdict
from collections.abc import Iterator
from statistics import median, median_low
from typing import Literal

import numpy as np
from pydantic import BaseModel, field_serializer

from socio_sim.ads.campaigns import Campaign
from socio_sim.ads.measure import measure_campaign
from socio_sim.agents.personas import AGE_GROUPS
from socio_sim.analytics.metrics import HARMFUL, ads_beside_harmful
from socio_sim.engine import RunResult
from socio_sim.pipeline import REPLAY_AGENT_LIMIT, Analysis
from socio_sim.scenario.compile import (MAX_WEEKS, CompiledRun, longest_weeks,
                                        total_budget_minor)
from socio_sim.scenario.definition import Control, Scenario, iter_controls
from socio_sim.scenario.feed import Feed, build_feed, cards_of
from socio_sim.scenario.judge import Verdict, judge, judge_plan
from socio_sim.scenario.launches import launches
from socio_sim.scenario.money import CURRENCIES
from socio_sim.scenario.results import RIVALS_NOTE, NoViews, assumed_rates

VISIT_ITEMS = 9                 # posts kept from one visit
FEWEST_POSTS = 10               # below this, a share says little
EVENTS_OF_EACH_KIND = 3
#: How many ads a person saw: from, to.
OFTEN = ((0, 0), (1, 4), (5, 9), (10, 19), (20, 39), (40, 79), (80, None))

Source = Literal["entered", "study", "assumption"]


class ProductReport(BaseModel):
    name: str
    normal_sales: int               # without ads, over `weeks`


class Often(BaseModel):
    low: int
    high: int | None                # None: no upper end
    people: int
    views_share: float


class BesideHarmful(BaseModel):
    views: int                      # at the size of the real audience
    share: float


class AdFree(BaseModel):
    """People who match but were kept from the ads, compared with the rest."""
    people: int
    buyers: int
    low: float | None               # 95% range of the difference in the share who bought
    high: float | None
    can_tell: bool


class People(BaseModel):
    """Everyone simulated. A person's number is the place in these lists."""
    age: list[int]                  # place in AGE_GROUPS
    interest: list[int]             # place in TOPICS


class Exposure(BaseModel):
    """Who saw this campaign's ads, and when. Days are those that were simulated, at most
    four weeks; a longer campaign's days add up to its first four weeks."""
    #: Not in the audience, kept ad-free, never came across the ads, saw them.
    group: list[Literal["out", "free", "none", "saw"]]
    seen: list[int]                 # like `group`, one entry for each person
    clicked: list[int]
    bought: list[int]               # purchases drawn in the run; the verdict adds up chances
    could_by_age: list[int]         # simulated people who could see the ads
    views: list[int]                # each day
    first: list[int]                # each day, people who saw the ads for the first time
    spend_minor: list[int]          # each day
    saw_by_age: list[list[int]]     # [day][age]: simulated people who had seen the ads by then
    views_by_age: list[list[int]]   # [day][age]: simulated views so far
    most_by_day: int | None         # by this day, three in four of those who saw the ads had seen them
    repeats_after: float | None     # share of later views that went to someone who had already seen them


class CampaignReport(BaseModel):
    product: str
    verdict: Verdict
    views: int
    spend_minor: int
    budget_minor: int
    price_per_thousand_minor: int | None
    why_no_views: NoViews | None
    in_audience: int
    match: int
    could_see: int
    saw: int
    kept_ad_free: int
    never_came_across: int
    median_seen: float              # of those who could see the ads, like the four below
    most_seen: int
    top_fifth_share: float | None   # None: nobody saw any
    often: list[Often]
    beside_harmful: BesideHarmful | None
    ad_free: AdFree
    exposure: Exposure


class VisitItem(BaseModel):
    kind: Literal["post", "ad", "rival"]
    id: str
    by: int                         # a person; for ads, a place in the list of campaigns or rivals
    # None in all of these for an ad.
    topic: int | None = None
    media: str | None = None
    harm: str | None = None
    ai_made: bool | None = None
    likes: int | None = None        # by the end of the run
    views: int | None = None
    hours_ago: int | None = None


class Visit(BaseModel):
    person: int
    age: int
    interest: int
    why: Literal["middle", "bought", "clicked", "most"]
    hour: int                       # from the start of the run
    shown: int
    ads_seen_in_run: int
    items: list[VisitItem]          # the first ones


class Shares(BaseModel):
    """Of everything seen in feeds."""
    ads: float
    harmful: float
    ai_made: float


class Input(BaseModel):
    path: str                       # place in the scenario file; "" if there is no control for it
    label: str
    value: bool | int | float | str | list[str]
    unit: str
    source: Source
    note: str


class Moderation(BaseModel):
    harmful: int
    flagged: int
    removed_at_once: int
    removed_in_all: int             # with those removed by a reviewer
    removed_by_mistake: int


class AgeModeration(BaseModel):
    age: int
    harmful: int
    missed: float | None            # None: too few posts to say


class Repeat(BaseModel):
    checked: bool
    same: bool | None
    why_not: str | None


class SampleEvent(BaseModel):
    hour: int
    kind: str
    person: int | None              # None: the platform
    item: str | None
    detail: str


class Evidence(BaseModel):
    events: int
    fingerprint: str
    repeat: Repeat
    moderation: Moderation
    by_age: list[AgeModeration]
    sample: list[SampleEvent]


class Report(BaseModel):
    version: Literal[1] = 1
    scenario: Scenario
    weeks: int                      # of the longest campaign
    weeks_simulated: int
    simulated_people: int
    people_each: float
    plan: Verdict
    saw: int                        # people who saw an ad from any of your campaigns
    campaigns: list[CampaignReport]
    products: list[ProductReport]
    inputs: list[Input]
    people: People
    visits: list[Visit]
    shares: Shares
    evidence: Evidence
    feed: Feed | None = None        # None: saved before SocioSim kept posts

    @field_serializer("scenario")
    def _only_what_was_entered(self, s: Scenario) -> dict:
        # Written out in full, our defaults would come back as the user's own numbers.
        return s.model_dump(mode="json", exclude_unset=True)


_LOOKS = [path for path, c in iter_controls() if c.looks] + ["products[].picture", "rivals[].picture"]
_NOT_THE_PLAN = {"name": True, "run": True} | {path: True for path in _LOOKS if "[]" not in path} | {
    part: {"__all__": {p.partition("[].")[2] for p in _LOOKS if p.startswith(part)}}
    for part in ("products", "campaigns", "rivals")}


def plan_hash(s: Scenario) -> str:
    """The same for two runs of one plan, whatever their name, size and seed, and however the ads look."""
    text = json.dumps(s.model_dump(mode="json", exclude=_NOT_THE_PLAN), sort_keys=True)
    return hashlib.sha256(text.encode()).hexdigest()


class Headline(BaseModel):
    """What the list of runs shows."""
    currency: str
    verdict: str
    tone: str
    views: int
    saw: int
    spend_minor: int
    sales: float
    sales_value_minor: int
    return_on_spend: float | None
    kept_minor: int | None
    simulated_people: int
    random_seed: int
    # Money left, over 50 possible launches. None: product cost not entered, no ads shown, or a
    # run saved before SocioSim worked these out.
    low_minor: int | None = None
    high_minor: int | None = None
    losing: int | None = None


def figures_of(r: Report) -> dict:
    """What the verdict and the launches need of a finished run."""
    return {"campaigns": [{"views": c.views, "spend_minor": c.spend_minor,
                           "clicks": c.verdict.expected.clicks} for c in r.campaigns]}


def headline(r: Report) -> Headline:
    e, possible = r.plan.expected, launches(r.scenario, figures_of(r), measure="kept")
    return Headline(
        currency=r.scenario.currency, verdict=r.plan.text, tone=r.plan.tone,
        views=sum(c.views for c in r.campaigns), saw=r.saw,
        spend_minor=sum(c.spend_minor for c in r.campaigns), sales=e.sales,
        sales_value_minor=e.sales_value_minor, return_on_spend=e.return_on_spend,
        kept_minor=e.kept_minor, simulated_people=r.simulated_people,
        random_seed=r.scenario.run.random_seed,
        **({"low_minor": possible.low, "high_minor": possible.high, "losing": possible.failing}
           if possible else {}))


def build_report(s: Scenario, c: CompiledRun, a: Analysis, figures: dict) -> Report:
    """`figures` is what `real_size_results` returns for the same run."""
    result, events = a.result, _by_kind(a.result)
    yours = result.campaigns[:len(s.campaigns)]
    ages = [AGE_GROUPS.tolist().index(x) for x in result.personas.age_group.tolist()]
    interests = np.argmax(result.personas.interests, axis=1).tolist()
    shown = {k.id: [] for k in yours}               # campaign -> its ads, in the order they were seen
    for e in events["ad_auction"]:
        if e["data"]["campaign_id"] in shown and "price" in e["data"]:
            shown[e["data"]["campaign_id"]].append(e)
    seen, clicked, bought = (
        {k.id: Counter(e["actor_id"] for e in found if e["data"]["campaign_id"] == k.id) for k in yours}
        for found in (sum(shown.values(), []), events["ad_click"], events["ad_conversion"]))
    people = range(result.config.n_agents)
    match = {k.id: {p for p in people if result.ads._targeting_match(k, p)} for k in yours}
    ad_free = {k.id: {p for p in match[k.id] if result.ads.in_holdout(k.id, p)} for k in yours}
    beside = ads_beside_harmful(result.log)

    def campaign(i: int, k: Campaign) -> CampaignReport:
        exposure = _exposure(shown[k.id], seen[k.id], clicked[k.id], bought[k.id], match[k.id], ad_free[k.id],
                             ages, result.config.n_ticks // 24, c.people_scale, 10 ** CURRENCIES[s.currency])
        return _campaign(s, c, result, figures, i, seen[k.id], match[k.id], ad_free[k.id], beside, exposure)

    visits = _visits(events, sum(seen.values(), Counter()), sum(clicked.values(), Counter()), ages, interests)
    return Report(
        scenario=s, weeks=longest_weeks(s), weeks_simulated=min(longest_weeks(s), MAX_WEEKS),
        simulated_people=len(people), people_each=c.people_scale, plan=judge_plan(s, figures), saw=figures["people_reached"],
        campaigns=[campaign(i, k) for i, k in enumerate(yours)],
        products=figures["products"], inputs=inputs(s), people=People(age=ages, interest=interests),
        visits=visits, shares=_shares(events), feed=build_feed(events, visits, cards_of(s)),
        evidence=Evidence(events=len(result.log.events), fingerprint=result.manifest.stream_hash,
                          repeat=_repeat(a), moderation=_moderation(events),
                          by_age=_by_age(events, ages), sample=_sample(events)))


def _by_kind(result: RunResult) -> dict[str, list[dict]]:
    found = defaultdict(list)
    for e in result.log.events:
        found[e["kind"]].append(e)
    return found


def _campaign(s: Scenario, c: CompiledRun, result: RunResult, figures: dict, i: int, seen: Counter,
              match: set[int], ad_free: set[int], beside: list[tuple[str, bool]],
              exposure: Exposure) -> CampaignReport:
    f, ran = figures["campaigns"][i], result.campaigns[i]
    could = sorted((seen[p] for p in match - ad_free), reverse=True)
    total = sum(could)
    often = []
    for low, high in OFTEN:
        here = [n for n in could if n >= low and (high is None or n <= high)]
        often.append(Often(low=low, high=high, people=len(here),
                           views_share=sum(here) / total if total else 0.0))
    near = [hit for ad, hit in beside if ad.startswith(f"ad-{ran.id}-")]
    share = sum(near) / len(near) if near else None
    return CampaignReport(
        product=f["product"], verdict=judge(s, figures, i), views=f["views"],
        spend_minor=f["spend_minor"], budget_minor=total_budget_minor(s.campaigns[i]),
        price_per_thousand_minor=round(f["spend_minor"] / f["views"] * 1000) if f["views"] else None,
        why_no_views=f["why_no_views"], in_audience=s.audience.people,
        match=round(len(match) * c.people_scale), could_see=round(len(could) * c.people_scale),
        saw=f["people_reached"], kept_ad_free=len(ad_free), never_came_across=could.count(0),
        median_seen=median(could) if could else 0, most_seen=could[0] if could else 0,
        top_fifth_share=sum(could[:max(1, len(could) // 5)]) / total if total else None,
        often=often,
        beside_harmful=None if share is None else BesideHarmful(
            views=round(share * f["views"]), share=share),
        ad_free=_ad_free(result, ran), exposure=exposure)


def _exposure(shown: list[dict], seen: Counter, clicked: Counter, bought: Counter, match: set[int],
              ad_free: set[int], ages: list[int], days: int, people_scale: float, minor: int) -> Exposure:
    views, first = np.zeros((2, days, len(AGE_GROUPS)), dtype=int)
    spent, already = np.zeros(days), set()
    for e in shown:
        day, p = e["tick"] // 24, e["actor_id"]
        views[day, ages[p]] += 1
        first[day, ages[p]] += p not in already
        already.add(p)
        spent[day] += e["data"]["price"]

    def real(by_day: np.ndarray, scale: float) -> list[int]:
        # Rounding the running total, not each day, makes the days add up.
        return np.diff(np.rint(np.cumsum(by_day) * scale).astype(int), prepend=0).tolist()

    new, all_views = first.sum(axis=1), views.sum(axis=1)
    most = int(np.argmax(np.cumsum(new) * 4 >= len(already) * 3)) + 1 if already else None
    later = int(all_views[most:].sum()) if most else 0
    could = Counter(ages[p] for p in match - ad_free)
    return Exposure(
        group=["out" if p not in match else "free" if p in ad_free else "saw" if seen[p] else "none"
               for p in range(len(ages))],
        **{name: [n[p] for p in range(len(ages))]
           for name, n in (("seen", seen), ("clicked", clicked), ("bought", bought))},
        could_by_age=[could[a] for a in range(len(AGE_GROUPS))],
        views=real(all_views, people_scale), first=real(new, people_scale),
        spend_minor=real(spent, people_scale * minor),
        saw_by_age=np.cumsum(first, axis=0).tolist(), views_by_age=np.cumsum(views, axis=0).tolist(),
        most_by_day=most, repeats_after=1 - int(new[most:].sum()) / later if later else None)


def _ad_free(result: RunResult, ran: Campaign) -> AdFree:
    m = measure_campaign(result.log, ran, result.ads, result.config.n_agents)
    low, high = m["lift_ci"]
    known = m["n_exposed"] and m["n_holdout"]
    return AdFree(
        people=m["n_holdout"],
        buyers=round(m["holdout_rate"] * m["n_holdout"]) if m["n_holdout"] else 0,
        low=low if known else None, high=high if known else None,
        can_tell=bool(known and (low > 0 or high < 0)))


# What the results rest on

def _entries(part: BaseModel, at: str = "") -> Iterator[tuple[str, Control, object, bool]]:
    """(place in the file, control, value, was it entered) for every control."""
    for name, field in type(part).model_fields.items():
        value = getattr(part, name)
        for control in (m for m in field.metadata if isinstance(m, Control)):
            yield at + name, control, value, name in part.model_fields_set
        if isinstance(value, BaseModel):
            yield from _entries(value, f"{at}{name}.")
        elif isinstance(value, list) and value and isinstance(value[0], BaseModel):
            for i, x in enumerate(value):
                yield from _entries(x, f"{at}{name}.{i}.")


def inputs(s: Scenario) -> list[Input]:
    """Every number the results rest on, and who chose it."""
    ours = {f"campaigns.{i}.{name}": filled for i, c in enumerate(s.campaigns)
            for name, filled in assumed_rates(s, c).items()}       # value, source, note
    found = []
    for path, control, value, entered in _entries(s):
        # The name, the size and the seed are about the run. How an ad looks changes nothing.
        if control.step == 5 or control.looks:
            continue
        source, note = "entered" if entered else "assumption", ""
        if path in ours:
            value, source, note = ours[path]
        if isinstance(value, dict):
            found += [Input(path=path, label=f"{control.label}: {k}", value=x, unit=control.unit,
                            source=source, note=note) for k, x in value.items()]
        elif value is not None and value != []:
            found.append(Input(path=path, label=control.label, value=value, unit=control.unit,
                               source=source, note=note))
    found.append(Input(
        path="", label="Differences between groups of buyers", value="None", unit="", source="assumption",
        note="Age and interest decide who sees an ad. They do not change how likely someone is to buy."))
    found.append(Input(
        path="", label="Real rate lands between low and high guess", value="Half of the time", unit="",
        source="assumption",
        note="A real rate lands between its low and high guess half of the time. This is our assumption. "
             "The click rates of 15 large US Facebook campaigns spread about this much."))
    if s.rivals:
        found.append(Input(path="", label="Rivals", value="Buy like your longest campaign", unit="",
                           source="assumption", note=RIVALS_NOTE))
    return found


# What people saw

def _visits(events: dict, seen: Counter, clicked: Counter, ages: list[int],
            interests: list[int]) -> list[Visit]:
    """Up to three visits, each by someone else. A visit nobody fits is left out."""
    if not seen:
        return []
    chosen = {}                     # why -> person, hour. The rarest first.
    yours = {e["content_id"]: e for e in events["ad_auction"]
             if e["data"]["campaign_id"].startswith("c") and "price" in e["data"]}
    first_ad = {}
    for e in yours.values():
        first_ad.setdefault(e["actor_id"], e["tick"])
    sales = [e for e in events["ad_conversion"] if e["content_id"] in yours]
    if sales:
        sale = min(sales, key=lambda e: (e["actor_id"], e["data"]["impression_tick"]))
        chosen["bought"] = sale["actor_id"], sale["data"]["impression_tick"]
    elif +clicked:
        person = min(clicked, key=lambda p: (-clicked[p], p))
        chosen["clicked"] = person, next(e["tick"] for e in events["ad_click"]
                                         if e["actor_id"] == person and e["content_id"] in yours)
    taken = {p for p, _ in chosen.values()}
    middle, most = median_low(seen.values()), max(seen.values())
    for why, wanted in (("most", most), ("middle", middle)):
        person = min((p for p in seen if seen[p] == wanted and p not in taken), default=None)
        if person is not None:
            chosen[why] = person, first_ad[person]
            taken.add(person)

    posts = {e["content_id"]: e for e in events["post"]}
    likes = Counter(e["content_id"] for e in events["engagement"])
    views = Counter(e["content_id"] for e in events["impression"])
    feeds = defaultdict(list)
    for e in events["impression"]:
        if (e["actor_id"], e["tick"]) in chosen.values():
            feeds[e["actor_id"]].append(e)

    def item(e: dict) -> VisitItem:
        cid = e["content_id"]
        if cid not in posts:        # "ad-c0-12": your first campaign; "ad-r0-3": the first rival
            who = cid.split("-")[1]
            return VisitItem(kind="ad" if who[0] == "c" else "rival", id=cid, by=int(who[1:]))
        d = posts[cid]["data"]
        return VisitItem(
            kind="post", id=cid, by=posts[cid]["actor_id"], topic=d["topic"], media=d["media_type"],
            harm=next((x for x in d["true_categories"] if x in HARMFUL), None),
            ai_made=d["ai_generated"], likes=likes[cid], views=views[cid],
            hours_ago=e["tick"] - posts[cid]["tick"])

    found = []
    for why in ("middle", "bought", "clicked", "most"):
        if why in chosen:
            person, hour = chosen[why]
            feed = sorted(feeds[person], key=lambda e: e["data"]["position"])
            found.append(Visit(
                person=person, age=ages[person], interest=interests[person], why=why, hour=hour,
                shown=len(feed), ads_seen_in_run=seen[person], items=[item(e) for e in feed[:VISIT_ITEMS]]))
    return found


def _shares(events: dict) -> Shares:
    posts = {e["content_id"]: e["data"] for e in events["post"]}
    ads = harmful = ai_made = 0
    for e in events["impression"]:
        d = posts.get(e["content_id"])
        if d is None:
            ads += 1
        else:
            harmful += not HARMFUL.isdisjoint(d["true_categories"])
            ai_made += d["ai_generated"]
    n = len(events["impression"]) or 1
    return Shares(ads=ads / n, harmful=harmful / n, ai_made=ai_made / n)


# How the run can be checked

def _repeat(a: Analysis) -> Repeat:
    checked = a.replay["checked"]
    n = a.result.config.n_agents
    return Repeat(checked=checked, same=a.replay["ok"], why_not=None if checked else (
        f"A run with more than {REPLAY_AGENT_LIMIT:,} simulated people is not repeated."
        if n > REPLAY_AGENT_LIMIT else "The repeat check was turned off."))


def _harmful_and_removed(events: dict) -> tuple[set[str], set[str], set[str]]:
    """Harmful posts, posts removed at once, posts removed by a reviewer."""
    posts = {e["content_id"] for e in events["post"]}
    harmful = {e["content_id"] for e in events["post"]
               if not HARMFUL.isdisjoint(e["data"]["true_categories"])}
    at_once = {e["content_id"] for e in events["moderation"] if e["data"].get("action") == "remove"}
    reviewed = {e["content_id"] for e in events["moderation"] if e["data"].get("outcome") == "removed"}
    return harmful, at_once & posts, reviewed & posts


def _moderation(events: dict) -> Moderation:
    harmful, at_once, reviewed = _harmful_and_removed(events)
    flagged = {e["content_id"] for e in events["classify"]
               if not HARMFUL.isdisjoint(e["data"]["scores"])}
    removed = at_once | reviewed
    return Moderation(
        harmful=len(harmful), flagged=len(flagged & harmful), removed_at_once=len(at_once & harmful),
        removed_in_all=len(removed & harmful), removed_by_mistake=len(removed - harmful))


def _by_age(events: dict, ages: list[int]) -> list[AgeModeration]:
    harmful, at_once, reviewed = _harmful_and_removed(events)
    posted, missed = Counter(), Counter()
    for e in events["post"]:
        if e["content_id"] in harmful:
            age = ages[e["actor_id"]]
            posted[age] += 1
            missed[age] += e["content_id"] not in at_once | reviewed
    return [AgeModeration(age=i, harmful=posted[i],
                          missed=missed[i] / posted[i] if posted[i] >= FEWEST_POSTS else None)
            for i in range(len(AGE_GROUPS))]


def _sample(events: dict) -> list[SampleEvent]:
    first = [e for kind in sorted(events) for e in events[kind][:EVENTS_OF_EACH_KIND]]
    return [SampleEvent(
        hour=e["tick"], kind=e["kind"], person=e["actor_id"] if e["actor_id"] >= 0 else None,
        item=e["content_id"], detail=next(
            (str(e["data"][k]) for k in ("blocked_rule", "action", "outcome", "stage", "media_type")
             if k in e["data"]), "")) for e in sorted(first, key=lambda e: e["tick"])]
