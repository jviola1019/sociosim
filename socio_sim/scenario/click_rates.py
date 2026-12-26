"""Click rates of 15 US Facebook ad campaigns run in 2015.

Table 1 of Gordon, Zettelmeyer, Bhargava and Chapsky, "A Comparison of
Approaches to Advertising Measurement: Evidence from Big Field Experiments at
Facebook", Marketing Science 38(2), 2019, in the authors' version of 2018-04-12
(evidence record ev.external_aggregate.gordon_2019).

Large advertisers on one platform, years ago, and the paper does not say what
counts as a click. A starting point for a scenario, not a forecast.
"""

from statistics import median, quantiles

#: Kind of business, ad views, clicks: the table's order.
CAMPAIGNS = (
    ("retail", 39_167_679, 45_401),
    ("financial services", 577_005_340, 247_122),
    ("online_shop", 7_655_089, 48_005),
    ("retail", 14_261_207, 474_341),
    ("online_shop", 7_334_636, 89_649),
    ("telecom", 590_377_329, 5_914_424),
    ("retail", 61_248_021, 139_471),
    ("online_shop", 2_250_984, 204_688),
    ("online_shop", 35_197_874, 222_050),
    ("tech", 2_943_890, 22_390),
    ("online_shop", 11_633_187, 106_534),
    ("retail", 10_070_742, 54_423),
    ("online_shop", 2_121_967, 22_305),
    ("online_shop", 36_814_315, 471_501),
    ("retail", 8_750_270, 19_365),
)

#: "other" is everything else. The table has one campaign at most for any other
#: kind of business, too few to stand for it.
PRODUCT_CATEGORIES = ("online_shop", "retail", "other")


def study_rates(category: str) -> list[float]:
    """Clicks per view of the campaigns behind a category, lowest first."""
    return sorted(clicks / views for kind, views, clicks in CAMPAIGNS
                  if category in ("other", kind))


def typical_click_rate(category: str) -> float:
    """The middle one of `study_rates`, to a hundredth of a percent."""
    return round(median(study_rates(category)), 4)


def usual_click_rates(category: str) -> tuple[float, float]:
    """Where the middle half of `study_rates` starts and ends, rounded the same way."""
    low, _, high = quantiles(study_rates(category), n=4, method="inclusive")
    return round(low, 4), round(high, 4)
