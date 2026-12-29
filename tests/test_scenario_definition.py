"""A scenario is what a business user fills in. Every field is a labelled
control, and amounts are exact in every currency."""

import json
import re
from decimal import Decimal
from typing import get_args

import pytest
from pydantic import BaseModel, ValidationError

from socio_sim.scenario import Scenario, iter_controls
from socio_sim.scenario.definition import read_scenario
from socio_sim.scenario.money import CURRENCIES, to_major, to_minor


def scenario(*, currency="USD", people=1000, weekly_sales=0, **campaign):
    return Scenario.model_validate({
        "name": "Trail shoe", "currency": currency,
        "products": [{"name": "Shoe", "price_minor": 12900, "weekly_sales": weekly_sales}],
        "audience": {"people": people},
        "campaigns": [{"budget_minor": 500000} | campaign]})


def leaf_fields(model, prefix=""):
    """Every field that holds a value, found without looking at the labels."""
    for name, f in model.model_fields.items():
        inner = [a for a in (f.annotation, *get_args(f.annotation))
                 if isinstance(a, type) and issubclass(a, BaseModel)]
        if inner:
            yield from leaf_fields(inner[0], f"{prefix}{name}.")
        else:
            yield prefix + name


def test_every_field_is_a_labelled_control():
    paths = [p for p, _ in iter_controls()]
    assert set(leaf_fields(Scenario)) - {re.sub(r"\[\]", "", p) for p in paths} == {
        "schema_version", "products.picture", "rivals.picture"} and len(paths) == len(set(paths))
    assert "audience.people" in paths and "products[].price_minor" in paths
    assert not [c.label for _, c in iter_controls() if not c.label
                or re.search(r"tick|agent|ctr|cpm", c.label, re.I)]
    assert {c.step for _, c in iter_controls()} == {1, 2, 3, 5}


def test_the_currencies_are_the_published_ones():
    assert len(CURRENCIES) == 1 + 29 + 5
    assert {c for c, d in CURRENCIES.items() if d == 0} == {"JPY", "KRW", "ISK"}
    assert {c for c, d in CURRENCIES.items() if d == 3} == {"KWD", "BHD", "JOD", "OMR", "TND"}


@pytest.mark.parametrize("text,code,minor", [
    ("1200.50", "USD", 120050), ("1200", "JPY", 1200), ("1.234", "KWD", 1234)])
def test_money_round_trips(text, code, minor):
    assert to_minor(text, code) == minor and to_major(minor, code) == Decimal(text)


@pytest.mark.parametrize("text,code,why", [
    ("12.5", "JPY", "JPY has no decimals"), ("1.234", "USD", "USD has 2 decimals"),
    ("NaN", "USD", "not an amount"), ("1,200", "USD", "not an amount"),
    ("", "USD", "not an amount"), ("1", "XXX", "XXX")])
def test_money_refuses_impossible_amounts(text, code, why):
    with pytest.raises(ValueError, match=why):
        to_minor(text, code)


def test_a_dollar_default_is_never_used_for_yen():
    assert scenario(currency="USD").currency == "USD"
    assert scenario(currency="JPY", market_cpm_minor=1200).currency == "JPY"
    with pytest.raises(ValidationError, match="Enter a market price in JPY."):
        scenario(currency="JPY")


def test_sales_cannot_exceed_the_audience():
    with pytest.raises(ValidationError, match="Normal weekly sales can't be more than the number of people"):
        scenario(people=200, weekly_sales=201)


@pytest.mark.parametrize("change,why", [
    ({"product": 1}, "Campaign 1 needs a product from the list"),
    ({"budget_minor": 10.5}, "whole number|fractional part"),
    ({"budget_minor": -1}, "greater than or equal to 0"),
    ({"only_ages": ["18-24", "18-24"]}, "more than once"),
    ({"budgett": 1}, "Extra inputs"),
])
def test_mistakes_in_a_file_are_named(change, why):
    with pytest.raises(ValidationError, match=why):
        scenario(**change)


@pytest.mark.parametrize("part,change,line", [
    (None, {"currency": None}, "currency: Field required"),
    ("audience", {"similarity": 0.2}, "audience.similarity: Extra inputs are not permitted"),
    ("audience", {"connections": 7}, "audience.connections: Input should be a multiple of 2"),
    ("products", {"category": "software"},
     "products.0.category: Input should be 'online_shop', 'retail' or 'other'")])
def test_an_older_file_gets_one_clear_line(part, change, line):
    doc = json.loads(scenario().model_dump_json())
    at = doc if part is None else doc[part][0] if part == "products" else doc[part]
    at |= change
    if at.get("currency", "") is None:
        del at["currency"]
    with pytest.raises(ValueError) as e:
        read_scenario(json.dumps(doc))
    assert str(e.value).splitlines() == [line]


def test_a_saved_scenario_reads_back_the_same():
    s = scenario(weekly_sales=40)
    assert Scenario.model_validate_json(s.model_dump_json()) == s
    assert s.audience.ages == ["18-24", "25-34", "35-49", "50-64", "65+"]
