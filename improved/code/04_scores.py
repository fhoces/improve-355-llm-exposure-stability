"""Occupation E1 exposure by annotator and Table 2 Panel C (mean E1 and the max/min ratio).

Occupation score = share of an occupation's tasks labelled E1 ("averaging task-level labels within each
occupation", PDF pages 10 and 11). Switches:
  --weight unweighted (default, "all results reported in the main text use unweighted averages") | importance
           (O*NET IM rating, "core-weighted averages that weight tasks by their O*NET importance ratings";
           tasks with no IM rating are dropped under this switch) | core2 (core tasks counted twice, as the
           Eloundou et al. occ_level.csv is built)
  --occset all (default: every occupation with a label) | a file with one O*NET-SOC code per line
  --empweights optional CSV (soc, emp) for an employment-weighted mean across occupations (not stated; default
           unweighted)
Annotators: --labels NAME=path (task_id,label from 03_parse.py, labels of O*NET 30.0 tasks), any number.
The original GPT-4 column: --gpt4 occ_level (default: dv_rating_alpha of the Eloundou file as published) |
full_labelset (recomputed from the Eloundou task labels with --weight) | none.
"""
import argparse
import numpy as np, pandas as pd

def read_table(path, **kw):
    """pandas.read_csv that skips a first line '# MADE UP, FOR EXECUTION ONLY' (test files)."""
    with open(path, encoding="utf-8") as fh:
        skip = 1 if fh.readline().startswith("# MADE UP") else 0
    return pd.read_csv(path, skiprows=skip, **kw)

ap = argparse.ArgumentParser()
ap.add_argument("--tasks", default="out/tasks.csv")
ap.add_argument("--labels", nargs="*", default=[])
ap.add_argument("--gpt4", choices=["occ_level", "full_labelset", "none"], default="occ_level")
ap.add_argument("--elo-occ", default="inputs/occ_level.csv")
ap.add_argument("--elo-tasks", default="inputs/full_labelset.tsv")
ap.add_argument("--weight", choices=["unweighted", "importance", "core2"], default="unweighted")
ap.add_argument("--occset", default="all")
ap.add_argument("--empweights", default=None)
ap.add_argument("--out", default="out/panel_c.csv")
ap.add_argument("--occ-out", default="out/occupation_scores.csv")
a = ap.parse_args()

def occ_scores(df):
    """df: soc, label, task_type, importance -> Series of E1 share by soc."""
    d = df.copy()
    d["e1"] = (d.label == "E1").astype(float)
    if a.weight == "unweighted":
        d["w"] = 1.0
    elif a.weight == "core2":
        d["w"] = np.where(d.task_type == "Core", 2.0, 1.0)
    else:
        d = d[d.importance.notna()].copy(); d["w"] = d.importance.astype(float)
    g = d.assign(we1=d.w * d.e1).groupby("soc")[["we1", "w"]].sum()
    return g.we1 / g.w

def across(s):
    if a.occset != "all":
        keep = {l.strip() for l in open(a.occset) if l.strip()}
        s = s[s.index.isin(keep)]
    if a.empweights:
        e = read_table(a.empweights).set_index("soc")["emp"]
        j = pd.concat([s.rename("x"), e], axis=1, join="inner")
        return float(np.average(j.x, weights=j.emp)), len(j)
    return float(s.mean()), int(s.notna().sum())

tasks = read_table(a.tasks)
rows, occ_cols = [], {}
if a.gpt4 == "occ_level":
    s = read_table(a.elo_occ).set_index("O*NET-SOC Code")["dv_rating_alpha"]
    occ_cols["ChatGPT-4 (original)"] = s
elif a.gpt4 == "full_labelset":
    f = read_table(a.elo_tasks, sep="\t").rename(columns={"O*NET-SOC Code": "soc", "Task Type": "task_type", "gpt4_exposure": "label"})
    f["importance"] = np.nan
    if a.weight == "importance":
        raise SystemExit("importance weights are not available for the Eloundou task file (O*NET 27); use unweighted or core2")
    occ_cols["ChatGPT-4 (original)"] = occ_scores(f)
for spec in a.labels:
    name, path = spec.split("=", 1)
    lab = read_table(path, dtype={"task_id": int})
    d = tasks.merge(lab[["task_id", "label"]], on="task_id", how="inner")
    occ_cols[name] = occ_scores(d)
for name, s in occ_cols.items():
    m, n = across(s)
    rows.append({"annotator": name, "mean_E1": m, "occupations": n})
pc = pd.DataFrame(rows)
if len(pc) >= 2:
    pc["max_min_ratio"] = pc.mean_E1.max() / pc.mean_E1.min()
pc.to_csv(a.out, index=False)
pd.DataFrame(occ_cols).to_csv(a.occ_out, index_label="soc")
print(pc.to_string(index=False))
