"""Women and men living alone; gaps multiplied or fitted together; groups found and rechecked."""

import sys
import warnings
import numpy as np
import pandas as pd
import statsmodels.api as sm
from sklearn.tree import DecisionTreeRegressor, export_text
from data import ALL, ce

warnings.filterwarnings("ignore")
alone = ce(sys.argv[1] + "/ce.csv")
alone = alone[alone.family == "Single"].reset_index(drop=True)
rng = np.random.default_rng(7)
hf = rng.random(len(alone)) < 0.5
fo = rng.integers(0, 5, len(alone))
M = np.c_[
    (alone.gender == "Woman") * 1.0,
    np.ones(len(alone)),
    pd.get_dummies(alone.months, drop_first=True, dtype=float),
    np.hstack(
        [
            pd.get_dummies(alone[t], drop_first=True, dtype=float)
            for t in ("age", "income", "job", "education", "area")
        ]
    ),
]
for nm, y in (
    ("shoes bought", (alone.footwear > 0) * 1.0),
    ("shoes $", alone.footwear * 1.0),
    ("food $", alone.food),
    ("tobacco bought", (alone.tobacco > 0) * 1.0),
):
    y = y.to_numpy()

    def f(s):
        return sm.GLM(y[s], M[s], family=sm.families.Poisson()).fit(cov_type="HC1")

    a, b, c = f(hf | True), f(hf), f(~hf)

    def oof(X):
        p = np.zeros(len(y))
        for k in range(5):
            tr = fo != k
            p[~tr] = sm.GLM(y[tr], X[tr], family=sm.families.Poisson()).fit().predict(X[~tr])
        return 2 * (np.where(y > 0, y * np.log(np.where(y > 0, y, 1) / p), 0) - (y - p))

    d = oof(M[:, 1:]) - oof(M)
    r = np.exp(abs(a.params[0]))
    lo = d.mean() - 1.96 * d.std() / len(d) ** 0.5
    print(
        f"{nm:15s} p={a.pvalues[0]:.1e} halves {b.pvalues[0]:.1e} {c.pvalues[0]:.1e} ratio {r:.2f} helps unseen {lo > 0} -> {'PASS' if a.pvalues[0] * 4 < 0.05 and max(b.pvalues[0], c.pvalues[0]) < 0.05 and r >= 1.2 and lo > 0 else 'no'}"
    )
H = ce(sys.argv[1] + "/ce.csv")
H["shoes"] = H.footwear
print("\nMULTIPLYING SEPARATE GAPS vs THE JOINT MODEL (typical = 1.00)")
S = [
    (
        "Top fifth income, advanced degree, manager, couple",
        dict(
            income="5 highest",
            education="6 Advanced",
            job="Managers, professionals",
            family="Couple",
        ),
    ),
    (
        "Lowest fifth income, no diploma, not working, single",
        dict(income="1 lowest", education="1 No diploma", job="Not working", family="Single"),
    ),
    (
        "Top fifth income, bachelor, manager, child 6-17",
        dict(
            income="5 highest",
            education="5 Bachelor",
            job="Managers, professionals",
            family="Oldest 6-17",
        ),
    ),
]
for col in ("total", "food", "shoes"):
    X = pd.concat(
        [pd.Series(1.0, H.index, name="c")]
        + [
            pd.get_dummies(H[t], prefix=t, prefix_sep="=", drop_first=True, dtype=float)
            for t in ALL
        ],
        axis=1,
    )
    m = sm.GLM(H[col], X, family=sm.families.Poisson()).fit()
    pr = m.predict(X)
    for n, c in S:
        k = np.logical_and.reduce([H[a] == b for a, b in c.items()])
        raw = np.prod([H[col][H[a] == b].mean() / H[col].mean() for a, b in c.items()])
        print(
            f"{col:6s} {n:55s} n={k.sum():4d} actual x{H[col][k].mean() / H[col].mean():.2f}  joint x{pr[k].mean() / H[col].mean():.2f}  separate gaps multiplied x{raw:.2f}"
        )
print("\nGROUPS FOUND IN ONE HALF, CHECKED IN THE OTHER")
D = pd.get_dummies(H[[t for t in ALL if t != "region"]], prefix_sep="=", dtype=float)
rng = np.random.default_rng(3)
h = rng.random(len(H)) < 0.5
for col in ("shoes", "food"):
    y = H[col].to_numpy() * 1.0
    t = DecisionTreeRegressor(max_leaf_nodes=6, min_samples_leaf=400, random_state=0).fit(
        D[h], y[h]
    )
    leaf = t.apply(D)
    q = [
        (
            y[h & (leaf == i)].mean() / y[h].mean(),
            y[~h & (leaf == i)].mean() / y[~h].mean(),
            (leaf == i).mean(),
            i,
        )
        for i in np.unique(leaf)
    ]
    q.sort(reverse=True)
    print(
        col,
        [(round(a, 2), round(b, 2), f"{100 * c:.0f}%") for a, b, c, _ in q],
        "(found, checked, share of households)",
    )
    print(export_text(t, feature_names=list(D), decimals=1, show_weights=False))
