"""Build the task universe of the paper: O*NET 30.0 task statements with occupation titles.

Paper: "We apply the Eloundou et al. (2024) rubric without modification to the O*NET 30.0 task
universe" (NBER WP 35110, PDF page 10); "18,797 O*NET task descriptions" (Table 1 note).
Output: a CSV with task_id, soc (O*NET-SOC code), title, task, task_type, importance (IM scale, may be empty).
"""
import argparse
import pandas as pd

ap = argparse.ArgumentParser()
ap.add_argument("--statements", default="inputs/onet30_task_statements.txt")
ap.add_argument("--occupations", default="inputs/onet30_occupation_data.txt")
ap.add_argument("--ratings", default="inputs/onet30_task_ratings.txt")
ap.add_argument("--out", default="out/tasks.csv")
a = ap.parse_args()

t = pd.read_csv(a.statements, sep="\t", dtype={"Task ID": int})
occ = pd.read_csv(a.occupations, sep="\t")[["O*NET-SOC Code", "Title"]]
r = pd.read_csv(a.ratings, sep="\t")
im = r[r["Scale ID"] == "IM"][["O*NET-SOC Code", "Task ID", "Data Value"]].rename(columns={"Data Value": "importance"})
t = t.merge(occ, on="O*NET-SOC Code", how="left").merge(im, on=["O*NET-SOC Code", "Task ID"], how="left")
t = t.rename(columns={"Task ID": "task_id", "O*NET-SOC Code": "soc", "Title": "title", "Task": "task", "Task Type": "task_type"})
t = t[["task_id", "soc", "title", "task", "task_type", "importance"]]
assert t.task_id.is_unique, "task ids repeat"
t.to_csv(a.out, index=False)
print(f"tasks {len(t)}; occupations {t.soc.nunique()}; with importance {t.importance.notna().sum()}; "
      f"types {t.task_type.fillna('none').value_counts().to_dict()}; titles missing {t.title.isna().sum()}")
