"""How often the rule passes a trait on shuffled households: placebo.py FOLDER SEED RUNS."""

import sys
import numpy as np
import pandas as pd
from scipy import stats
from data import ALL, ce

H = ce(sys.argv[1] + "/ce.csv")
H = H[(H.food > 0) & (H.housing > 0)].reset_index(drop=True)
rng = np.random.default_rng(int(sys.argv[2]))
N = int(sys.argv[3])
Y = np.c_[
    np.log(H.total),
    np.log(H.food),
    np.log(H.housing),
    (H.footwear > 0) * 1.0,
    (H.tobacco > 0) * 1.0,
]
bi = [0, 0, 0, 1, 1]
X = pd.concat(
    [
        pd.Series(1.0, H.index, name="c"),
        pd.get_dummies(H.months, prefix="m", drop_first=True, dtype=float),
    ]
    + [pd.get_dummies(H[t], prefix=t, prefix_sep="=", drop_first=True, dtype=float) for t in ALL],
    axis=1,
)
ix = {t: [i for i, c in enumerate(X) if c.startswith(t + "=")] for t in ALL}
X = X.to_numpy()
n = len(X)
al = np.arange(X.shape[1])
mo = H.months.to_numpy()


def hc(Xa, ya):
    inv = np.linalg.inv(Xa.T @ Xa)
    B = inv @ Xa.T @ ya
    E = ya - Xa @ B
    return B, [inv @ (Xa.T * (E[:, j] ** 2)) @ Xa @ inv for j in range(ya.shape[1])]


def pw(B, V, j, i):
    b = B[i, j]
    return stats.chi2.sf(b @ np.linalg.solve(V[j][np.ix_(i, i)], b), len(i))


P = naive = tests = any_ = 0
for r in range(N):
    pm = np.arange(n)
    for m in np.unique(mo):
        w = np.where(mo == m)[0]
        pm[w] = rng.permutation(w)
    y = Y[pm]
    hf = rng.random(n) < 0.5
    f = rng.integers(0, 5, n)
    a = hc(X, y)
    h1 = hc(X[hf], y[hf])
    h2 = hc(X[~hf], y[~hf])

    def oof(c):
        p = np.zeros_like(y)
        for k in range(5):
            tr = f != k
            p[~tr] = X[~tr][:, c] @ np.linalg.lstsq(X[tr][:, c], y[tr], rcond=None)[0]
        return (y - p) ** 2

    L = oof(al)
    T_ = [(pw(*a, j, ix[t]), t, j) for t in ALL for j in range(5)]
    naive += sum(p < 0.05 for p, _, _ in T_)
    tests += len(T_)
    T_.sort()
    run = 0
    got = 0
    for i, (p, t, j) in enumerate(T_):
        run = max(run, min(1, (len(T_) - i) * p))
        if run < 0.05:
            d = (oof(np.setdiff1d(al, ix[t])) - L)[:, j]
            b = np.r_[0, a[0][ix[t], j]]
            m = np.exp(b) if not bi[j] else y[:, j].mean() + b - b.mean()
            if (
                max(pw(*h1, j, ix[t]), pw(*h2, j, ix[t])) < 0.05
                and m.max() / m.min() >= 1.2
                and d.mean() - 1.96 * d.std() / n**0.5 > 0
            ):
                P += 1
                got = 1
    any_ += got
print(
    f"shuffled runs {N}, trait x outcome tests {tests}, p<.05 without correction {naive}, full-rule passes {P}, runs with any pass {any_}"
)
