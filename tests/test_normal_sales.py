"""Sales a business makes without ads: an input, not a hidden habit."""

from math import sqrt
from statistics import mean

import numpy as np
import pytest

from tests.ad_week import camp, run_ads


def organic_events_of(cid, campaigns, **options):
    return [(e["tick"], e["actor_id"]) for e in run_ads(campaigns, **options).log.by_kind(
        "organic_conversion") if e["data"]["campaign_id"] == cid]


@pytest.mark.parametrize("rate", [0.0, 0.002, 0.05])
def test_organic_sales_match_the_entered_rate(rate):
    counts = [len(organic_events_of("a", [camp("a", market_cpm=8.0, baseline_daily_rate=rate)],
                                    seed=s)) for s in range(1, 7)]
    expected = rate * 1000 * 7
    assert abs(mean(counts) - expected) <= 3 * sqrt(expected / 6)


def test_one_campaigns_rate_does_not_move_anothers():
    first, second = (organic_events_of("b", [
        camp("a", market_cpm=8.0, baseline_daily_rate=r), camp("b", market_cpm=8.0)])
        for r in (0.0, 0.05))
    assert first == second and first


def test_people_keep_their_differences():
    """Doubling the average doubles everyone's chance; it does not level them."""
    ads = run_ads([camp("a", market_cpm=8.0, baseline_daily_rate=0.02)], ticks=1)
    habit = ads.personas.base_conversion
    chance = np.array([ads.organic_chance(ads.campaigns[0], p) for p in range(len(habit))])
    assert chance.mean() == pytest.approx(0.02)
    assert np.allclose(chance / habit, chance[0] / habit[0])
