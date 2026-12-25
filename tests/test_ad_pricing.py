"""Ad views are priced against a market price the user enters."""

import math
from types import SimpleNamespace

import pytest

from socio_sim.ads import pricing
from socio_sim.ads.campaigns import Campaign, campaign_to_spec, campaigns_from_specs
from tests.ad_week import camp, run_week


def test_average_cost_is_what_the_user_typed():
    r = run_week([camp("a", market_cpm=8.0)])["a"]
    assert r.spend / r.views * 1000 == pytest.approx(8.0, rel=0.02)


def test_paying_more_wins_more_views():
    v = [run_week([camp("a", market_cpm=8.0, max_cpm=m)])["a"].views
         for m in (4.0, 8.0, 16.0, None)]
    assert v == sorted(v) and v[0] < 0.25 * v[3]


def test_identical_campaigns_share_views_evenly():
    r = run_week([camp("a", market_cpm=8.0), camp("b", market_cpm=8.0)])
    assert abs(r["a"].views - r["b"].views) < 0.05 * r["a"].views


def test_the_higher_limit_wins_and_pays_the_other_ones():
    r = run_week([camp("a", market_cpm=8.0, max_cpm=20.0), camp("b", market_cpm=8.0, max_cpm=40.0)])
    assert r["b"].views > 5 * r["a"].views      # "a" gets those kept free of "b"'s ads
    assert 18 < r["b"].spend / r["b"].views * 1000 < 20.5


def test_spending_never_passes_the_budget():
    r = run_week([camp("a", market_cpm=8.0, max_cpm=20.0, budget=1.0),
                  camp("b", market_cpm=8.0, max_cpm=20.0, budget=2.0)])
    assert 0.99 < r["a"].spend <= 1.0 and 1.99 < r["b"].spend <= 2.0


def test_currency_size_does_not_change_decisions():
    usd, jpy = (run_week([camp("a", market_cpm=8.0 * k, budget=20.0 * k)])["a"] for k in (1, 150))
    assert (usd.views, usd.clicks) == (jpy.views, jpy.clicks)


@pytest.mark.parametrize("way", [0, math.inf])
def test_prices_are_the_same_on_every_computer(monkeypatch, way):
    """Windows and Linux differ in the last digit of some exponentials. Prices are
    part of the events, so one such digit would change the fingerprint of a run."""
    def prices():
        return [pricing.market_price(camp("a", market_cpm=8.0), 42, 0, p, 0) for p in range(3000)]
    here = prices()
    monkeypatch.setattr(pricing, "math", SimpleNamespace(exp=lambda x: math.nextafter(math.exp(x), way)))
    assert prices() == here


def test_mixed_pricing_is_refused():
    with pytest.raises(ValueError, match="every campaign or on none"):
        run_week([camp("a", market_cpm=8.0), camp("b")])


def test_old_campaign_records_are_unchanged():
    spec = campaign_to_spec(Campaign(id="a", advertiser="A", bid=2.0, budget=100.0))
    assert not {"market_cpm", "max_cpm"} & set(spec)
    assert campaigns_from_specs([spec])[0].market_cpm is None


def test_new_campaign_records_keep_their_prices():
    [again] = campaigns_from_specs([campaign_to_spec(camp("a", market_cpm=8.0, max_cpm=16.0))])
    assert (again.market_cpm, again.max_cpm) == (8.0, 16.0)
