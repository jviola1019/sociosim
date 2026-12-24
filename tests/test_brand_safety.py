"""How often an ad sat directly beside a harmful post."""

import math

from socio_sim.analytics.metrics import brand_safety, summarize_run
from socio_sim.analytics.report import render
from socio_sim.config import RunConfig
from socio_sim.engine import Simulation
from socio_sim.logs.events import EventLog


def feeds(shown):
    """One feed per list: "AD", "ok" or "harmful", in the order they were seen."""
    log = EventLog()
    for post, categories in (("ok", ["political"]), ("harmful", ["hate"])):
        log.append(tick=0, kind="post", actor_id=9, content_id=post,
                   data={"true_categories": categories})
    for person, feed in enumerate(shown):
        for item in feed:
            log.append(tick=0, kind="impression", actor_id=person, content_id=item,
                       data={"strategy": "ad" if item == "AD" else "personalized"})
    return log


def test_only_direct_neighbours_in_the_same_feed_count():
    log = feeds([["ok", "AD", "harmful"], ["harmful", "ok", "AD"], ["AD"]])
    assert brand_safety(log) | {"ci": None} == {
        "ad_views": 3, "beside_harmful": 1, "rate": 1 / 3, "ci": None}


def test_the_same_person_an_hour_later_is_another_feed():
    log = feeds([["harmful"]])
    log.append(tick=1, kind="impression", actor_id=0, content_id="AD", data={"strategy": "ad"})
    assert brand_safety(log)["beside_harmful"] == 0


def test_no_ads_means_no_rate():
    assert math.isnan(brand_safety(feeds([["ok"]]))["rate"])


def test_a_real_run_reports_it():
    result = Simulation(RunConfig.test(jurisdictions=("US",))).run()
    summary = summarize_run(result)
    safety = summary["brand_safety"]
    assert safety["ad_views"] == sum(a["impressions"] for a in summary["ads"].values()) > 0
    assert safety["ci"][0] <= safety["rate"] <= safety["ci"][1]
    assert "Ads beside harmful posts" in render(summary, result.manifest)
