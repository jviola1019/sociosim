"""Groups of households that spend alike, and whether each trait tells them apart."""

import sys
import warnings
import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy import stats
from sklearn.cluster import KMeans
from sklearn.metrics import adjusted_rand_score as ari, silhouette_score as sil
from data import ALL, ce

warnings.filterwarnings("ignore")
h = ce(sys.argv[1] + "/ce.csv")
h = h[(h.food > 0) & (h.housing > 0) & (h.months >= 2)].reset_index(drop=True)
n = len(h)
rng = np.random.default_rng(7)
F = pd.DataFrame(
    {
        "total": np.log(h.total),
        "food share": h.food / h.total,
        "housing share": h.housing / h.total,
        "health share": h.health / h.total,
        "shoes share": np.sqrt(h.footwear / h.total),
        "tobacco share": np.sqrt(h.tobacco / h.total),
    }
)
F = F.clip(F.quantile(0.005), F.quantile(0.995), axis=1)
Z = ((F - F.mean()) / F.std()).to_numpy()
ref = rng.multivariate_normal(np.zeros(6), np.cov(Z.T), n)
s = rng.choice(n, 3000, False)


def km(k, X, r):
    return KMeans(k, n_init=4, random_state=r).fit(X)


print("households", n)
best = None
for k in range(2, 8):
    st = []
    for r in range(4):
        c = rng.random(n) < 0.5
        st.append(ari(km(k, Z[c], r).predict(Z), km(k, Z[~c], r + 9).predict(Z)))
    q = km(k, Z, 1).labels_
    print(
        k,
        "agreement between halves",
        round(np.mean(st), 2),
        "separation",
        round(sil(Z[s], q[s]), 2),
        "separation in data with no clusters",
        round(sil(ref[s], km(k, ref, 1).predict(ref[s])), 2),
        "smallest",
        round(np.bincount(q).min() / n, 3),
    )
    if best is None or np.mean(st) >= best[0] - 0.02:
        best = (max(np.mean(st), best[0] if best else 0), k, q)
k, q = best[1:]
print("using", k)
g = h.assign(
    q=q,
    shoe=(h.footwear > 0),
    tob=h.tobacco > 0,
    fs=h.food / h.total,
    hs=h.housing / h.total,
    me=h.health / h.total,
).groupby("q")
print(
    pd.concat(
        [g.size() / n, g.total.median(), g[["fs", "hs", "me", "shoe", "tob", "footwear"]].mean()],
        axis=1,
    )
    .round(2)
    .to_string()
)
D = {t: pd.get_dummies(h[t], drop_first=True, dtype=float) for t in ALL}
X = np.c_[np.ones(n), pd.get_dummies(h.months, drop_first=True, dtype=float)]
full = np.c_[X, np.hstack([D[t] for t in ALL])]


def E(M, Y):
    r = Y - M @ np.linalg.lstsq(M, Y, rcond=None)[0]
    return r.T @ r


Q = np.eye(k)[q][:, 1:]
Ez, Eq = E(full, Z), E(full, Q)


def C(M):
    return sm.MNLogit(q, M).fit(disp=0, maxiter=60, method="newton").llf


L = C(full)
for t in ALL:
    no = np.c_[X, np.hstack([D[u] for u in ALL if u != t])]
    d = D[t].shape[1]
    Hz = E(no, Z) - Ez
    V = np.trace(Hz @ np.linalg.inv(Hz + Ez))
    sm_ = min(6, d)
    dfe = n - full.shape[1]
    a = (abs(6 - d) - 1) / 2
    b = (dfe - 6 - 1) / 2
    Fv = (2 * b + sm_ + 1) / (2 * a + sm_ + 1) * V / (sm_ - V)
    pv = stats.f.sf(Fv, sm_ * (2 * a + sm_ + 1), sm_ * (2 * b + sm_ + 1))
    ct = pd.crosstab(h[t], q)
    x2 = stats.chi2_contingency(ct)[0]
    cv = (x2 / n / min(ct.shape[0] - 1, k - 1)) ** 0.5
    LR = 2 * (L - C(no))
    print(
        f"{t:10s} MANOVA (others equal) F={Fv:.1f} p={pv:.1e} | clusters: Cramer V={cv:.2f}, others equal chi2={LR:.0f} on {d * (k - 1)} p={stats.chi2.sf(LR, d * (k - 1)):.1e}"
    )
print("\nWOMEN and MEN LIVING ALONE, others equal")
alone = ce(sys.argv[1] + "/ce.csv")
alone = alone[alone.family == "Single"].reset_index(drop=True)
print(alone.gender.value_counts().to_dict())
for nm, y, s, kd in (
    ("total $", alone.total, alone.total > 0, "p"),
    ("food $", alone.food, alone.food >= 0, "p"),
    ("housing $", alone.housing.clip(0), alone.total > 0, "p"),
    ("health $", alone.health.clip(0), alone.total > 0, "p"),
    ("shoes $", alone.footwear, alone.total > 0, "p"),
    ("shoes bought", (alone.footwear > 0) * 1.0, alone.total > 0, "p"),
    ("tobacco $", alone.tobacco, alone.total > 0, "p"),
):
    M = np.c_[
        (alone.gender == "Woman") * 1.0,
        np.ones(len(alone)),
        pd.get_dummies(alone.months, drop_first=True, dtype=float),
        np.hstack(
            [
                pd.get_dummies(alone[t], drop_first=True, dtype=float)
                for t in ("age", "income", "job", "education", "area", "region")
            ]
        ),
    ]
    r = sm.GLM(np.asarray(y, float), M, family=sm.families.Poisson()).fit(cov_type="HC1")
    b, s_ = r.params[0], r.bse[0]
    print(
        f"{nm:13s} women/men x{np.exp(b):.2f} [{np.exp(b - 1.96 * s_):.2f},{np.exp(b + 1.96 * s_):.2f}] p={r.pvalues[0]:.1e}"
    )
