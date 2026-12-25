"""What one ad view costs, drawn around a market price the user enters.

Prices come from a hash of the seed, person and hour, not from a random stream,
so adding a campaign or changing its limit never shifts another random draw.
"""

from __future__ import annotations

import hashlib
import math
from statistics import NormalDist

from socio_sim.ads.campaigns import Campaign

#: Scenario assumption: how much prices vary between views (sigma of the log).
MARKET_PRICE_SPREAD = 0.5


def seeded_uniform(*key: object) -> float:
    """The same number in (0, 1) for the same key, always."""
    digest = hashlib.blake2s("|".join(map(str, key)).encode(), digest_size=8).digest()
    return ((int.from_bytes(digest, "big") >> 12) + 0.5) / 2**52


def market_price(campaign: Campaign, root_seed: int, replicate: int,
                 person: int, tick: int) -> float:
    """Price of showing this person one ad this hour. Averages `market_cpm` per
    thousand; one person and hour is equally dear or cheap for every campaign."""
    z = NormalDist().inv_cdf(seeded_uniform(root_seed, replicate, "price", person, tick))
    s = MARKET_PRICE_SPREAD
    # Windows and Linux differ in the last digits of exp and log. Prices are logged, so
    # without rounding the same run would have another fingerprint on each.
    return campaign.market_cpm / 1000 * round(math.exp(s * z - s * s / 2), 6)
