"""Traits against response in four marketing data sets: response.py FOLDER bank|hill|fb|cj."""

import glob
import sys
import warnings
import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy import stats

warnings.filterwarnings("ignore")


def run(title, h, y, T, ctl=[], fam=sm.families.Binomial(), expo=None, scale=1.0, test="F"):
    h = h.reset_index(drop=True)
    y = np.asarray(y, float)
    X = pd.concat(
        [pd.Series(1.0, h.index, name="c")]
        + [
            pd.get_dummies(h[t], prefix=t, prefix_sep="=", drop_first=True, dtype=float)
            for t in T + ctl
        ],
        axis=1,
    )
    Xn = X.to_numpy()
    ix = {t: [i for i, c in enumerate(X) if c.startswith(t + "=")] for t in T + ctl}
    ex = np.ones(len(y)) if expo is None else np.asarray(expo, float)
    kw = dict(family=fam)

    def F(s, c):
        return sm.GLM(y[s], Xn[s][:, c], exposure=ex[s] if expo is not None else None, **kw).fit(
            scale=scale if scale else "X2"
        )

    al = np.arange(Xn.shape[1])
    ev = np.ones(len(y), bool)
    rng = np.random.default_rng(7)
    hf = rng.random(len(y)) < 0.5
    fold = rng.integers(0, 5, len(y))
    full = F(ev, al)
    phi = full.scale
    bin_ = isinstance(fam, sm.families.Binomial)

    def drop(s, t):
        no = np.array([c for c in al if c not in ix[t]])
        a, b = F(s, al), F(s, no)
        k = len(ix[t])
        LR = (b.deviance - a.deviance) / k / (a.scale if not scale else 1)
        return stats.f.sf(LR, k, s.sum() - len(al)) if not scale else stats.chi2.sf(LR * k, k), LR

    def oof(c):
        p = np.zeros(len(y))
        for k in range(5):
            tr = fold != k
            p[~tr] = F(tr, c).predict(Xn[~tr][:, c], exposure=ex[~tr] if expo is not None else None)
        return p

    def L(p):
        if bin_:
            p = np.clip(p, 1e-6, 1 - 1e-6)
            return -(y * np.log(p) + (1 - y) * np.log(1 - p))
        p = np.clip(p, 1e-9, None)
        return 2 * (np.where(y > 0, y * np.log(np.where(y > 0, y, 1) / p), 0) - (y - p))

    lf = L(oof(al))
    ct = np.array([0] + [i for t in ctl for i in ix[t]])
    D0 = (L(oof(ct)) - lf).mean()
    pf = oof(al) / ex
    q = pd.Series(pf).rank(pct=True, method="first") > 0.8
    print(
        f"\n=== {title}: n={len(y)}, mean {y.sum() / ex.sum():.4g}, spread {phi:.2f}; top fifth (unseen) holds {100 * y[q].sum() / y.sum():.0f}% of responses with {100 * ex[q].sum() / ex.sum():.0f}% of the reach"
    )
    ps = [(drop(ev, t), t) for t in T]
    o = sorted((p, t) for (p, _), t in ps)
    rn = 0
    adj = {}
    for i, (p, t) in enumerate(o):
        rn = max(rn, min(1, (len(o) - i) * p))
        adj[t] = rn
    for (p, LR), t in ps:
        k = len(ix[t])
        lv = [sorted(h[t].unique())[0]] + [X.columns[i].split("=", 1)[1] for i in ix[t]]
        m = []
        for g in range(k + 1):
            Z = Xn.copy()
            Z[:, ix[t]] = 0
            if g:
                Z[:, ix[t][g - 1]] = 1
            m.append(
                np.average(
                    full.predict(Z, exposure=ex if expo is not None else None) / ex, weights=ex
                )
            )
        m = np.array(m)
        V = np.zeros((k + 1, k + 1))
        V[1:, 1:] = np.asarray(full.cov_params())[np.ix_(ix[t], ix[t])]
        b = np.r_[0, np.asarray(full.params)[ix[t]]]
        sig = 0
        n = 0
        for i in range(k + 1):
            for j in range(i):
                n += 1
                sig += (
                    stats.studentized_range.sf(
                        abs(b[i] - b[j]) / np.sqrt(V[i, i] + V[j, j] - 2 * V[i, j]) * 2**0.5,
                        k + 1,
                        10000,
                    )
                    < 0.05
                )
        no = np.array([c for c in al if c not in ix[t]])
        dl = L(oof(no)) - lf
        se = dl.std() / len(dl) ** 0.5
        hp = [drop(s, t)[0] for s in (hf, ~hf)]
        ok = (
            D0 > 0
            and adj[t] < 0.05
            and max(hp) < 0.05
            and m.max() / m.min() >= 1.2
            and dl.mean() - 1.96 * se > 0
        )
        print(
            f"{t:10s} pHolm={adj[t]:.1e} halves={hp[0]:.1e},{hp[1]:.1e} x{m.max() / m.min():.2f} hi={lv[m.argmax()]} {m.max():.3g} lo={lv[m.argmin()]} {m.min():.3g} tukey {sig}/{n} {f'adds {100 * dl.mean() / D0:.1f}% [{100 * (dl.mean() - 1.96 * se) / D0:.1f},{100 * (dl.mean() + 1.96 * se) / D0:.1f}]' if D0 > 0 else 'whole model no better than the average on unseen rows'} {'PASS' if ok else ''}"
        )


D = sys.argv[1]
w = sys.argv[2]
if w == "bank":
    d = pd.read_csv(D + "/bank-full.csv", sep=";")
    d["ageb"] = pd.cut(
        d.age, [0, 24, 34, 49, 64, 99], labels=["18-24", "25-34", "35-49", "50-64", "65+"]
    ).astype(str)
    d["money"] = pd.qcut(d.balance, 5, labels=list("12345")).astype(str)
    d = d.rename(columns={"marital": "family"})
    run(
        "Bank phone campaign, signed up",
        d,
        d.y == "yes",
        ["ageb", "job", "family", "education", "money"],
    )
    run(
        "Same, month and contact type held equal",
        d,
        d.y == "yes",
        ["ageb", "job", "family", "education", "money"],
        ["month", "contact"],
    )
if w == "hill":
    d = pd.read_csv(glob.glob(D + "/Kevin*.csv")[0])
    d["area"] = d.zip_code
    d["spentb"] = d.history_segment
    run("Randomized e-mail test, visited", d, d.visit, ["segment", "area", "channel", "spentb"])
    run("Randomized e-mail test, bought", d, d.conversion, ["segment", "area", "channel", "spentb"])
    d["mail"] = (d.segment != "No E-Mail").astype(int)
    for y in ("visit", "conversion"):
        t = d.groupby(["area", "mail"])[y].agg(["mean", "size"]).unstack()
        print(y)
        print((t * 1).round(5).to_string())
        X = pd.get_dummies(d.area, drop_first=True, dtype=float)
        Z = pd.concat([X, d.mail.rename("mail").astype(float)], axis=1).assign(c=1.0)
        both = Z.assign(**{c + "x": X[c] * d.mail for c in X})
        print(
            "does the e-mail work differently by area? p=",
            stats.chi2.sf(
                sm.OLS(d[y], both)
                .fit(cov_type="HC1")
                .wald_test(np.eye(both.shape[1])[-2:], use_f=False, scalar=True)
                .statistic,
                2,
            ),
        )
        print("spend per person", d.groupby(["area", "mail"]).spend.mean().round(3).to_dict())
if w == "fb":
    d = pd.read_csv(D + "/KAG_conversion_data.csv", lineterminator="\r")
    d["interest"] = d.interest.astype(str).str.zfill(3)
    d["camp"] = d.xyz_campaign_id.astype(str)
    d = d[d.Impressions > 0]
    print(
        d[["Impressions", "Clicks", "Spent", "Total_Conversion", "Approved_Conversion"]]
        .sum()
        .to_dict(),
        d.groupby("gender")[["Impressions", "Clicks", "Approved_Conversion"]]
        .sum()
        .to_dict("index"),
    )
    for y, e in (
        ("Clicks", "Impressions"),
        ("Total_Conversion", "Impressions"),
        ("Approved_Conversion", "Impressions"),
    ):
        run(
            "Facebook ads, " + y + " per " + e,
            d,
            d[y],
            ["age", "gender", "interest"],
            ["camp"],
            sm.families.Poisson(),
            d[e],
            None,
        )
if w == "cj":
    d = pd.read_csv(D + "/cj.csv")
    d["income"] = d.income.map(
        {
            "Under 15K": "1 <25",
            "15-24K": "1 <25",
            "25-34K": "2 25-49",
            "35-49K": "2 25-49",
            "50-74K": "3 50-74",
            "75-99K": "4 75-124",
            "100-124K": "4 75-124",
        }
    ).fillna("5 125+")
    d["family"] = d.household_comp.fillna("?")
    d["ageb"] = d.age
    g = d[d.got == 1]
    run("Grocery chain, used a campaign coupon", g, g.redeemed, ["ageb", "income", "family"])
    d = d[d.sales_value > 0]
    run(
        "Grocery chain, yearly sales",
        d,
        d.sales_value,
        ["ageb", "income", "family"],
        [],
        sm.families.Gamma(sm.families.links.Log()),
        None,
        None,
    )
