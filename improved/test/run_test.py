"""Made-up test: builds small MADE UP files with planted values, runs the scripts, and writes only
'passed' or 'failed' per check to test/RESULT.txt. No number from these files goes anywhere else."""
import json, subprocess, sys, os
import numpy as np, pandas as pd

H = "# MADE UP, FOR EXECUTION ONLY\n"
D = "test/files/"
os.makedirs(D, exist_ok=True)
rng = np.random.default_rng(7)
res = []
def check(name, ok): res.append(f"{'passed' if ok else 'failed'}\t{name}")
def run(args):
    r = subprocess.run([sys.executable] + args, capture_output=True, text=True)
    return r.returncode == 0, r.stdout + r.stderr
def write(df, path):
    with open(path, "w") as f:
        f.write(H); df.to_csv(f, index=False)

# tasks: 40 occupations x 1 to 12 tasks
rows = []; tid = 1
for o in range(40):
    for k in range(rng.integers(1, 13)):
        rows.append({"task_id": tid, "soc": f"99-{o:04d}.00", "title": f"Occupation {o}", "task": f"Task {tid}, with a comma",
                     "task_type": rng.choice(["Core", "Supplemental", None]), "importance": rng.choice([np.nan, 2.0, 3.5, 4.0])}); tid += 1
tasks = pd.DataFrame(rows); write(tasks, D + "tasks.csv")

# requests (with a made-up prompt: the paper's own is not in the repository)
open(D + "prompt.txt", "w").write("Made up. {MODEL_FAMILY} one, {MODEL_FAMILY} two, {MODEL_FAMILY} three. Apply the rubric to the example below:\n")
ok, out = run(["code/02_requests.py", "--prompt", D + "prompt.txt", "--tasks", D + "tasks.csv", "--family", "TestFamily", "--model", "m", "--out", D + "req.jsonl"])
reqs = [json.loads(l) for l in open(D + "req.jsonl")] if ok else []
check("02 writes one request per task", ok and len(reqs) == len(tasks))
check("02 fills the model slot everywhere", ok and all("{MODEL_FAMILY}" not in r["messages"][0]["content"] and r["messages"][0]["content"].count("TestFamily") == 3 for r in reqs))
ok2, _ = run(["code/02_requests.py", "--prompt", D + "prompt.txt", "--tasks", D + "tasks.csv", "--family", "X", "--model", "m", "--task-block", "task", "--out", D + "req2.jsonl"])
check("02 task-block switch drops the occupation line", ok2 and "Occupation: Occupation" not in open(D + "req2.jsonl").read().split("example below:")[-1])

# planted labels for three annotators, with known shares; replies in mixed formats
labs = {}
for name, p in [("A", [0.6, 0.15, 0.2, 0.05]), ("B", [0.4, 0.3, 0.25, 0.05]), ("C", [0.3, 0.5, 0.15, 0.05])]:
    lab = rng.choice(["E0", "E1", "E2", "E3"], size=len(tasks), p=p)
    texts = []
    for l in lab:
        texts.append(rng.choice([f"{l}", f"Label: {l}. Explanation: made up.", f"The answer is {l[0]} {l[1]}"]))
    rep = pd.DataFrame({"custom_id": tasks.task_id.astype(str), "text": texts})
    rep.loc[0, "text"] = "no label here"
    if name == "A":
        rep.loc[1, "text"] = f"Label (E0 / E1 / E2 / E3): {lab[1]}"          # echo of the prompt's label line
        rep.loc[2, "text"] = "It could be E1, but E2 fits better."          # two distinct labels: ambiguous
    with open(D + f"rep_{name}.jsonl", "w") as f:
        f.write("# MADE UP, FOR EXECUTION ONLY\n")
        for r in rep.itertuples(index=False): f.write(json.dumps({"custom_id": r.custom_id, "text": r.text}) + "\n")
    labs[name] = lab
for e3 in ["e2", "e0", "drop"]:
    ok, _ = run(["code/03_parse.py", "--replies", D + "rep_A.jsonl", "--e3", e3, "--out", D + f"lab_A_{e3}.csv"])
    if ok:
        got = pd.read_csv(D + f"lab_A_{e3}.csv")
        exp = pd.Series(np.delete(labs["A"], [0, 2]))
        if e3 == "e2": exp = exp.replace({"E3": "E2"})
        elif e3 == "e0": exp = exp.replace({"E3": "E0"})
        else: exp = exp[exp != "E3"]
        check(f"03 parses labels (an echoed label line included), E3 switch {e3}", list(got.label) == list(exp))
    else:
        check(f"03 parses labels (an echoed label line included), E3 switch {e3}", False)
check("03 lists the ambiguous reply apart and gives it no label", len(pd.read_csv(D + "lab_A_e2.csv.ambiguous.csv")) == 1
      and 3 not in set(pd.read_csv(D + "lab_A_e2.csv").task_id))
ok, _ = run(["code/03_parse.py", "--replies", D + "rep_A.jsonl", "--ambiguous", "first", "--out", D + "lab_A_first.csv"])
check("03 ambiguous switch 'first' keeps the first label", ok and pd.read_csv(D + "lab_A_first.csv").set_index("task_id").loc[3, "label"] == "E1")
check("03 lists the unparsed reply", len(pd.read_csv(D + "lab_A_e2.csv.unparsed.csv")) == 1)
for n in ["B", "C"]:
    run(["code/03_parse.py", "--replies", D + f"rep_{n}.jsonl", "--out", D + f"lab_{n}.csv"])

# scores: independent computation
def expect(lab_path, weight):
    l = pd.read_csv(lab_path); d = tasks.merge(l, on="task_id")
    d["e1"] = (d.label == "E1").astype(float)
    if weight == "unweighted": d["w"] = 1.0
    elif weight == "core2": d["w"] = np.where(d.task_type == "Core", 2.0, 1.0)
    else: d = d[d.importance.notna()].copy(); d["w"] = d.importance
    g = d.groupby("soc").apply(lambda x: np.average(x.e1, weights=x.w), include_groups=False)
    return g.mean()
for w in ["unweighted", "core2", "importance"]:
    ok, out = run(["code/04_scores.py", "--tasks", D + "tasks.csv", "--gpt4", "none", "--weight", w,
                   "--labels", f"A={D}lab_A_e2.csv", f"B={D}lab_B.csv", f"C={D}lab_C.csv",
                   "--out", D + f"pc_{w}.csv", "--occ-out", D + f"occ_{w}.csv"])
    if not ok: check(f"04 runs, weight {w}", False); continue
    pc = pd.read_csv(D + f"pc_{w}.csv")
    e = [expect(D + "lab_A_e2.csv", w), expect(D + "lab_B.csv", w), expect(D + "lab_C.csv", w)]
    check(f"04 means equal the independent computation, weight {w}", np.allclose(pc.mean_E1.values, e))
    check(f"04 ratio is max over min, weight {w}", np.isclose(pc.max_min_ratio.iloc[0], max(e) / min(e)))
# occupation set and employment weights switches
socs = sorted(tasks.soc.unique())
open(D + "occset.txt", "w").write("\n".join(socs[:10]) + "\n")
write(pd.DataFrame({"soc": socs, "emp": rng.integers(1, 100, len(socs))}), D + "emp.csv")
ok, _ = run(["code/04_scores.py", "--tasks", D + "tasks.csv", "--gpt4", "none", "--labels", f"A={D}lab_A_e2.csv", "--occset", D + "occset.txt", "--out", D + "pc_set.csv", "--occ-out", D + "occ_set.csv"])
check("04 occupation-set switch keeps only the listed occupations", ok and pd.read_csv(D + "pc_set.csv").occupations.iloc[0] == 10)
ok, _ = run(["code/04_scores.py", "--tasks", D + "tasks.csv", "--gpt4", "none", "--labels", f"A={D}lab_A_e2.csv", "--empweights", D + "emp.csv", "--out", D + "pc_emp.csv", "--occ-out", D + "occ_emp.csv"])
if ok:
    occ = pd.read_csv(D + "occ_emp.csv").set_index("soc")["A"]; em = pd.read_csv(D + "emp.csv", skiprows=1).set_index("soc").emp
    check("04 employment-weighted mean", np.isclose(pd.read_csv(D + "pc_emp.csv").mean_E1.iloc[0], np.average(occ, weights=em.loc[occ.index])))
else:
    check("04 employment-weighted mean", False)

# agreement: pair mode equals counts mode; identical labels give kappa 1
ok, out = run(["code/05_agreement.py", "--pair", D + "lab_B.csv", D + "lab_C.csv", "--out", D + "ag_pair.csv"])
b = pd.read_csv(D + "lab_B.csv"); c = pd.read_csv(D + "lab_C.csv"); j = b.merge(c, on="task_id")
ct = pd.crosstab(j.label_x, j.label_y).stack().reset_index(); ct.columns = ["row_label", "col_label", "count"]; ct.insert(0, "panel", "BC")
write(ct, D + "ct.csv")
ok2, _ = run(["code/05_agreement.py", "--counts", D + "ct.csv", "--out", D + "ag_counts.csv"])
check("05 pair mode equals counts mode", ok and ok2 and np.allclose(pd.read_csv(D + "ag_pair.csv")[["agree_pct", "kappa"]].values, pd.read_csv(D + "ag_counts.csv")[["agree_pct", "kappa"]].values))
ok, _ = run(["code/05_agreement.py", "--pair", D + "lab_B.csv", D + "lab_B.csv", "--out", D + "ag_same.csv"])
check("05 identical labels give agreement 100 and kappa 1", ok and np.allclose(pd.read_csv(D + "ag_same.csv")[["agree_pct", "kappa"]].values, [[100, 1]]))

# DiD: persons with a planted employment effect of exposure after the post year
occs = pd.read_csv(D + "occ_unweighted.csv")[["soc", "B"]].rename(columns={"B": "E1"})
write(occs, D + "exposure.csv")
n = 60000; beta = -0.08
P = pd.DataFrame({"occ": rng.choice(occs.soc, n), "year": rng.integers(2015, 2025, n), "county": rng.integers(0, 60, n)})
P["state"] = P.county // 6
P = P.merge(occs, left_on="occ", right_on="soc").drop(columns="soc")
P["occgroup"] = P.occ.str[:2] + P.occ.str[3:5].astype(int).floordiv(10).astype(str)
for c, k in [("female", 2), ("race", 4), ("educ", 5), ("marst", 3)]: P[c] = rng.integers(0, k, len(P))
P["age"] = rng.integers(16, 65, len(P)); P["nchild"] = rng.integers(0, 4, len(P))
P["covid_cases"] = np.where(P.year >= 2020, rng.random(len(P)), 0.0); P["covid_deaths"] = np.where(P.year >= 2020, rng.random(len(P)) * 0.02, 0.0)
P["wt"] = rng.uniform(0.5, 2, len(P))
lin = 0.7 + beta * P.E1 * (P.year >= 2023) + 0.002 * (P.age - 40) + 0.01 * (P.county % 5)
P["emp"] = (rng.random(len(P)) < lin.clip(0.01, 0.99)).astype(int)
write(P, D + "persons.csv")
ok, out = run(["code/06_did.py", "--persons", D + "persons.csv", "--exposure", D + "exposure.csv", "--spec", "eq3", "--out", D + "eq3.csv"])
if ok:
    r = pd.read_csv(D + "eq3.csv", index_col=0).loc["E1_x_post"]
    check("06 eq3 runs and the planted effect lies in its 95 percent interval", abs(r.coef - beta) < 1.96 * r.se)
    check("06 eq3 sign of the planted effect recovered", r.coef < 0)
else:
    check("06 eq3 runs and the planted effect lies in its 95 percent interval", False); check("06 eq3 sign of the planted effect recovered", False)
for args, name in [(["--se", "robust"], "eq3 robust"), (["--weights"], "eq3 weighted"), (["--spec", "eq5"], "eq5 base 2022"),
                   (["--spec", "eq5", "--base", "2021"], "eq5 base 2021"), (["--spec", "eq4"], "eq4 county-year"),
                   (["--spec", "eq4", "--county-unit", "cyo"], "eq4 county-year-occupation")]:
    ok, out = run(["code/06_did.py", "--persons", D + "persons.csv", "--exposure", D + "exposure.csv", "--out", D + "x.csv"] + args)
    check(f"06 {name} runs", ok)
    if ok and "eq5" in name:
        r = pd.read_csv(D + "x.csv", index_col=0)
        base = 2021 if "2021" in name else 2022
        post = r.loc[["E1_x_2023", "E1_x_2024"], "coef"].mean(); pre = r.loc[[i for i in r.index if int(i[-4:]) < 2022 and int(i[-4:]) != base], "coef"].mean()
        check(f"06 {name}: base year omitted", f"E1_x_{base}" not in r.index)
        check(f"06 {name}: post-period coefficients below the pre-period ones (planted drop)", post < pre)

# 06 against a plain dummy-variable regression in statsmodels (small made-up sample)
import statsmodels.api as sm
S = P.sample(2500, random_state=3).copy(); S = S[S.county < 20]
write(S, D + "persons_small.csv")
def sm_fit(df, weighted, cov):
    d = df.copy(); d["E1_x_post"] = d.E1 * (d.year >= 2023)
    parts = [d[["E1_x_post", "age", "nchild", "covid_cases", "covid_deaths"]].astype(float)]
    for c in ["female", "race", "educ", "marst"]: parts.append(pd.get_dummies(d[c].astype(str), prefix=c, drop_first=True, dtype=float))
    t = d.year - d.year.min()
    parts.append(pd.get_dummies(d.state.astype(str), prefix="tr", dtype=float, drop_first=True).mul(t, axis=0))
    for c in ["occgroup", "year", "county"]: parts.append(pd.get_dummies(d[c].astype(str), prefix="fe" + c, drop_first=True, dtype=float))
    X = sm.add_constant(pd.concat(parts, axis=1)); y = d.emp.astype(float)
    mod = sm.WLS(y, X, weights=d.wt) if weighted else sm.OLS(y, X)
    r = mod.fit(cov_type="cluster", cov_kwds={"groups": pd.factorize(d.occ)[0]}) if cov == "cluster" else mod.fit(cov_type="HC1")
    return r.params["E1_x_post"], r.bse["E1_x_post"]
for weighted in [False, True]:
    for cov in ["cluster", "robust"]:
        args = ["code/06_did.py", "--persons", D + "persons_small.csv", "--exposure", D + "exposure.csv", "--se", cov, "--out", D + "cmp.csv"] + (["--weights"] if weighted else [])
        ok, _ = run(args)
        if ok:
            r = pd.read_csv(D + "cmp.csv", index_col=0).loc["E1_x_post"]
            b, se = sm_fit(S, weighted, cov)
            check(f"06 eq3 equals a dummy-variable regression, weighted={weighted}, se={cov}: coefficient", np.isclose(r.coef, b, rtol=1e-6, atol=1e-9))
            check(f"06 eq3 equals a dummy-variable regression, weighted={weighted}, se={cov}: standard error", np.isclose(r.se, se, rtol=1e-4))
        else:
            check(f"06 eq3 equals a dummy-variable regression, weighted={weighted}, se={cov}", False)
# equation 4, county-year: exposure one value per county, then a dummy-variable regression
ok, _ = run(["code/06_did.py", "--persons", D + "persons_small.csv", "--exposure", D + "exposure.csv", "--spec", "eq4", "--se", "robust", "--out", D + "cmp4.csv"])
if ok:
    E = S[S.emp == 1].groupby("county").E1.mean().rename("E1c")
    C = S.groupby(["county", "year", "state"]).agg(rate=("emp", "mean"), covid_cases=("covid_cases", "first"), covid_deaths=("covid_deaths", "first")).reset_index().merge(E.reset_index(), on="county")
    C["x"] = C.E1c * (C.year >= 2023); t = C.year - C.year.min()
    X = sm.add_constant(pd.concat([C[["x", "covid_cases", "covid_deaths"]], pd.get_dummies(C.state.astype(str), prefix="tr", dtype=float, drop_first=True).mul(t, axis=0),
                                   pd.get_dummies(C.year.astype(str), prefix="y", drop_first=True, dtype=float), pd.get_dummies(C.county.astype(str), prefix="c", drop_first=True, dtype=float)], axis=1))
    r4 = sm.OLS(C.rate, X).fit(cov_type="HC1"); o4 = pd.read_csv(D + "cmp4.csv", index_col=0).loc["E1_x_post"]
    check("06 eq4 county-year equals a dummy-variable regression with one exposure per county", np.isclose(o4.coef, r4.params["x"], rtol=1e-6) and np.isclose(o4.se, r4.bse["x"], rtol=1e-4))
else:
    check("06 eq4 county-year equals a dummy-variable regression with one exposure per county", False)
ok, _ = run(["code/06_did.py", "--persons", D + "persons_small.csv", "--exposure", D + "exposure.csv", "--spec", "eq4", "--county-exp-years", "pre", "--out", D + "x.csv"])
check("06 eq4 county exposure over pre-period years runs", ok)
# persons with no occupation count in the county employment rate
S5 = S.copy(); S5["occ"] = S5.occ.where(~((S5.emp == 0) & (rng.random(len(S5)) < 0.5)), np.nan); write(S5, D + "persons_noocc.csv")
ok, _ = run(["code/06_did.py", "--persons", D + "persons_noocc.csv", "--exposure", D + "exposure.csv", "--spec", "eq4", "--se", "robust", "--out", D + "noocc.csv"])
check("06 eq4 employment rate counts persons with no occupation", ok and np.allclose(pd.read_csv(D + "noocc.csv", index_col=0)[["coef", "se"]].values, pd.read_csv(D + "cmp4.csv", index_col=0)[["coef", "se"]].values))
ok, _ = run(["code/06_did.py", "--persons", D + "persons_small.csv", "--exposure", D + "exposure.csv", "--spec", "eq4", "--weights", "--out", D + "x.csv"])
check("06 refuses --weights with eq4 instead of ignoring it", not ok)
# a crosswalk with two soc codes per census code
cw = pd.DataFrame({"occ": ["C1", "C1", "C2"], "soc": list(occs.soc[:3])}); write(cw, D + "cw.csv")
P2 = P.copy(); P2["occ"] = rng.choice(["C1", "C2"], len(P2)); write(P2, D + "persons_cw.csv")
ok, _ = run(["code/06_did.py", "--persons", D + "persons_cw.csv", "--exposure", D + "exposure.csv", "--crosswalk", D + "cw.csv", "--out", D + "x.csv"])
check("06 runs through a crosswalk with equal weights within a census code", ok)

# a crosswalk in 6-digit SOC codes, exposure in O*NET-SOC codes: two O*NET codes share the first SOC code
e6 = pd.DataFrame({"soc": ["99-0001.00", "99-0001.01", "99-0002.00"], "E1": [0.2, 0.6, 0.9]}); write(e6, D + "exposure_8.csv")
write(pd.DataFrame({"soc": ["C1", "C2"], "E1": [0.4, 0.9]}), D + "exposure_by_hand.csv")
write(pd.DataFrame({"occ": ["C1", "C2"], "soc": ["99-0001", "99-0002"]}), D + "cw_6.csv")
ok, _ = run(["code/06_did.py", "--persons", D + "persons_cw.csv", "--exposure", D + "exposure_8.csv", "--crosswalk", D + "cw_6.csv", "--out", D + "x6.csv"])
ok2, _ = run(["code/06_did.py", "--persons", D + "persons_cw.csv", "--exposure", D + "exposure_by_hand.csv", "--out", D + "xh.csv"])
check("06 averages O*NET-SOC scores to 6 digits for a 6-digit crosswalk", ok and ok2 and np.allclose(pd.read_csv(D + "x6.csv", index_col=0)[["coef", "se"]].values, pd.read_csv(D + "xh.csv", index_col=0)[["coef", "se"]].values))

open("test/RESULT.txt", "w").write("# MADE UP, FOR EXECUTION ONLY: passed or failed per check, no numbers\n" + "\n".join(res) + f"\nsummary\t{sum(r.startswith('passed') for r in res)} of {len(res)} passed\n")
print("\n".join(res))
# remove every derived file; keep only inputs that carry the MADE UP header line
for fn in os.listdir(D):
    pth = D + fn
    with open(pth, encoding="utf-8") as fh:
        first = fh.readline()
    if not first.startswith("# MADE UP"):
        os.remove(pth)
