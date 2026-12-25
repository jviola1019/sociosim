"""One typed definition per control. The file format, the checks and the form are
all built from this, so a control cannot exist in one of them only.

A field is added here in the same change as the result it moves; tests/
test_controls_live.py fails for a control that changes nothing.
"""

from __future__ import annotations

from collections.abc import Hashable
from dataclasses import dataclass
from typing import Annotated, Literal, TypeVar, get_args

from pydantic import (AfterValidator, BaseModel, ConfigDict, Field, ValidationError,
                      model_validator)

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


@dataclass(frozen=True)
class Control:
    """How a field appears on screen. `when` says when it applies."""
    label: str
    step: int               # 1 product, 2 audience, 3 advertising, 5 check and run
    advanced: bool = False
    unit: str = ""
    when: str = ""


T = TypeVar("T", bound=Hashable)


def _no_repeats(values: list[T]) -> list[T]:
    if len(set(values)) < len(values):
        raise ValueError("The same choice is listed more than once")
    return values


Text = Annotated[str, Field(min_length=1, max_length=100)]
Share = Annotated[float, Field(ge=0, le=1)]
# The largest whole number a browser keeps exact.
Minor = Annotated[int, Field(ge=0, le=2**53 - 1)]
Price = Annotated[int, Field(gt=0, le=2**53 - 1)]
Ages = Annotated[list[Literal[tuple(AGE_GROUPS.tolist())]], AfterValidator(_no_repeats)]
Interests = Annotated[list[Literal[TOPICS]], AfterValidator(_no_repeats)]
Places = Annotated[list[Literal["US", "EU", "CN"]], Field(min_length=1), AfterValidator(_no_repeats)]


class _Part(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Product(_Part):
    name: Annotated[Text, Control("Name", 1)]
    category: Annotated[Literal[PRODUCT_CATEGORIES], Control("Product category", 1)] = "other"
    price_minor: Annotated[Price, Control("Price", 1, unit="money")]
    # None: not known, so no verdict on whether the ads pay.
    unit_cost_minor: Annotated[Minor | None, Control("Cost of one sale", 1, unit="money")] = None
    weekly_sales: Annotated[int, Field(ge=0), Control(
        "Normal weekly sales", 1, unit="sales a week, without ads")] = 0


class Audience(_Part):
    places: Annotated[Places, Control("Where are they?", 2)] = ["US"]
    # Counted before ages and interests narrow it.
    people: Annotated[int, Field(ge=100, le=1_000_000_000), Control(
        "How many people?", 2, unit="people")]
    ages: Annotated[Ages, Field(min_length=1), Control("Ages", 2)] = AGE_GROUPS.tolist()[1:]
    interests: Annotated[Interests, Control("Main interests", 2)] = []  # empty: any
    connection_style: Annotated[Literal["social_network", "communities"], Control(
        "How are people connected?", 2, advanced=True)] = "social_network"
    connections: Annotated[int, Field(ge=2, le=50, multiple_of=2), Control(
        "Typical connections per person", 2, advanced=True)] = 10
    friends_know: Annotated[Share, Control(
        "Do friends know each other?", 2, advanced=True, unit="%")] = 0.3
    connection_change: Annotated[Literal["never", "slowly", "quickly"], Control(
        "How fast do connections change?", 2, advanced=True)] = "never"
    leaving_monthly: Annotated[float, Field(ge=0, le=0.9), Control(
        "People leaving per month", 2, advanced=True, unit="%")] = 0.0


class Platform(_Part):
    harmful_level: Annotated[Literal["low", "typical", "high"], Control(
        "How much harmful content?", 2, advanced=True)] = "typical"
    harmful_shares: Annotated[dict[Literal[HARMFUL_CATEGORIES], Share], Control(
        "Set one harmful type yourself (replaces the level above)", 2, advanced=True,
        unit="% of posts")] = {}
    ai_share: Annotated[Share, Control(
        "Posts made with AI", 2, advanced=True, unit="%")] = _default_base_rates()["ai_generated"]
    flag_precision: Annotated[float, Field(ge=0.01, le=1), Control(
        "Of posts flagged, how many deserve it?", 2, advanced=True, unit="%"
    )] = DEFAULT_CLASSIFIER_PRECISION
    flag_recall: Annotated[Share, Control(
        "Of harmful posts, how many get flagged?", 2, advanced=True, unit="%"
    )] = DEFAULT_CLASSIFIER_RECALL
    reviewer_accuracy: Annotated[Share, Control(
        "How often are reviewers right?", 2, advanced=True, unit="%"
    )] = RunConfig.human_review_accuracy
    review_delay_hours: Annotated[int, Field(ge=0, le=168), Control(
        "Review delay", 2, advanced=True, unit="hours")] = RunConfig.human_review_delay_ticks
    appeals_reversed: Annotated[Share, Control(
        "Wrong removals reversed on appeal", 2, advanced=True, unit="%"
    )] = RunConfig.appeal_grant_fp_rate
    feed_order: Annotated[Literal["personalized", "newest", "random"], Control(
        "What order do posts appear in?", 2, advanced=True)] = "personalized"
    eu_opt_out: Annotated[Share, Control(
        "People who turn off personalized feeds", 2, advanced=True, unit="%",
        when="the audience includes the EU")] = RunConfig.eu_optout_rate
    posts_per_visit: Annotated[int, Field(ge=5, le=50), Control(
        "Posts seen per visit", 2, advanced=True, unit="posts")] = RunConfig.feed_size


class AdRules(_Part):
    label_ads: Annotated[bool, Control("Label ads as ads", 3, advanced=True)] = True
    kept_ad_free: Annotated[float, Field(ge=0.05, le=0.5), Control(
        "People kept from seeing each campaign, to compare against", 3, advanced=True, unit="%"
    )] = RunConfig.holdout_fraction
    daily_limit: Annotated[int, Field(ge=1, le=20), Control(
        "Most ads per person per day", 3, advanced=True, unit="ads"
    )] = RunConfig.ad_frequency_cap_per_day


class AdCampaign(_Part):
    # Position in the list of products, from 0.
    product: Annotated[int, Field(ge=0), Control("Product", 3)] = 0
    budget_minor: Annotated[Minor, Control("Budget", 3, unit="money")]
    budget_is: Annotated[Literal["total", "per_day"], Control("Budget is", 3)] = "total"
    weeks: Annotated[int, Field(ge=1, le=52), Control("Runs for", 3, unit="weeks")] = 4
    # None: MARKET_CPM_USD_MINOR for dollars; other currencies must say.
    market_cpm_minor: Annotated[Price | None, Control(
        "Market price per thousand views", 3, advanced=True, unit="money")] = None
    # None: the going price, whatever it is.
    max_cpm_minor: Annotated[Price | None, Control(
        "Highest price you'd pay per thousand views", 3, advanced=True, unit="money")] = None
    # None in any of these six: `rate_guesses` fills it in.
    click_rate: Annotated[Share | None, Control(
        "Click rate", 3, advanced=True, unit="%")] = None
    click_rate_low: Annotated[Share | None, Control(
        "Click rate, low guess", 3, advanced=True, unit="%")] = None
    click_rate_high: Annotated[Share | None, Control(
        "Click rate, high guess", 3, advanced=True, unit="%")] = None
    purchase_rate: Annotated[Share | None, Control(
        "Purchase rate", 3, advanced=True, unit="% of clicks")] = None
    purchase_rate_low: Annotated[Share | None, Control(
        "Purchase rate, low guess", 3, advanced=True, unit="% of clicks")] = None
    purchase_rate_high: Annotated[Share | None, Control(
        "Purchase rate, high guess", 3, advanced=True, unit="% of clicks")] = None
    # Empty: everyone in the audience.
    only_ages: Annotated[Ages, Control("Show only to these ages", 3, advanced=True)] = []
    only_interests: Annotated[Interests, Control(
        "Show only to people whose main interest is", 3, advanced=True)] = []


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
    name: Annotated[Text, Control("Rival", 3, advanced=True)]
    # For the same period as your longest campaign.
    budget_minor: Annotated[Minor, Control(
        "Rival's budget", 3, advanced=True, unit="money")]
    max_cpm_minor: Annotated[Price | None, Control(
        "Rival's highest price", 3, advanced=True, unit="money")] = None


class RunSize(_Part):
    simulated_people: Annotated[int, Field(ge=100, le=10_000), Control(
        "Simulated people", 5, advanced=True, unit="people")] = 1000
    random_seed: Annotated[int, Field(ge=0, le=2**53 - 1), Control(
        "Random seed", 5, advanced=True)] = RunConfig.root_seed
    repeat_check: Annotated[bool, Control(
        "Prove this run can be repeated", 5, advanced=True)] = True


class Scenario(_Part):
    schema_version: Literal[1] = 1
    name: Annotated[Text, Control("Scenario name", 5)]
    currency: Annotated[Literal[tuple(CURRENCIES)], Control("Currency", 1)]
    goal: Annotated[Literal["sales", "sign_ups", "known"], Control(
        "What do you want from the ads?", 1)] = "sales"
    worth_it_if: Annotated[Literal["pays", "target"], Control(
        "The ads are worth it if", 3)] = "pays"
    target_cost_minor: Annotated[Price | None, Control(
        "Most you'd pay to win one sale", 3, unit="money", when="there is a target")] = None
    products: Annotated[list[Product], Field(min_length=1, max_length=20)]
    audience: Audience
    platform: Platform = Field(default_factory=Platform)
    ads: AdRules = Field(default_factory=AdRules)
    campaigns: Annotated[list[AdCampaign], Field(min_length=1, max_length=20)]
    rivals: Annotated[list[Rival], Field(max_length=20)] = []
    run: RunSize = Field(default_factory=RunSize)

    @model_validator(mode="after")
    def _parts_fit_together(self) -> Scenario:
        if any(p.weekly_sales > self.audience.people for p in self.products):
            raise ValueError("Normal weekly sales can't be more than the number of people")
        for i, c in enumerate(self.campaigns, 1):
            if c.product >= len(self.products):
                raise ValueError(f"Campaign {i} needs a product from the list")
            if c.market_cpm_minor is None and self.currency != "USD":
                raise ValueError(f"Market price per thousand views is needed for {self.currency}")
            rates = rate_guesses(c, self.products[c.product].category)
            for name, what in (("click_rate", "click"), ("purchase_rate", "purchase")):
                if list(rates[name]) != sorted(rates[name]):
                    raise ValueError(f"Put the three {what} rates in order, lowest first.")
            if rates["click_rate"][1] == 0 < rates["click_rate"][2]:
                # A run at 0 has no clicks to scale up from.
                raise ValueError("Enter an expected click rate above 0, or 0 for all three.")
        if self.worth_it_if == "target" and self.target_cost_minor is None:
            raise ValueError("Enter the most you'd pay to win one sale.")
        return self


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
