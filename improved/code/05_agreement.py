"""Table 1: pairwise agreement (percent of tasks with the same label) and Cohen's kappa from the full 3x3
cross-tabulation (Table 1 note). Two modes:
  --pair A.csv B.csv      two label files (task_id,label), inner-joined on task_id
  --counts file.csv       a cross-tab in long form: panel,row_label,col_label,count (one or more panels)
"""
import argparse
import numpy as np, pandas as pd

def read_table(path, **kw):
    """pandas.read_csv that skips a first line '# MADE UP, FOR EXECUTION ONLY' (test files)."""
    with open(path, encoding="utf-8") as fh:
        skip = 1 if fh.readline().startswith("# MADE UP") else 0
    return pd.read_csv(path, skiprows=skip, **kw)

LAB = ["E0", "E1", "E2"]

def agree_kappa(m):
    m = np.asarray(m, float); n = m.sum()
    po = np.trace(m) / n
    pe = (m.sum(0) * m.sum(1)).sum() / n**2
    return 100 * po, (po - pe) / (1 - pe), n

def table(a_lab, b_lab):
    ct = pd.crosstab(a_lab, b_lab).reindex(index=LAB, columns=LAB, fill_value=0)
    return ct.values

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--pair", nargs=2)
    ap.add_argument("--counts")
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    res = []
    if a.pair:
        x = read_table(a.pair[0]); y = read_table(a.pair[1])
        j = x.merge(y, on="task_id", suffixes=("_a", "_b"))
        ag, k, n = agree_kappa(table(j.label_a, j.label_b))
        res.append({"pair": f"{a.pair[0]} vs {a.pair[1]}", "agree_pct": ag, "kappa": k, "n": n})
    if a.counts:
        c = read_table(a.counts)
        for p, d in c.groupby("panel", sort=False):
            m = d.pivot(index="row_label", columns="col_label", values="count").reindex(index=LAB, columns=LAB).fillna(0)
            ag, k, n = agree_kappa(m.values)
            res.append({"pair": p, "agree_pct": ag, "kappa": k, "n": n})
    r = pd.DataFrame(res)
    if a.out: r.to_csv(a.out, index=False)
    print(r.to_string(index=False))
