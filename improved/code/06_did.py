"""Equations 3, 4 and 5 of the paper (difference in differences with occupational E1 exposure).

Person file (CSV), one row per person-year, columns:
  emp (0/1), occ (detailed occupation code, matched to --exposure through --crosswalk), occgroup, year, county,
  state, age, female, race, educ, marst, nchild, covid_cases, covid_deaths, and optionally wt.
Exposure file (CSV): soc, E1 (one annotator's occupation scores, from 04_scores.py occupation_scores.csv).
Crosswalk (optional CSV: occ, soc). Without it, occ must already be the soc code. When its soc codes are 6-digit SOC
codes (11-1011) and the exposure file holds O*NET-SOC codes (11-1011.00), the scores are first averaged to 6 digits.
The person file must already be limited to 2015 to 2024 and ages 16 to 64 (PDF page 11): the script does not filter.

Equation 3 (PDF page 11): emp on E1 x Post + demographics + occupation-group, year and county fixed effects +
state linear trends + state COVID cases and deaths. Post = 2023 and 2024 (PDF page 11). Fixed effects are absorbed by
alternating demeaning; state trends and the rest are regressors.
Equation 4 (PDF page 12): county-year employment rate (share of all working-age adults in the person file, with or
without an occupation, PDF page 11) on county exposure (employment-weighted mean of E1 among the employed) x
Post + year and county fixed effects + state trends + COVID. Switch --county-unit cyo builds
county-year-occupation cells instead (the N of Table 2 Panel B, PDF page 30), from persons with
an occupation.
Equation 5 (PDF page 12): E1 x 1(year = t) for every t except the base year (--base 2022 as the text, or 2021 as the
Figure 2 note, PDF page 32).
Standard errors: --se cluster (by occupation, PDF page 11, default; by county for county-year cells) or robust
(HC1, Table 2 note, PDF page 30).
"""
import argparse
import numpy as np, pandas as pd

def read_table(path, **kw):
    """pandas.read_csv that skips a first line '# MADE UP, FOR EXECUTION ONLY' (test files)."""
    with open(path, encoding="utf-8") as fh:
        skip = 1 if fh.readline().startswith("# MADE UP") else 0
    return pd.read_csv(path, skiprows=skip, **kw)

def demean(M, groups, w=None, tol=1e-10, maxit=1000):
    """Alternating projections: remove (weighted) group means of every column of M for each grouping."""
    M = M.copy()
    w = np.ones(M.shape[0]) if w is None else np.asarray(w, float)
    codes = [pd.factorize(g)[0] for g in groups]
    for _ in range(maxit):
        delta = 0.0
        for c in codes:
            sw = np.bincount(c, w)
            for j in range(M.shape[1]):
                mu = np.bincount(c, w * M[:, j]) / sw
                M[:, j] -= mu[c]
                delta = max(delta, np.abs(mu).max())
        if delta < tol:
            break
    return M

def ols(y, X, names, fe_dof, cluster=None, w=None):
    if w is not None:
        sw = np.sqrt(w); y = y * sw; X = X * sw[:, None]
    XtX_inv = np.linalg.pinv(X.T @ X)
    b = XtX_inv @ X.T @ y
    e = y - X @ b
    n, k = X.shape
    kk = np.linalg.matrix_rank(X) + fe_dof  # rank, so collinear columns do not count
    if cluster is not None:
        cl = pd.factorize(cluster)[0]; G = cl.max() + 1
        S = np.zeros((G, k))
        np.add.at(S, cl, X * e[:, None])
        meat = S.T @ S
        c = G / (G - 1) * (n - 1) / (n - kk)
    else:
        meat = (X * e[:, None]).T @ (X * e[:, None]); c = n / (n - kk)
    V = c * XtX_inv @ meat @ XtX_inv
    tss = ((y - y.mean()) ** 2).sum()
    return pd.DataFrame({"coef": b, "se": np.sqrt(np.diag(V))}, index=names), n

def controls(d, cols_cat, cols_num):
    parts = [d[cols_num].astype(float)]
    for c in cols_cat:
        parts.append(pd.get_dummies(d[c].astype(str), prefix=c, drop_first=True, dtype=float))
    return pd.concat(parts, axis=1)

def state_trends(d):
    t = d.year - d.year.min()
    D = pd.get_dummies(d.state.astype(str), prefix="trend", dtype=float, drop_first=True)  # all trends together equal t, absorbed by year effects
    return D.mul(t, axis=0)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--persons", required=True)
    ap.add_argument("--exposure", required=True)
    ap.add_argument("--crosswalk", default=None)
    ap.add_argument("--spec", choices=["eq3", "eq4", "eq5"], default="eq3")
    ap.add_argument("--se", choices=["cluster", "robust"], default="cluster")
    ap.add_argument("--county-unit", choices=["cy", "cyo"], default="cy")
    ap.add_argument("--base", type=int, default=2022)
    ap.add_argument("--post-start", type=int, default=2023)
    ap.add_argument("--weights", action="store_true", help="use column wt (survey weights; not stated in the paper)")
    ap.add_argument("--county-exp-years", choices=["all", "pre"], default="all",
                    help="years over which the county exposure (equation 4) is averaged: all years or before --post-start")
    ap.add_argument("--out", default=None)
    a = ap.parse_args()

    p = read_table(a.persons)
    if a.weights and (a.spec == "eq4" or "wt" not in p):
        raise SystemExit("--weights needs a column wt and is available for eq3 and eq5 only")
    p = p.drop(columns=[c for c in ("E1",) if c in p.columns])  # exposure always comes from --exposure
    ex = read_table(a.exposure)[["soc", "E1"]]
    if a.crosswalk:
        cw = read_table(a.crosswalk, dtype=str)
        if not cw.soc.str.contains(".", regex=False).any():  # 6-digit SOC codes: average the O*NET-SOC scores to 6 digits
            ex = ex.assign(soc=ex.soc.astype(str).str[:7]).groupby("soc", as_index=False).E1.mean()
        p["occ"] = p.occ.astype(str)
        ex = cw.merge(ex, on="soc").groupby("occ", as_index=False).E1.mean()  # equal weights within a census code
    else:
        ex = ex.rename(columns={"soc": "occ"})
    p["occ"] = p.occ.astype(str); ex["occ"] = ex.occ.astype(str)
    everyone = p  # all working-age adults: the denominator of the county employment rate
    p = p.merge(ex, on="occ", how="inner")
    p["post"] = (p.year >= a.post_start).astype(float)
    num = ["age", "nchild", "covid_cases", "covid_deaths"]
    cat = ["female", "race", "educ", "marst"]
    w = p.wt.values.astype(float) if a.weights and "wt" in p else None

    if a.spec in ("eq3", "eq5"):
        if a.spec == "eq3":
            T = pd.DataFrame({"E1_x_post": p.E1 * p.post})
        else:
            yrs = sorted(y for y in p.year.unique() if y != a.base)
            T = pd.DataFrame({f"E1_x_{y}": p.E1 * (p.year == y) for y in yrs})
        X = pd.concat([T, controls(p, cat, num), state_trends(p)], axis=1)
        fes = [p.occgroup.values, p.year.values, p.county.values]
        y = p.emp.values.astype(float)
        cl = p.occ.values if a.se == "cluster" else None
    else:
        if a.county_unit == "cy":
            base = p[p.emp == 1] if a.county_exp_years == "all" else p[(p.emp == 1) & (p.year < a.post_start)]
            emp_w = base.groupby("county").E1.mean().rename("E1c")  # one value per county (PDF page 12: "in county c")
            c = everyone.groupby(["county", "year", "state"]).agg(rate=("emp", "mean"), covid_cases=("covid_cases", "first"),
                                                          covid_deaths=("covid_deaths", "first")).reset_index()
            c = c.merge(emp_w.reset_index(), on="county", how="inner")
            cl = c.county.values if a.se == "cluster" else None  # occupation does not exist at this level
        else:
            c = p.groupby(["county", "year", "state", "occ"]).agg(rate=("emp", "mean"), E1c=("E1", "first"),
                                                                 covid_cases=("covid_cases", "first"),
                                                                 covid_deaths=("covid_deaths", "first")).reset_index()
            cl = c.occ.values if a.se == "cluster" else None
        c["post"] = (c.year >= a.post_start).astype(float)
        X = pd.concat([pd.DataFrame({"E1_x_post": c.E1c * c.post}), c[["covid_cases", "covid_deaths"]].astype(float),
                       state_trends(c)], axis=1)
        fes = [c.year.values, c.county.values]
        y = c.rate.values.astype(float); w = None
        p = c
    names = list(X.columns)
    M = demean(np.column_stack([y, X.values]), fes, w=w)
    keep = np.abs(M[:, 1:]).max(0) > 1e-9  # drop columns absorbed by the fixed effects
    names = [n for n, k in zip(names, keep) if k]
    fe_dof = sum(len(np.unique(f)) for f in fes) - (len(fes) - 1)
    res, n = ols(M[:, 0], M[:, 1:][:, keep], names, fe_dof, cluster=cl, w=w)
    key = res[res.index.str.startswith("E1_x")]
    print(f"spec {a.spec}, N {n}, se {a.se}"); print(key.to_string())
    if a.out:
        key.assign(N=n, spec=a.spec, se_type=a.se).to_csv(a.out)

if __name__ == "__main__":
    main()
