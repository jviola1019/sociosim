"""A budget lasts for the whole campaign, and nothing happens after its end."""

from tests.ad_week import camp, run_ads, run_week


def test_a_tight_budget_lasts_the_whole_week():
    r = run_week([camp("a", market_cpm=8.0, budget=20.0, active_ticks=168)])["a"]
    assert 19.9 <= r.spend <= 20.0
    assert all(0.12 <= day / r.spend <= 0.17 for day in r.spend_by_day)


def test_nothing_happens_after_the_campaign_ends():
    log = run_ads([camp("a", market_cpm=8.0, active_ticks=72)]).log
    assert max(e["tick"] for k in ("ad_opportunity", "ad_auction") for e in log.by_kind(k)) == 71


def test_people_are_still_counted_while_the_budget_waits():
    """Otherwise the ad-free group would be compared with a different crowd."""
    waiting, flush = (run_ads([camp("a", market_cpm=8.0, budget=b, active_ticks=168)]).log
                      for b in (1.0, 1e6))
    seen = [{e["actor_id"] for e in log.by_kind("ad_opportunity")} for log in (waiting, flush)]
    assert seen[0] == seen[1]
