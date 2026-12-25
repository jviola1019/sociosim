"""Joint test of every trait on each kind of spending: joint.py FOLDER OUTCOMES NUMBER [VERSION]."""

import json
import sys
import warnings
import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy import stats
from data import ALL, ce

warnings.filterwarnings("ignore")
VERSION = sys.argv[4] if len(sys.argv) > 4 else "out"
A = sys.argv[1]
H = ce(A + "/ce.csv")
if VERSION == "nodup":
    r = pd.read_csv(A + "/ce.csv", low_memory=False)
    bad = set((r[r.duplicated("NEWID", keep=False)].NEWID // 10))
    H = H[~H.cu.isin(bad)]
if VERSION == "noinc0":
    H = H[H.income != "0 none reported"]
W = VERSION == "weight"
OUTCOMES = {
    "total": (H.total > 0, lambda h: np.log(h.total), "log"),
    "food": (H.food > 0, lambda h: np.log(h.food), "log"),
    "housing": (H.housing > 0, lambda h: np.log(h.housing), "log"),
    "health": (H.health > 0, lambda h: np.log(h.health), "log"),
    "shoes bought": (H.footwear >= 0, lambda h: (h.footwear > 0) * 1.0, "bin"),
    "shoes $ buyers": (H.footwear > 0, lambda h: np.log(h.footwear), "log"),
    "shoes $ all": (H.footwear >= 0, lambda h: h.footwear * 1.0, "pois"),
    "tobacco bought": (H.tobacco >= 0, lambda h: (h.tobacco > 0) * 1.0, "bin"),
}


def design(h):
    p = [
        pd.Series(1.0, h.index, name="c"),
        pd.get_dummies(h.months, prefix="m", drop_first=True, dtype=float),
    ] + [pd.get_dummies(h[t], prefix=t, prefix_sep="=", drop_first=True, dtype=float) for t in ALL]
    X = pd.concat(p, axis=1)
    return X, {t: [i for i, c in enumerate(X) if c.startswith(t + "=")] for t in ALL}


def fit(y, X, kind, h):
    w = h.FINLWT21 / h.FINLWT21.mean() if W else np.ones(len(h))
    g = pd.factorize(h.CID)[0]
    if kind == "pois":
        return sm.GLM(y, X, family=sm.families.Poisson(), freq_weights=w).fit(
            cov_type="cluster", cov_kwds={"groups": g}
        )
    return sm.WLS(y, X, weights=w).fit(cov_type="cluster", cov_kwds={"groups": g})


def wald(b, V, ix, G):
    L = b[ix]
    k = len(ix)
    F = L @ np.linalg.solve(V[np.ix_(ix, ix)], L) / k
    return F, stats.f.sf(F, k, G - 1)


res = []
for name in sys.argv[2].split(","):
    keep, f, kind = OUTCOMES[name]
    h = H[keep].reset_index(drop=True)
    y = f(h).to_numpy()
    X, ix = design(h)
    Xn = X.to_numpy()
    r = fit(y, Xn, kind, h)
    b = np.asarray(r.params)
    V = np.asarray(r.cov_params())
    G = h.CID.nunique()
    rng = np.random.default_rng(7)
    half = rng.random(len(h)) < 0.5
    hv = []
    for s in (half, ~half):
        q = fit(y[s], Xn[s], kind, h[s])
        hv.append((np.asarray(q.params), np.asarray(q.cov_params()), h[s].CID.nunique()))
    rss = ((y - Xn @ np.linalg.lstsq(Xn, y, rcond=None)[0]) ** 2).sum()
    dfr = len(y) - Xn.shape[1]
    fold = rng.integers(0, 5, len(h))

    def oof(cols):
        p = np.zeros(len(y))
        for k in range(5):
            tr = fold != k
            if kind == "log":
                p[~tr] = Xn[~tr][:, cols] @ np.linalg.lstsq(Xn[tr][:, cols], y[tr], rcond=None)[0]
            else:
                fam = sm.families.Poisson() if kind == "pois" else sm.families.Binomial()
                p[~tr] = sm.GLM(y[tr], Xn[tr][:, cols], family=fam).fit().predict(Xn[~tr][:, cols])
        return p

    def loss(p):
        if kind == "log":
            return (y - p) ** 2
        if kind == "pois":
            return 2 * (np.where(y > 0, y * np.log(np.where(y > 0, y, 1) / p), 0) - (y - p))
        p = np.clip(p, 1e-6, 1 - 1e-6)
        return -(y * np.log(p) + (1 - y) * np.log(1 - p))

    allc = list(range(Xn.shape[1]))
    base = allc[: 1 + h.months.nunique() - 1]
    pf = oof(allc)
    lf = loss(pf)
    l0 = loss(oof(base))
    D0 = l0.mean() - lf.mean()
    amt = np.exp(y) if kind == "log" else y

    def reach(
        p,
    ):  # share of the outcome found in the fifth ranked best, months held equal by ranking inside each month count
        rk = pd.Series(p).groupby(h.months.to_numpy()).rank(pct=True, method="first").to_numpy()
        return amt[rk > 0.8].sum() / amt.sum()

    out = {"outcome": name, "n": len(y), "gain_all": D0 / l0.mean(), "reach_all": reach(pf)}
    for t in ALL:
        F, p = wald(b, V, ix[t], G)
        hp = [wald(a, c, ix[t], g)[1] for a, c, g in hv]
        no = [c for c in allc if c not in ix[t]]
        r0 = ((y - Xn[:, no] @ np.linalg.lstsq(Xn[:, no], y, rcond=None)[0]) ** 2).sum()
        k = len(ix[t])
        Fc = (r0 - rss) / k / (rss / dfr)
        lv = [sorted(h[t].unique())[0]] + [X.columns[i].split("=", 1)[1] for i in ix[t]]
        bb = np.r_[0, b[ix[t]]]
        VV = np.zeros((k + 1, k + 1))
        VV[1:, 1:] = V[np.ix_(ix[t], ix[t])]
        sh = np.r_[1 - Xn[:, ix[t]].mean(0).sum(), Xn[:, ix[t]].mean(0)]
        if kind == "bin":
            m = y.mean() + bb - (sh * bb).sum()
            ratio = m.max() / m.min()
        else:
            m = np.exp(bb)
            m = m / (sh * m).sum()
            ratio = m.max() / m.min()
        pr = []
        for i in range(k + 1):
            for j in range(i):
                se = np.sqrt(VV[i, i] + VV[j, j] - 2 * VV[i, j])
                q = abs(bb[i] - bb[j]) / se * np.sqrt(2)
                pr.append(
                    float(stats.studentized_range.sf(q, k + 1, G - 1)) if VERSION == "out" else 1.0
                )
        pn = oof(no)
        dl = loss(pn) - lf
        se = dl.std() / np.sqrt(len(dl))
        one = oof(base + ix[t])
        out[t] = dict(
            F=F,
            p=p,
            pc=float(stats.f.sf(Fc, k, dfr)),
            Fc=Fc,
            eta=(r0 - rss) / (r0),
            half=hp,
            ratio=ratio,
            hi=lv[int(m.argmax())],
            lo=lv[int(m.argmin())],
            means={a: round(float(v), 3) for a, v in zip(lv, m)},
            tuk=sum(x < 0.05 for x in pr),
            pairs=len(pr),
            d=dl.mean() / D0,
            dlo=(dl.mean() - 1.96 * se) / D0,
            dhi=(dl.mean() + 1.96 * se) / D0,
            reach_wo=reach(pn),
            reach_only=reach(one),
            alone=(l0 - loss(one)).mean() / D0,
        )
    res.append(out)
json.dump(res, open(f"{A}/{VERSION}-{sys.argv[3]}.json", "w"), default=float)
