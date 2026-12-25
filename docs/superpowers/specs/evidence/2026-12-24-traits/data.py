"""One row per household from the CE data set in the R package rpms (see README)."""

import numpy as np
import pandas as pd


def ce(path):
    d = pd.read_csv(path, low_memory=False).drop_duplicates("NEWID").copy()
    d["cu"] = d.NEWID // 10
    d["months"] = (d.QINTRVMO % 3).map({1: 0, 2: 1, 0: 2})
    d = d.sort_values("NEWID")
    money = {
        "TOTEXPCQ": "total",
        "FOODCQ": "food",
        "EHOUSNGC": "housing",
        "HEALTHCQ": "health",
        "FOOTWRCQ": "footwear",
        "TOBACCCQ": "tobacco",
    }
    use = d[d.months > 0]
    g = use.groupby("cu")
    h = g.last()
    h[list(money.values())] = (g[list(money)].sum().rename(columns=money)).div(
        g.months.sum(), axis=0
    )
    h["months"] = g.months.sum()
    h["age"] = pd.cut(
        h.AGE, [0, 24, 34, 49, 64, 200], labels=["18-24", "25-34", "35-49", "50-64", "65+"]
    ).astype(str)
    h["gender"] = h.SEX.map({"F": "Woman", "M": "Man"})
    pos = h.FINCBTAX > 0
    h["income"] = "0 none reported"
    h.loc[pos, "income"] = pd.qcut(
        h.FINCBTAX[pos], 5, labels=["1 lowest", "2", "3", "4", "5 highest"]
    ).astype(str)
    h["education"] = h.EDUCA.map(
        {
            1: "1 No diploma",
            2: "1 No diploma",
            3: "1 No diploma",
            4: "2 High school",
            5: "3 Some college",
            6: "4 Associate",
            7: "5 Bachelor",
            8: "6 Advanced",
        }
    )
    h["family"] = h.FAM_TYPE.map(
        {
            1: "Couple",
            2: "Oldest under 6",
            3: "Oldest 6-17",
            4: "Oldest 18+",
            5: "Other couple",
            6: "One parent",
            7: "One parent",
            8: "Single",
            9: "Other",
        }
    )
    o = h.OCCUCODE
    h["job"] = np.select(
        [
            o.isin([1, 2, 3]),
            o.isin([4, 5, 6, 7]),
            o.isin([8, 9, 10]),
            o.isin([11, 12, 13, 14]),
            o == 15,
            h.INCNONWK == 1,
        ],
        [
            "Managers, professionals",
            "Office, sales, technical",
            "Service",
            "Manual, construction, farm",
            "Armed forces",
            "Retired",
        ],
        "Not working",
    )
    h["area"] = np.select(
        [h.BLS_URBN == 2, h.POPSIZE == 1, h.POPSIZE.isin([2, 3]), h.POPSIZE.isin([4, 5])],
        ["Rural", "Largest cities", "Mid-size cities", "Small cities"],
        "?",
    )
    h["region"] = h.REGION.map({1: "Northeast", 2: "Midwest", 3: "South", 4: "West"}).fillna("?")
    h = h[(h.job != "Armed forces") & (h.area != "?") & (h.region != "?") & (h.total > 0)]
    return h.reset_index()


T = ["gender", "income", "job", "family", "education", "area", "region"]
ALL = ["age"] + T


if __name__ == "__main__":  # data.py FOLDER: writes h.csv for check.R
    import sys

    kinds = ["total", "food", "housing", "health", "footwear", "tobacco"]
    h = ce(sys.argv[1] + "/ce.csv")
    h[["cu", "months", "CID", "FINLWT21"] + ALL + kinds].to_csv(sys.argv[1] + "/h.csv", index=False)
