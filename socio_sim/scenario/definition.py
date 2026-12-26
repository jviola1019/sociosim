"""One typed definition per control. The file format, the checks and the form are
all built from this, so a control cannot exist in one of them only.

A field is added here in the same change as the result it moves; tests/
test_controls_live.py fails for a control that changes nothing.
"""

from __future__ import annotations

from collections.abc import Hashable, Iterator
from copy import deepcopy
from dataclasses import dataclass
from typing import Annotated, Literal, TypeVar, get_args

from pydantic import (AfterValidator, BaseModel, ConfigDict, Field, ValidationError,
                      ValidationInfo, model_validator)

from socio_sim.ads.campaigns import Campaign
from socio_sim.agents.personas import AGE_GROUPS
from socio_sim.config import (DEFAULT_CLASSIFIER_PRECISION, DEFAULT_CLASSIFIER_RECALL,
                              HARMFUL_CATEGORIES, RunConfig, _default_base_rates)
from socio_sim.content.generate import TOPICS
from socio_sim.scenario.click_rates import (PRODUCT_CATEGORIES, typical_click_rate,
                                            usual_click_rates)
from socio_sim.scenario.money import CURRENCIES

#: A scenario assumption, recorded in scenario_assumptions.json.
MARKET_CPM_USD_MINOR = 800
#: Low and high guess, as a multiple of a rate entered without them. The same.
GUESS_SPREAD = {"click_rate": (0.5, 1.5), "purchase_rate": (0.6, 1.4)}


PERCENT = "Enter a percent from 0 to 100."
ONE_OF = "Choose one of the options."


@dataclass(frozen=True)
class Control:
    """How a field appears on screen. `when` says when it applies."""
    label: str
    step: int                       # 1 product, 2 audience, 3 advertising, 5 check and run
    fix: str                        # what to say when the value is missing or wrong
    advanced: bool = False
    unit: str = ""
    when: str = ""
    help: str = ""
    names: tuple[str, ...] = ()     # of the choices, in their order
    looks: bool = False             # only how an ad looks; never changes a result


T = TypeVar("T", bound=Hashable)


def _no_repeats(values: list[T]) -> list[T]:
    if len(set(values)) < len(values):
        raise ValueError("The same choice is listed more than once")
    return values


AGE_NAMES = ("13 to 17", "18 to 24", "25 to 34", "35 to 49", "50 to 64", "65 and over")
TOPIC_NAMES = tuple(t.capitalize() for t in TOPICS)

Text = Annotated[str, Field(min_length=1, max_length=100)]
Share = Annotated[float, Field(ge=0, le=1)]
# The largest whole number a browser keeps exact.
Minor = Annotated[int, Field(ge=0, le=2**53 - 1)]
Price = Annotated[int, Field(gt=0, le=2**53 - 1)]
Ages = Annotated[list[Literal[tuple(AGE_GROUPS.tolist())]], AfterValidator(_no_repeats)]
Interests = Annotated[list[Literal[TOPICS]], AfterValidator(_no_repeats)]
Places = Annotated[list[Literal["US", "EU", "CN"]], Field(min_length=1), AfterValidator(_no_repeats)]
Upto40 = Annotated[str, Field(max_length=40)]
Upto100 = Annotated[str, Field(max_length=100)]
Upto125 = Annotated[str, Field(max_length=125)]
Upto200 = Annotated[str, Field(max_length=200)]
ProductKind = Literal["ship", "subscription", "service", "app"]
#: The name a picture is kept under. It stays when the product is renamed or the plan is copied.
PICTURE = r"^[a-z0-9-]{1,40}$"
Picture = Annotated[str, Field(pattern=PICTURE)]
BUTTONS = {"shop": "Shop now", "learn": "Learn more", "sign_up": "Sign up", "book": "Book now",
           "get_app": "Get the app"}


class _Part(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Product(_Part):
    name: Annotated[Text, Control("Product name", 1, "Enter a product name.")]
    category: Annotated[Literal[PRODUCT_CATEGORIES], Control(
        "Product category", 1, ONE_OF, advanced=True, help="Sets the starting click rate.",
        names=("Online shop", "Retail", "Other"))] = "other"
    price_minor: Annotated[Price, Control("Price", 1, "Enter a price above 0.", unit="money")]
    # None: not known, so no verdict on whether the ads pay.
    unit_cost_minor: Annotated[Minor | None, Control(
        "Cost of one sale", 1, "Enter what one sale costs you, or 0.", unit="money")] = None
    weekly_sales: Annotated[int, Field(ge=0), Control(
        "Normal weekly sales", 1, "Enter a whole number, or 0 if you don't sell yet.", unit="a week",
        help="What you sell in a week without ads. Enter 0 if it is new.")] = 0
    kind: Annotated[ProductKind, Control(
        "What kind of product?", 1, ONE_OF, looks=True,
        names=("Something you ship", "Subscription", "Service", "App or website"))] = "ship"
    looks: Annotated[Upto200 | None, Control(
        "What does it look like?", 1, "Use at most 200 characters.", looks=True,
        help="Optional. Used to draw the picture.")] = None
    words: Annotated[Upto40 | None, Control(
        "Words printed on it", 1, "Use at most 40 characters.", advanced=True, looks=True,
        help="Only if it really has words on it, such as a label.")] = None
    picture: Picture | None = None


class Audience(_Part):
    places: Annotated[Places, Control(
        "Where are they?", 2, "Choose at least one place.",
        help="This also sets which platform rules apply.",
        names=("United States", "European Union", "China"))] = ["US"]
    people: Annotated[int, Field(ge=100, le=1_000_000_000), Control(
        "How many people?", 2, "Enter how many people, from 100 to 1,000,000,000.", unit="people",
        help="Everyone you could reach, before ages and interests narrow it.")]
    ages: Annotated[Ages, Field(min_length=1), Control(
        "Ages", 2, "Choose at least one age group.", names=AGE_NAMES)] = AGE_GROUPS.tolist()[1:]
    interests: Annotated[Interests, Control(
        "Main interests", 2, "Choose from the list.", help="Choose none to include everyone.",
        names=TOPIC_NAMES)] = []
    connection_style: Annotated[Literal["social_network", "communities"], Control(
        "How are people connected?", 2, ONE_OF, advanced=True,
        names=("Like a social network", "Close communities"))] = "social_network"
    connections: Annotated[int, Field(ge=2, le=50, multiple_of=2), Control(
        "Typical connections", 2, "Enter an even number from 2 to 50.", advanced=True,
        unit="per person")] = 10
    friends_know: Annotated[Share, Control(
        "Friends who also know each other", 2, PERCENT, advanced=True, unit="%")] = 0.3
    connection_change: Annotated[Literal["never", "slowly", "quickly"], Control(
        "How fast do connections change?", 2, ONE_OF, advanced=True,
        names=("Never", "Slowly", "Quickly"))] = "never"
    leaving_monthly: Annotated[float, Field(ge=0, le=0.9), Control(
        "People leaving each month", 2, "Enter a percent from 0 to 90.", advanced=True, unit="%")] = 0.0


class Platform(_Part):
    harmful_level: Annotated[Literal["low", "typical", "high"], Control(
        "How much harmful content?", 2, ONE_OF, advanced=True, names=("Low", "Typical", "High"))] = "typical"
    harmful_shares: Annotated[dict[Literal[HARMFUL_CATEGORIES], Share], Control(
        "Share of one harmful type", 2, PERCENT, advanced=True, unit="% of posts",
        help="Replaces the level above for that type.",
        names=("Hate", "Harassment", "Scams", "False claims", "Adult content", "Illegal goods",
               "Self-harm"))] = {}
    ai_share: Annotated[Share, Control(
        "Posts made with AI", 2, PERCENT, advanced=True, unit="%")] = _default_base_rates()["ai_generated"]
    flag_precision: Annotated[float, Field(ge=0.01, le=1), Control(
        "Of posts flagged, how many deserve it?", 2, "Enter a percent from 1 to 100.", advanced=True,
        unit="%")] = DEFAULT_CLASSIFIER_PRECISION
    flag_recall: Annotated[Share, Control(
        "Of harmful posts, how many get flagged?", 2, PERCENT, advanced=True, unit="%",
        help="Fewer are removed than flagged. Evidence shows why.")] = DEFAULT_CLASSIFIER_RECALL
    reviewer_accuracy: Annotated[Share, Control(
        "How often are reviewers right?", 2, PERCENT, advanced=True, unit="%"
    )] = RunConfig.human_review_accuracy
    review_delay_hours: Annotated[int, Field(ge=0, le=168), Control(
        "Review delay", 2, "Enter 0 to 168 hours.", advanced=True, unit="hours"
    )] = RunConfig.human_review_delay_ticks
    appeals_reversed: Annotated[Share, Control(
        "Wrong removals reversed on appeal", 2, PERCENT, advanced=True, unit="%"
    )] = RunConfig.appeal_grant_fp_rate
    feed_order: Annotated[Literal["personalized", "newest", "random"], Control(
        "What order do posts appear in?", 2, ONE_OF, advanced=True,
        names=("Personal", "Newest first", "Random"))] = "personalized"
    eu_opt_out: Annotated[Share, Control(
        "People who turn off personal feeds", 2, PERCENT, advanced=True, unit="%",
        when="the audience includes the EU",
        help="Asked because your audience includes the EU.")] = RunConfig.eu_optout_rate
    posts_per_visit: Annotated[int, Field(ge=5, le=50), Control(
        "Posts seen per visit", 2, "Enter 5 to 50 posts.", advanced=True, unit="posts"
    )] = RunConfig.feed_size


class AdRules(_Part):
    label_ads: Annotated[bool, Control(
        "Label ads as ads", 3, "Choose yes or no.", advanced=True,
        help="US and EU rules expect paid posts to be labeled.")] = True
    kept_ad_free: Annotated[float, Field(ge=0.05, le=0.5), Control(
        "People kept from seeing the ads", 3, "Enter a percent from 5 to 50.", advanced=True, unit="%",
        help="They show what sells without ads, so you can compare.")] = RunConfig.holdout_fraction
    daily_limit: Annotated[int, Field(ge=1, le=20), Control(
        "Most ads per person per day", 3, "Enter 1 to 20 ads.", advanced=True, unit="ads"
    )] = RunConfig.ad_frequency_cap_per_day


_CLICK, _BUY = "Views that get a click", "Clicks that lead to a sale"


class AdCampaign(_Part):
    # Position in the list of products, from 0.
    product: Annotated[int, Field(ge=0), Control("Product", 3, "Choose a product.")] = 0
    budget_minor: Annotated[Minor, Control(
        "Budget", 3, "Enter a budget, or 0 for no ads.", unit="money")]
    # None in these three: `feed.cards_of` fills them in.
    headline: Annotated[Upto40 | None, Control(
        "Headline", 3, "Use at most 40 characters.", looks=True,
        help="Leave it empty to use the product name.")] = None
    text: Annotated[Upto125 | None, Control(
        "Text", 3, "Use at most 125 characters.", looks=True, help="Optional.")] = None
    button: Annotated[Literal[tuple(BUTTONS)] | None, Control(
        "Button", 3, ONE_OF, looks=True, names=tuple(BUTTONS.values()))] = None
    budget_is: Annotated[Literal["total", "per_day"], Control(
        "Budget is", 3, ONE_OF, names=("In total", "Per day"))] = "total"
    weeks: Annotated[int, Field(ge=1, le=52), Control(
        "Runs for", 3, "Enter 1 to 52 weeks.", unit="weeks")] = 4
    # None: MARKET_CPM_USD_MINOR for dollars; other currencies must say.
    market_cpm_minor: Annotated[Price | None, Control(
        "Market price for 1,000 views", 3, "Enter a price above 0.", advanced=True, unit="money",
        help="Our assumption. Marketing firms report about $1 to $18.")] = None
    max_cpm_minor: Annotated[Price | None, Control(
        "Most you'd pay for 1,000 views", 3, "Enter a price above 0, or leave it empty.", advanced=True,
        unit="money", help="Leave empty to pay the going price.")] = None
    # None in any of these six: `rate_guesses` fills it in.
    click_rate: Annotated[Share | None, Control(
        _CLICK, 3, PERCENT, advanced=True, unit="%", help="Use your own rate if you know it.")] = None
    click_rate_low: Annotated[Share | None, Control(
        f"{_CLICK}, low guess", 3, PERCENT, advanced=True, unit="%")] = None
    click_rate_high: Annotated[Share | None, Control(
        f"{_CLICK}, high guess", 3, PERCENT, advanced=True, unit="%")] = None
    purchase_rate: Annotated[Share | None, Control(
        _BUY, 3, PERCENT, advanced=True, unit="%",
        help="Our assumption, not a measured rate. Use your own if you know it.")] = None
    purchase_rate_low: Annotated[Share | None, Control(
        f"{_BUY}, low guess", 3, PERCENT, advanced=True, unit="%")] = None
    purchase_rate_high: Annotated[Share | None, Control(
        f"{_BUY}, high guess", 3, PERCENT, advanced=True, unit="%")] = None
    only_ages: Annotated[Ages, Control(
        "Show only to these ages", 3, "Choose from the list.", advanced=True,
        help="Choose none to use your whole audience.", names=AGE_NAMES)] = []
    only_interests: Annotated[Interests, Control(
        "Show only to people whose main interest is", 3, "Choose from the list.", advanced=True,
        help="Choose none to use your whole audience.", names=TOPIC_NAMES)] = []


def rate_guesses(c: AdCampaign, category: str) -> dict[str, tuple[float, float, float]]:
    """Low, expected and high click and purchase rate, with ours where none is entered."""
    def three(name: str, ours: float, usual: tuple[float, float] | None) -> tuple:
        entered = getattr(c, name)
        middle = ours if entered is None else entered
        if entered is not None or usual is None:
            # Rounded, or 1.4 times 5% would be 6.999999999999999%.
            usual = tuple(min(round(middle * k, 8), 1.0) for k in GUESS_SPREAD[name])
        low, high = getattr(c, f"{name}_low"), getattr(c, f"{name}_high")
        return usual[0] if low is None else low, middle, usual[1] if high is None else high

    return {"click_rate": three("click_rate", typical_click_rate(category),
                                usual_click_rates(category)),
            "purchase_rate": three("purchase_rate", Campaign.base_cvr, None)}


class Rival(_Part):
    name: Annotated[Text, Control("Rival", 3, "Enter a name for the rival.", advanced=True)]
    # For the same period as your longest campaign.
    budget_minor: Annotated[Minor, Control(
        "Rival's budget", 3, "Enter a budget, or 0.", advanced=True, unit="money")]
    max_cpm_minor: Annotated[Price | None, Control(
        "Most the rival would pay for 1,000 views", 3, "Enter a price above 0, or leave it empty.",
        advanced=True, unit="money", help="Leave empty to pay the going price.")] = None
    sells: Annotated[Upto200 | None, Control(
        "What do they sell?", 3, "Use at most 200 characters.", advanced=True, looks=True,
        help="Used to draw the rival's ad.")] = None
    picture: Picture | None = None


class RunSize(_Part):
    simulated_people: Annotated[int, Field(ge=100, le=10_000), Control(
        "Exact number of people", 5, "Enter 100 to 10,000 people.", advanced=True, unit="people",
        help="Replaces the size above.")] = 1000
    random_seed: Annotated[int, Field(ge=0, le=2**53 - 1), Control(
        "Random seed", 5, "Enter a whole number.", advanced=True,
        help="The same seed gives the same run.")] = RunConfig.root_seed
    repeat_check: Annotated[bool, Control(
        "Prove this run can be repeated", 5, "Choose yes or no.", advanced=True,
        when="there are at most 2,000 simulated people",
        help="Runs it twice and compares every event.")] = True


class Problem(BaseModel):
    path: str                   # the field to change, such as "campaigns.0.budget_minor"
    message: str


class Scenario(_Part):
    schema_version: Literal[1] = 1
    name: Annotated[Text, Control("Name", 5, "Enter a name.")]
    currency: Annotated[Literal[tuple(CURRENCIES)], Control("Currency", 1, "Choose a currency.")]
    business: Annotated[Upto100 | None, Control(
        "Business name", 1, "Use at most 100 characters.", looks=True,
        help="Shown above your ad. Leave it empty to use the product name.")] = None
    goal: Annotated[Literal["sales", "sign_ups", "known"], Control(
        "What do you want from the ads?", 1, ONE_OF,
        names=("Sell more", "Get sign-ups", "Get known"))] = "sales"
    worth_it_if: Annotated[Literal["pays", "target"], Control(
        "The ads are worth it if", 3, ONE_OF,
        names=("They pay for themselves", "Each sale costs less than a target"))] = "pays"
    target_cost_minor: Annotated[Price | None, Control(
        "Most you'd pay to win one sale", 3, "Enter the most you'd pay to win one sale.", unit="money",
        when="there is a target")] = None
    products: Annotated[list[Product], Field(min_length=1, max_length=20)]
    audience: Audience
    platform: Platform = Field(default_factory=Platform)
    ads: AdRules = Field(default_factory=AdRules)
    campaigns: Annotated[list[AdCampaign], Field(min_length=1, max_length=20)]
    rivals: Annotated[list[Rival], Field(max_length=20)] = []
    run: RunSize = Field(default_factory=RunSize)

    @model_validator(mode="after")
    def _parts_fit_together(self, info: ValidationInfo) -> Scenario:
        for problem in _misfits(self):
            if info.context is None:
                raise ValueError(problem.message)
            info.context.append(problem)        # `check_file` wants all of them
        return self


def who_matches(a: Audience, c: AdCampaign) -> tuple[list[str], list[str]]:
    """Ages and interests in both the audience and the campaign's 'Show only to'."""
    return ([x for x in a.ages if not c.only_ages or x in c.only_ages],
            [x for x in TOPICS if (not a.interests or x in a.interests)
             and (not c.only_interests or x in c.only_interests)])


def _misfits(s: Scenario) -> Iterator[Problem]:
    """Values that are fine alone but not together."""
    if any(p.weekly_sales > s.audience.people for p in s.products):
        yield Problem(path="audience.people",
                      message="Normal weekly sales can't be more than the number of people.")
    for i, c in enumerate(s.campaigns):
        def problem(field: str, message: str, at: str = f"campaigns.{i}.") -> Problem:
            return Problem(path=at + field, message=message)

        if c.market_cpm_minor is None and s.currency != "USD":
            yield problem("market_cpm_minor", f"Enter a market price in {s.currency}.")
        ages, interests = who_matches(s.audience, c)
        if not ages or not interests:
            yield problem("only_interests" if ages else "only_ages",
                          "No one matches both the audience and 'Show only to'.")
        if c.product >= len(s.products):
            yield problem("product", f"Campaign {i + 1} needs a product from the list.")
            continue
        rates = rate_guesses(c, s.products[c.product].category)
        for name, what in (("click_rate", "click"), ("purchase_rate", "purchase")):
            if list(rates[name]) != sorted(rates[name]):
                yield problem(name, f"Put the three {what} rates in order, lowest first.")
        if rates["click_rate"][1] == 0 < rates["click_rate"][2]:
            # A run at 0 has no clicks to scale up from.
            yield problem("click_rate", "Enter an expected click rate above 0, or 0 for all three.")
    if s.worth_it_if == "target" and s.target_cost_minor is None:
        yield Problem(path="target_cost_minor", message="Enter the most you'd pay to win one sale.")


#: For a required value that is missing or wrong, so that the rest of an unfinished
#: plan can be checked. None of them can cause a problem of its own.
_STAND_INS = {"name": "-", "currency": "USD", "price_minor": 1, "people": 1_000_000_000,
              "budget_minor": 0, "ages": AGE_GROUPS.tolist()}


def check_file(file: dict) -> tuple[list[Problem], Scenario]:
    """What still has to be fixed, one problem per field, and the plan with stand-ins
    or our starting values there. ValueError if this is not a plan at all."""
    if file.get("schema_version", 1) != 1:
        raise ValueError("This file was made by a newer version of SocioSim.")
    controls, found, misfits = dict(iter_controls()), {}, []
    try:
        # Strict, or text the form could not read, such as "1_000", might pass as a number.
        plan = Scenario.model_validate(file, strict=True, context=misfits)
    except ValidationError as e:
        file = deepcopy(file)
        for error in e.errors():
            at = _control_at(error["loc"], controls)
            path = ".".join(map(str, at or error["loc"]))
            if error["type"] == "extra_forbidden" or error["loc"][-1] == "[key]":
                where = ".".join(map(str, error["loc"])).removesuffix(".[key]")
                raise ValueError(f"SocioSim has no setting called {where}.") from None
            if at is None:
                raise ValueError(f"This is not a plan SocioSim can open. Look at {path}.") from None
            if path in found:
                continue
            found[path] = Problem(path=path, message=controls[_pattern(at)].fix)
            part = file
            for step in at[:-1]:
                part = part[step]
            part.pop(at[-1], None)
            if at[-1] in _STAND_INS:
                part[at[-1]] = _STAND_INS[at[-1]]
        plan = Scenario.model_validate(file, strict=True, context=misfits)
    for problem in misfits:
        found.setdefault(problem.path, problem)
    for c in plan.campaigns:
        if c.product >= len(plan.products):
            c.product = 0
    return list(found.values()), plan


def _pattern(at: tuple) -> str:
    """("campaigns", 0, "weeks") -> "campaigns[].weeks", as `iter_controls` writes it."""
    return "".join("[]" if isinstance(x, int) else f".{x}" for x in at).removeprefix(".")


def _control_at(loc: tuple, controls: dict[str, Control]) -> tuple | None:
    """The place of the control this error is in, or None if it is in no control."""
    return next((loc[:n] for n in range(len(loc), 0, -1) if _pattern(loc[:n]) in controls), None)


def read_scenario(text: str) -> Scenario:
    """A saved scenario, or a ValueError with one line per mistake: where, then what."""
    try:
        return Scenario.model_validate_json(text)
    except ValidationError as e:
        problems = e.errors()
    if problems[0]["type"] == "json_invalid":
        raise ValueError("This is not a scenario file")
    raise ValueError("\n".join(
        ": ".join(filter(None, [".".join(map(str, p["loc"])), p["msg"].removeprefix("Value error, ")]))
        for p in problems))


def iter_controls(model: type[BaseModel] = Scenario, prefix: str = "") -> list[tuple[str, Control]]:
    """Every control with its place in the file, such as ("audience.people", ...)."""
    found = []
    for name, f in model.model_fields.items():
        items = get_args(f.annotation)
        part = items[0] if len(items) == 1 else f.annotation
        if isinstance(part, type) and issubclass(part, BaseModel):
            found += iter_controls(part, f"{prefix}{name}{'[]' if items else ''}.")
        found += [(prefix + name, m) for m in f.metadata if isinstance(m, Control)]
    return found
