"""The click rate used when nobody enters one comes from a published table."""

import pytest

from socio_sim.evidence import scenario_assumptions
from socio_sim.scenario.click_rates import CAMPAIGNS, study_rates, typical_click_rate
from socio_sim.scenario.compile import compile_scenario
from tests.test_scenario_run import scenario


def test_typical_rates_come_from_the_table():
    assert len(CAMPAIGNS) == 15
    assert sum(views for _, views, _ in CAMPAIGNS) == 1_406_832_530
    assert sum(clicks for _, _, clicks in CAMPAIGNS) == 8_081_669
    assert [len(study_rates(c)) for c in ("other", "online_shop", "retail")] == [15, 7, 5]
    assert [typical_click_rate(c) for c in ("other", "online_shop", "retail")] == [
        0.0076, 0.0105, 0.0023]
    recorded = scenario_assumptions()["assumption.scenario.click_rate"]["value"]
    assert recorded == {c: typical_click_rate(c) for c in recorded} and len(recorded) == 3


@pytest.mark.parametrize("category,entered,used", [
    (None, None, 0.0076), ("other", None, 0.0076), ("online_shop", None, 0.0105),
    ("retail", None, 0.0023), ("retail", 0.02, 0.02), ("retail", 0, 0)])
def test_a_category_sets_the_click_rate_unless_one_is_entered(category, entered, used):
    s = scenario(click_rate=entered, rivals=[{"name": "Rival", "budget_minor": 100}])
    if category:
        s.products[0].category = category
    yours, rival = compile_scenario(s).campaign_specs
    assert yours["base_ctr"] == used
    assert rival["base_ctr"] == 0.0076
