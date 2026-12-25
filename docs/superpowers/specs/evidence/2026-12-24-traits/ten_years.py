"""Does the 2015 pattern still describe 2025? ten_years.py FOLDER (spending_2025.csv is beside it)."""

import pathlib
import sys

import numpy as np
import pandas as pd

from data import ce

new = pd.read_csv(pathlib.Path(__file__).with_name("spending_2025.csv"), dtype={"group": str})
h = ce(sys.argv[1] + "/ce.csv")
order = h.sort_values("FINCBTAX")
fifth = np.ceil(5 * order.FINLWT21.cumsum() / order.FINLWT21.sum()).clip(1, 5).astype(int)
bands = pd.cut(h.AGE, [0, 24, 34, 44, 54, 64, 200])
bands = bands.cat.rename_categories(["18-24", "25-34", "35-44", "45-54", "55-64", "65+"])
work = h.OCCUCODE.where(h.INCOMEY != 5, 0)
job = [work == 0, work.between(1, 3), work.between(4, 7), work.between(8, 10), work == 12]
job += [work == 11, h.INCNONWK == 1]
names = ["Self-employed", "Managers and professionals", "Office and sales", "Service"]
names += ["Construction and mechanics", "Operators and laborers", "Retired"]
old = {
    "income": fifth.astype(str),
    "age": bands.astype(str),
    "education": h.education,
    "family": h.family.replace({"Single": "Single and other", "Other": "Single and other"}),
    "job": pd.Series(np.select(job, names, "Other"), h.index),
    "area": pd.Series(np.where(h.BLS_URBN == 2, "Rural", "Urban"), h.index),
}
rows = []
for (trait, kind), g in new.groupby(["trait", "kind"], sort=False):
    everyone = np.average(h[kind], weights=h.FINLWT21)
    for r in g.itertuples():
        k = old[trait] == r.group
        then = np.average(h[kind][k], weights=h.FINLWT21[k]) / everyone
        rows.append((trait, kind, r.group, then, r.mean / r.everyone, r.se / r.everyone))
d = pd.DataFrame(rows, columns=["trait", "kind", "group", "then", "now", "se"])
d["miss"], d["flat"] = (d.then - d.now).abs(), (1 - d.now).abs()
t = d.groupby(["trait", "kind"], sort=False)[["miss", "flat"]].mean()
t["better"] = t.miss < t.flat
print("average miss against 2025: the 2015 pattern, and 'everyone the same'")
print(t.round(3).to_string())
print(f"all {len(d)} groups: {d.miss.mean():.3f} against {d.flat.mean():.3f}")
print("same side of average:", int((((d.then > 1) == (d.now > 1)) | (d.flat < 2 * d.se)).sum()))
print(d[d.kind == "footwear"].round(2).to_string(index=False))
