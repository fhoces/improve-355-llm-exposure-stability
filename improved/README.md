# Code for "How (un)Stable Are LLM Occupational Exposure Scores?"

The full account is in [IMPROVEMENT-REPORT.md](../IMPROVEMENT-REPORT.md).

Yin, Vu and Persico, NBER Working Paper 35110, April 2026. The authors published no code and no data. This folder
holds code written from the paper by the census project (18 and 21 December 2026) for every step behind Table 2: the labelling requests, the reply
parser, occupation exposure scores, Panel C (mean E1 by annotator and the max/min ratio), Table 1 (agreement and
Cohen's kappa) and equations 3 to 5 (the employment regressions). The three new label sets (ChatGPT-5, Gemini 2.5,
Claude 4.5 on 18,797 O*NET 30.0 tasks) are not published, so the chain cannot run to the main output (the ratio
3.6). The original GPT-4 column runs on the public Eloundou et al. files.

## Scripts (run from this folder, Python 3 with pandas and numpy)

- `code/prompt.txt`: a placeholder. Paste here the rubric of Data Appendix B (PDF pages 44 to 46), with `{MODEL_FAMILY}` where the paper prints
  "Gemini/OpenAI/Claude". It is the authors' text and is not copied here. The paper's lead-in sentence is not part of it.
- `code/01_tasks.py`: O*NET 30.0 task statements with occupation titles and importance ratings, to `out/tasks.csv`.
- `code/02_requests.py --family OpenAI --model <id> --out out/requests.jsonl [--task-block task]`: one request per
  task (custom_id = O*NET Task ID, temperature 0). Calls no model. Send the file with the provider's batch tool.
- `code/03_parse.py --replies <jsonl or csv: custom_id,text> --out labels.csv [--e3 e2|e0|drop]`: one label per task;
  an echoed "Label (E0 / E1 / E2 / E3):" line is ignored;
  replies naming two labels go to `labels.csv.ambiguous.csv` (switch `--ambiguous first`); unparsed replies in
  `labels.csv.unparsed.csv`.
- `code/04_scores.py --labels "ChatGPT-5=a.csv" "Gemini 2.5=b.csv" "Claude 4.5=c.csv" [--gpt4 occ_level|full_labelset|none]
  [--weight unweighted|importance|core2] [--occset all|file] [--empweights file]`: occupation E1 shares
  (`out/occupation_scores.csv`) and Panel C (`out/panel_c.csv`).
- `code/05_agreement.py --pair a.csv b.csv` or `--counts crosstab.csv`: agreement and kappa.
- `code/06_did.py --persons p.csv --exposure e.csv [--crosswalk c.csv] [--spec eq3|eq4|eq5] [--se cluster|robust]
  [--county-unit cy|cyo] [--county-exp-years all|pre] [--base 2022|2021] [--weights]`: equations 3, 4, 5. Fixed effects
  are absorbed by (weighted) alternating demeaning; the test checks coefficients and standard errors against a
  dummy-variable regression in statsmodels. Person file columns: emp, occ,
  occgroup, year, county, state, age, female, race, educ, marst, nchild, covid_cases, covid_deaths, wt (optional).
  The file must already be limited to 2015 to 2024 and ages 16 to 64. Persons with no occupation stay in it: they count
  in the county employment rate. Exposure file: soc, E1 (one column of `out/occupation_scores.csv`, renamed E1). A
  crosswalk (occ, soc) may use 6-digit SOC codes: the scores are then averaged to 6 digits. `--weights` works for
  equations 3 and 5 only. With the full CPS (about 9.6 million rows) the
  dense design matrix needs several GB of memory.
- `code/check_real.py`: the checks on real numbers, to `out/checks.txt`.
- `test/run_test.py`: the made-up test (files in `test/files/`, first line "MADE UP, FOR EXECUTION ONLY"); result
  `test/RESULT.txt`, passed or failed only.

Every switch and every choice the paper leaves open is in `out/choices.tsv` (choice, options, chosen, why, place
in the paper). Differences inside the paper found on the way are in `out/differences.txt`.

## Inputs and how to get them

`inputs/SOURCES.tsv` lists address, date, size and sha256 of each file.
- O*NET 30.0 Task Statements, Task Ratings, Occupation Data: public, onetcenter.org (fetched by script).
- Eloundou et al. `full_labelset.tsv` and `occ_level.csv`: public, github.com/openai/GPTs-are-GPTs (fetched).
- `inputs/fig1_crosstabs.csv`: the 27 counts of Figure 1 (PDF page 31), read by eye at 220 dpi.
- Not public: the authors' three label sets. Only the authors can share them. Making them again needs paid model
  calls, which were not made, and would give our labels, not the authors'.
- For equations 3 to 5: CPS 2015 to 2024 microdata (public through IPUMS CPS after a free registration; the paper does
  not name the file), a census-occupation to SOC crosswalk (not named in the paper), state COVID-19 cases and deaths
  (source not named). None is fetched here.

## What runs on real numbers

`out/checks.txt`: the O*NET 30.0 task count, the original GPT-4 mean E1 from the Eloundou files, and Table 1 from the
Figure 1 counts. These test the code; they do not run the main output.
