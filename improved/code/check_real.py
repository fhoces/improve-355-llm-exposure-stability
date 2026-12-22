"""Checks of the code on real numbers (public files and counts printed in the paper). Writes out/checks.txt.
None of these runs the main output: three of its four inputs are unpublished labels."""
import subprocess, sys
import numpy as np, pandas as pd
sys.path.insert(0, "code")
from importlib import import_module
agree_kappa = import_module("05_agreement").agree_kappa

L = []
def line(s): L.append(s); print(s)
def run(args): subprocess.run([sys.executable] + args, check=True, capture_output=True, text=True)

# (a) task universe
run(["code/01_tasks.py"])
t = pd.read_csv("out/tasks.csv")
line(f"(a) O*NET 30.0 task count: ours {len(t)}, paper 18,797 (Table 1 note, PDF page 29): {'MATCH' if len(t)==18797 else 'MISS'}")
line(f"    occupations in the task file: {t.soc.nunique()}; tasks with an importance rating: {t.importance.notna().sum()}")

# (b) original GPT-4 mean E1
o = pd.read_csv("inputs/occ_level.csv")
f = pd.read_csv("inputs/full_labelset.tsv", sep="\t")
f["e1"] = (f.gpt4_exposure == "E1").astype(float)
f["w2"] = np.where(f["Task Type"] == "Core", 2.0, 1.0)
un = f.groupby("O*NET-SOC Code").e1.mean()
c2 = f.assign(x=f.e1 * f.w2).groupby("O*NET-SOC Code")[["x", "w2"]].sum(); c2 = c2.x / c2.w2
diff = (o.set_index("O*NET-SOC Code").dv_rating_alpha - c2).abs().max()
for name, v in [("occ_level.csv dv_rating_alpha as published", o.dv_rating_alpha.mean()),
                ("full_labelset.tsv, core tasks counted twice", c2.mean()),
                ("full_labelset.tsv, unweighted", un.mean())]:
    line(f"(b) original GPT-4 mean E1 over {len(o)} occupations, {name}: ours {v:.4f}, paper 0.14 (Table 2 Panel C, PDF page 30): {'MATCH (rounds)' if round(v,2)==0.14 else 'MISS'}")
line(f"    occ_level.csv equals the core-twice mean of the task labels: largest gap {diff:.2e} over 923 occupations")
line(f"    the public Eloundou task file covers {len(f)} tasks of an earlier O*NET release; the paper's three new models rated the 18,797 of O*NET 30.0")

# (b2) the same through 04_scores.py
run(["code/04_scores.py", "--gpt4", "occ_level", "--out", "out/panel_c_gpt4_only.csv", "--occ-out", "out/occupation_scores_gpt4.csv"])
pc = pd.read_csv("out/panel_c_gpt4_only.csv")
line(f"    04_scores.py --gpt4 occ_level: {pc.mean_E1.iloc[0]:.4f} over {pc.occupations.iloc[0]} occupations")
for w in ["unweighted", "core2"]:
    run(["code/04_scores.py", "--gpt4", "full_labelset", "--weight", w, "--out", f"out/panel_c_gpt4_tasks_{w}.csv", "--occ-out", f"out/occupation_scores_gpt4_tasks_{w}.csv"])
    q = pd.read_csv(f"out/panel_c_gpt4_tasks_{w}.csv")
    line(f"    04_scores.py --gpt4 full_labelset --weight {w}: {q.mean_E1.iloc[0]:.4f} over {q.occupations.iloc[0]} occupations, paper 0.14: {'MATCH (rounds)' if round(q.mean_E1.iloc[0],2)==0.14 else 'MISS'}")

# (c) Figure 1 counts and Table 1
c = pd.read_csv("inputs/fig1_crosstabs.csv")
LAB = ["E0", "E1", "E2"]
marg = {}
for p, d in c.groupby("panel", sort=False):
    m = d.pivot(index="row_label", columns="col_label", values="count").reindex(index=LAB, columns=LAB)
    line(f"(c) {p}: cells sum to {int(m.values.sum())}, paper 18,797: {'MATCH' if m.values.sum()==18797 else 'MISS'}")
    rm, cm = d.row_model.iloc[0], d.col_model.iloc[0]
    marg.setdefault(rm, []).append(tuple(m.sum(1).astype(int))); marg.setdefault(cm, []).append(tuple(m.sum(0).astype(int)))
for k, v in marg.items():
    line(f"    marginals of {k} (E0, E1, E2) in its two panels: {v[0]} and {v[1]}: {'EQUAL' if v[0]==v[1] else 'DIFFER'}")
printed = {"A ChatGPT-5 vs Gemini 2.5": (73.0, 0.56), "B ChatGPT-5 vs Claude 4.5": (70.0, 0.51), "C Gemini 2.5 vs Claude 4.5": (56.9, 0.36)}
for p, d in c.groupby("panel", sort=False):
    m = d.pivot(index="row_label", columns="col_label", values="count").reindex(index=LAB, columns=LAB).values
    ag, k, n = agree_kappa(m)
    pa, pk = printed[p]
    va = 'MATCH (rounds)' if round(ag, 1) == pa else 'MISS at the printed digit'
    vk = 'MATCH (rounds)' if round(k, 2) == pk else 'MISS at the printed digits'
    line(f"(c) Table 1, {p}: agreement ours {ag:.2f} paper {pa}: {va}; kappa ours {k:.4f} paper {pk}: {vk}")

# (d) diagnostic: task-level E1 shares of the three models from the marginals (not occupation means)
line("(d) diagnostic only, task-level E1 share from the Figure 1 marginals, beside the printed occupation mean of Panel C:")
pm = {"ChatGPT-5": 0.30, "Gemini 2.5": 0.14, "Claude 4.5": 0.51}
sh = {}
for k, v in marg.items():
    sh[k] = v[0][1] / sum(v[0])
    line(f"    {k}: task share {sh[k]:.4f}; Panel C occupation mean {pm[k]}")
line(f"    max/min of the three task shares: {max(sh.values())/min(sh.values()):.3f} (Panel C ratio 3.6 is on occupation means; this is not the main output)")

# (e) text against figure
a = c[c.panel.str.startswith("A")].set_index(["row_label", "col_label"])["count"]
cc = c[c.panel.str.startswith("C")].set_index(["row_label", "col_label"])["count"]
line(f"(e) text, PDF page 13: 'Gemini assigns E0 to 3,073 tasks that Claude rates as at least E1': Figure 1 panel C gives {cc[('E1','E0')] + cc[('E2','E0')]}")
line(f"    text, PDF page 13: '2,378 tasks rated E2 by Gemini but E1 by ChatGPT-5': Figure 1 panel A, Gemini E2 and ChatGPT-5 E1 = {a[('E2','E1')]}; Gemini E2 and ChatGPT-5 E2 = {a[('E2','E2')]}")
open("out/checks.txt", "w").write("\n".join(L) + "\n")
