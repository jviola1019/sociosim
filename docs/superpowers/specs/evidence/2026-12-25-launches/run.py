"""How much does "50 possible launches" depend on how the low and high guesses are read?

Trail shoe starter at 1,000 simulated people, seed 7. That run gave 4,010.93 clicks at the
expected click rate of 0.76%; every other number is worked out here, without random numbers
except in the check at the end. Run from the repository root:

    python docs/superpowers/specs/evidence/2026-12-25-launches/run.py
"""
import sys
from statistics import NormalDist

import numpy as np

sys.path.insert(0, ".")
from socio_sim.scenario.click_rates import study_rates  # noqa: E402

CLICKS_PER_RATE = 4010.933601849587 / 0.0076
SPEND, COST = 5000.0, 54.0
CLICK, BUY = (0.0038, 0.0076, 0.0114), (0.03, 0.05, 0.07)
QUARTER, TENTH = NormalDist().inv_cdf(0.75), NormalDist().inv_cdf(0.9)
N = 5000


def even(step):
    """N points spread evenly between 0 and 1. The steps are those of the R3 sequence."""
    return (0.5 + np.arange(1, N + 1) * step) % 1


U = [even(s) for s in (0.8191725134, 0.6710436067, 0.5497004779)]
Z = [np.array([NormalDist().inv_cdf(float(x)) for x in np.clip(u, 1e-9, 1 - 1e-9)]) for u in U]


def times(z, low, mid, high, missed=QUARTER):
    """Each guess is missed equally often; beyond it the rate keeps shrinking or growing by the same factor."""
    return np.minimum(mid * np.where(z < 0, low / mid, high / mid) ** (np.abs(z) / missed), 1)


def steps(z, low, mid, high, missed=QUARTER):
    """The same, in equal steps instead of equal factors. Can fall to zero."""
    return np.clip(mid + z / missed * np.where(z < 0, mid - low, high - mid), 0, 1)


def half(i, *g): return times(Z[i], *g)
def half_steps(i, *g): return steps(Z[i], *g)
def tenth(i, *g): return times(Z[i], *g, missed=TENTH)
def tenth_steps(i, *g): return steps(Z[i], *g, missed=TENTH)
def real_clicks(i, *g): return np.quantile(study_rates("other"), U[0]) if i == 0 else half(i, *g)
def anywhere(i, low, mid, high): return low + U[i] * (high - low)


def launches(read, price, *, same=False, luck=True):
    mean = CLICKS_PER_RATE * read(0, *CLICK) * read(0 if same else 1, *BUY)
    sales = np.maximum(np.round(mean + Z[2] * np.sqrt(mean)), 0) if luck else mean
    return sales * (price - COST) - SPEND


def fifty(kept):
    """Every hundredth of the 5,000, from the worst up: each stands for 1 in 50."""
    return np.sort(kept)[N // 100::N // 50]


WAYS = [("Inside the guesses half the time (chosen)", half, {}),
        ("  without luck in the number of sales", half, {"luck": False}),
        ("  both rates always good or bad together", half, {"same": True}),
        ("  equal steps instead of equal factors", half_steps, {}),
        ("  the 15 real campaigns' own click rates", real_clicks, {}),
        ("Each guess missed 1 time in 10", tenth, {}),
        ("  equal steps instead of equal factors", tenth_steps, {}),
        ("Never outside the guesses, anywhere between", anywhere, {})]

if __name__ == "__main__":
    print("Click rates: the 15 campaigns, and what each reading of 0.38%, 0.76% and 1.14% gives")
    print(f"  {'':44s}" + "".join(f"{q:>8.0%}" for q in (0.05, 0.1, 0.25, 0.5, 0.75, 0.9, 0.95)))
    for name, x in [("15 real campaigns", study_rates("other"))] + [
            (n, f(0, *CLICK)) for n, f, how in WAYS if not how and f is not real_clicks]:
        print(f"  {name.strip():44s}" + "".join(f"{v:>8.2%}" for v in np.quantile(x, (0.05, 0.1, 0.25, 0.5, 0.75, 0.9, 0.95))))
    for price in (129.0, 100.0, 84.0):
        fixed = [CLICKS_PER_RATE * c * b * (price - COST) - SPEND for c, b in zip(CLICK, BUY)]
        print(f"\nPrice ${price:.0f}. Left at both low, expected and high guesses: "
              + ", ".join(f"${v:,.0f}" for v in fixed))
        for name, read, how in WAYS:
            kept = launches(read, price, **how)
            a, b, m, y, z = np.quantile(kept, [0.1, 0.25, 0.5, 0.75, 0.9])
            print(f"  {name:44s} loses {np.mean(kept < 0):5.1%} ({np.sum(fifty(kept) < 0):2d} of 50)   half ${b:,.0f} to ${y:,.0f}"
                  f"   8 in 10 ${a:,.0f} to ${z:,.0f}   middle ${m:,.0f}")
    x = half(0, *CLICK)
    print("\nChecks: below low", np.mean(x < CLICK[0]), "above high", np.mean(x > CLICK[2]), "middle", round(np.median(x), 5))
    rng = np.random.default_rng(1)
    z = rng.standard_normal((2, 2_000_000))
    mean = CLICKS_PER_RATE * times(z[0], *CLICK) * times(z[1], *BUY)
    print("Loses, 2 million random launches:", [round(float(np.mean(rng.poisson(mean) * (p - COST) < SPEND)), 4) for p in (129, 100, 84)])
    print("Loses, the 5,000 fixed ones:     ", [round(float(np.mean(launches(half, p) < 0)), 4) for p in (129, 100, 84)])
