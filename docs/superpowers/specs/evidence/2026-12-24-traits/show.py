"""Print the joint results and the four parts of the rule: show.py FOLDER [VERSION-]."""

import glob
import json
import sys

A = sys.argv[1]
pre = sys.argv[2] if len(sys.argv) > 2 else "out-"
R = [r for f in sorted(glob.glob(f"{A}/{pre}[0-9].json")) for r in json.load(open(f))]
ALL = ["age", "gender", "income", "job", "family", "education", "area", "region"]
c = sorted((r[t]["p"], r["outcome"], t) for r in R for t in ALL)
m = len(c)
run = 0
adj = {}
for i, (p, o, t) in enumerate(c):
    run = max(run, min(1, (m - i) * p))
    adj[o, t] = run
print("tests", m)
for t in ALL:
    print("\n##", t)
    for r in R:
        x = r[t]
        a = adj[r["outcome"], t] < 0.05
        b = max(x["half"]) < 0.05
        cc = x["ratio"] >= 1.2
        d = x["dlo"] > 0
        print(
            f"{r['outcome']:15s} F={x['F']:6.1f} pHolm={adj[r['outcome'], t]:.1e} eta2={x['eta']:.4f} x{x['ratio']:.2f} hi={x['hi']} lo={x['lo']} | tukey {x['tuk']}/{x['pairs']} | adds {100 * x['d']:5.1f}% [{100 * x['dlo']:.1f},{100 * x['dhi']:.1f}] alone {100 * x['alone']:.0f}% | reach all {100 * r['reach_all']:.1f} without {100 * x['reach_wo']:.1f} only {100 * x['reach_only']:.1f} | A{int(a)} B{int(b)} C{int(cc)} D{int(d)} {'PASS' if a and b and cc and d else ''}"
        )
print({r["outcome"]: (r["n"], round(100 * r["gain_all"], 1)) for r in R})
