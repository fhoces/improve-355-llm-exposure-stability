"""Write one labelling request per task, from the printed rubric (Data Appendix B). No model is called.

Each line of the JSONL output: custom_id (the O*NET Task ID), model (a slot the user fills: the paper names only
"ChatGPT-5", "Gemini 2.5", "Claude 4.5"), temperature 0 (PDF page 10), and the user message:
the rubric with the model family in its slot, then the task block.
Switch --task-block: "occupation" (default: "Occupation: <title>" and "Task: <task>", as the rubric's own examples)
or "task" (the task line only). The paper does not print the block that follows "apply the above rubric to the
example below:".
"""
import argparse, json
import pandas as pd

def read_table(path, **kw):
    """pandas.read_csv that skips a first line '# MADE UP, FOR EXECUTION ONLY' (test files)."""
    with open(path, encoding="utf-8") as fh:
        skip = 1 if fh.readline().startswith("# MADE UP") else 0
    return pd.read_csv(path, skiprows=skip, **kw)

ap = argparse.ArgumentParser()
ap.add_argument("--tasks", default="out/tasks.csv")
ap.add_argument("--prompt", default="code/prompt.txt")
ap.add_argument("--family", required=True, help="text for the slot, e.g. OpenAI, Gemini or Claude")
ap.add_argument("--model", required=True, help="model identifier to put in each request (not stated in the paper)")
ap.add_argument("--task-block", choices=["occupation", "task"], default="occupation")
ap.add_argument("--out", required=True)
a = ap.parse_args()

rubric = open(a.prompt, encoding="utf-8").read()
if rubric.startswith("PASTE HERE"): raise SystemExit("code/prompt.txt: paste the prompt of the paper's Data Appendix B first")
rubric = rubric.replace("{MODEL_FAMILY}", a.family).rstrip("\n")
t = read_table(a.tasks)
n = 0
with open(a.out, "w", encoding="utf-8") as f:
    for r in t.itertuples(index=False):
        block = (f"Occupation: {r.title}\n" if a.task_block == "occupation" else "") + f"Task: {r.task}\nLabel (E0 / E1 / E2 / E3):"
        f.write(json.dumps({"custom_id": str(r.task_id), "model": a.model, "temperature": 0,
                            "messages": [{"role": "user", "content": rubric + "\n" + block}]}) + "\n")
        n += 1
print(f"requests written: {n} to {a.out}")
