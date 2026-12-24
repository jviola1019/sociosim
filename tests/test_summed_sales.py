"""Ad sales are rare, so counting them in one run is mostly luck. Adding up each
view's known chance of a sale gives the same average with far less noise."""

from dataclasses import dataclass
from math import sqrt
from statistics import mean, stdev

import pytest

from socio_sim.ads.measure import measure_campaign
from tests.ad_week import camp, run_ads


@dataclass
class Sales:
    counted: int
    expected_in_run: float
    expected: float
    clicks: int
    expected_clicks: float


@pytest.fixture(scope="module")
def runs():
    def sales(seed):
        ads = run_ads([camp("a", market_cpm=8.0, base_ctr=0.05, base_cvr=0.2)], seed=seed)
        m = measure_campaign(ads.log, ads.campaigns[0], ads, 1000)
        return Sales(m["conversions"], m["expected_ad_sales_in_run"], m["expected_ad_sales"],
                     m["clicks"], m["expected_clicks"])
    return [sales(seed) for seed in range(1, 9)]


def test_summed_and_counted_sales_agree(runs):
    for diff in ([r.counted - r.expected_in_run for r in runs],
                 [r.clicks - r.expected_clicks for r in runs]):
        assert abs(mean(diff)) <= 3 * stdev(diff) / sqrt(len(diff))


def test_summing_removes_most_of_the_noise(runs):
    assert stdev(r.expected_in_run for r in runs) < 0.5 * stdev(r.counted for r in runs)


def test_sales_that_land_after_the_run_are_only_in_the_full_total(runs):
    assert all(0.9 * r.expected < r.expected_in_run < r.expected for r in runs)
    assert all(r.expected == pytest.approx(0.2 * r.expected_clicks) for r in runs)


def test_an_entered_click_rate_is_the_average_persons():
    """Nobody tires in this week without a feed; in a full run people do."""
    ads = run_ads([camp("a", market_cpm=8.0, base_ctr=0.04)])
    views = sum("price" in e["data"] for e in ads.log.by_kind("ad_auction"))
    assert ads.expected["a"].clicks / views == pytest.approx(0.04, rel=0.05)
