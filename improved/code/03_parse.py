"""Read model replies and turn them into one label per task.

Input: JSONL with custom_id and text (the reply), or a CSV with the same two columns.
The prompt's own line "Label (E0 / E1 / E2 / E3):" is removed if the reply echoes it; then the label E0, E1, E2 or
E3 in the reply is kept. A reply naming more than one distinct label goes to <out>.ambiguous.csv and gets no label
(switch --ambiguous first keeps its first label). The design uses three labels (PDF page 10) while
the prompt offers four (PDF page 45): switch --e3 decides: "e2" (default: counted as E2; the Eloundou task file holds
E0 to E2 only), "e0", or "drop". Replies with no label are listed in <out>.unparsed.csv.
"""
import argparse, json, re
import pandas as pd

def read_table(path, **kw):
    """pandas.read_csv that skips a first line '# MADE UP, FOR EXECUTION ONLY' (test files)."""
    with open(path, encoding="utf-8") as fh:
        skip = 1 if fh.readline().startswith("# MADE UP") else 0
    return pd.read_csv(path, skiprows=skip, **kw)

ap = argparse.ArgumentParser()
ap.add_argument("--replies", required=True)
ap.add_argument("--e3", choices=["e2", "e0", "drop"], default="e2")
ap.add_argument("--ambiguous", choices=["list", "first"], default="list",
                help="replies naming more than one distinct label: list them apart (default) or keep the first")
ap.add_argument("--out", required=True)
a = ap.parse_args()

if a.replies.endswith(".csv"):
    rep = read_table(a.replies, dtype=str)
else:
    rep = pd.DataFrame([json.loads(l) for l in open(a.replies, encoding="utf-8") if l.strip() and not l.startswith("#")])
pat = re.compile(r"\bE\s*([0-3])\b")
ECHO = re.compile(r"Label\s*\(\s*E0\s*/\s*E1\s*/\s*E2\s*/\s*E3\s*\)\s*:?", re.I)  # the prompt's own label line, if echoed
def labels_in(s):
    return [f"E{m.group(1)}" for m in pat.finditer(ECHO.sub(" ", str(s)))]
found = rep["text"].map(labels_in)
rep["n_distinct"] = found.map(lambda l: len(set(l)))
rep["label_raw"] = found.map(lambda l: l[0] if l else None)
amb = rep[rep.n_distinct > 1]
amb.to_csv(a.out + ".ambiguous.csv", index=False)
if a.ambiguous == "list":
    rep.loc[rep.n_distinct > 1, "label_raw"] = None
bad = rep[(rep.n_distinct == 0)]
bad.to_csv(a.out + ".unparsed.csv", index=False)
ok = rep[rep.label_raw.notna()].copy()
if a.e3 == "e2":
    ok["label"] = ok.label_raw.replace({"E3": "E2"})
elif a.e3 == "e0":
    ok["label"] = ok.label_raw.replace({"E3": "E0"})
else:
    ok = ok[ok.label_raw != "E3"].copy(); ok["label"] = ok.label_raw
ok = ok.rename(columns={"custom_id": "task_id"})[["task_id", "label", "label_raw"]]
ok.to_csv(a.out, index=False)
print(f"replies {len(rep)}; labelled {len(ok)}; unparsed {len(bad)}; ambiguous {len(amb)} ({a.ambiguous}); raw counts {ok.label_raw.value_counts().to_dict()}")
