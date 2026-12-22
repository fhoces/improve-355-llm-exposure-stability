# Improvement report: How (un)Stable Are LLM Occupational Exposure Scores? Evidence from Multi-Model Replication

| | |
|---|---|
| Study | How (un)Stable Are LLM Occupational Exposure Scores? Evidence from Multi-Model Replication |
| Authors | Michelle Yin, Hoa Vu and Claudia Persico, 2026 |
| Version used | NBER Working Paper 35110, April 2026, https://doi.org/10.3386/w35110 |
| Census score before | 3 of 7: method described in detail; no code or data published |
| Census score after | 4 of 7: code written by the census project, not run to the main output; mark "our code" |
| Date | 18 December 2026 (searches, code, checks); 21 December 2026 (second check, three corrections, this report) |
| Done by | Claude Opus 5.5 (searches, plan, code and checks) and Claude Opus 5.6 (second check, corrections, report), under the census project's improvement protocol |
| Cost | 10.97 dollars at API list prices: 9.55 for the plan, code and checks of 18 December and 1.42 for the second check. The estimate before the work was 3 to 8 dollars |

## 1. Summary
The paper asks three language models to rate the same 18,797 work tasks for exposure to AI, and compares them with the
original GPT-4 ratings. Mean exposure ranges from 0.14 to 0.51 across occupations, a 3.6-fold gap (Table 2, Panel C).
The authors published no code and no ratings. This work adds code for every step behind Table 2, which moves the
study from 3 to 4 of 7: code now exists, but the 3.6 cannot be computed without the authors' three sets of ratings.

## 2. What the authors published
The paper only. It has no data or code availability statement. Places searched on 18 December 2026:

- GitHub: searches on nine title and subject phrases, and on the authors' names. Nothing of the authors for this paper.
- OSF and Zenodo: nothing for this paper.
- Harvard Dataverse: nothing for this paper. One author has a deposit there on another subject.
- The NBER page: no data, code or supplement link.
- The authors' pages (one author's research page, the lab site at Northwestern, a faculty page): no data or code. A
  second faculty page refused the script.
- openICPSR and the authors' VoxEU column: not searched. Both sites refused the script.
- SSRN: a record of the paper exists there. It was not opened, under the project's rules.

## 3. What was improved
- **Rating requests** (`code/prompt.txt`, `01_tasks.py`, `02_requests.py`). They build the 18,797 tasks from O*NET 30.0
  and write one request per task with the prompt printed in Appendix B. They call no model.
- **Reading the replies** (`03_parse.py`). It turns each reply into one label and lists the replies it cannot read.
- **Main output** (`04_scores.py`). It averages the labels within each occupation, then across occupations, and gives
  the ratio of the highest to the lowest mean (Table 2, Panel C).
- **Agreement between models** (`05_agreement.py`). It computes the agreement rate and Cohen's kappa of Table 1.
- **Employment regressions** (`06_did.py`). It estimates equations 3, 4 and 5 (Table 2, Panels A and B, and Figure 2).

## 4. How it was checked
All checks were run by the census project's agents on 18 December and again on 21 December 2026. On the second date the
code was first run unchanged in a separate copy. Every output was identical.

None of these checks runs the main output. They test the code on public files and on counts the paper prints.

| Check on real numbers | Ours | Printed | Result |
|---|---|---|---|
| Tasks in O*NET 30.0 (Table 1 note) | 18,797 | 18,797 | match |
| Mean E1, original GPT-4 (Table 2, Panel C), published occupation file | 0.1418 | 0.14 | match |
| The same, from the task labels, unweighted | 0.1403 | 0.14 | match |
| Agreement, ChatGPT-5 and Gemini 2.5 (Table 1) | 72.96 | 73.0 | match |
| Kappa, same pair | 0.5628 | 0.56 | match |
| Agreement, ChatGPT-5 and Claude 4.5 | 70.09 | 70.0 | **misses the last digit** |
| Kappa, same pair | 0.5144 | 0.51 | match |
| Agreement, Gemini 2.5 and Claude 4.5 | 56.90 | 56.9 | match |
| Kappa, same pair | 0.3594 | 0.36 | match |

- The Table 1 values come from the 27 counts printed in Figure 1. Each panel sums to 18,797, and each model has the same
  totals in both of its panels. The counts were read from the figure twice, by two agents. The one miss lies between the
  paper's own table and figure, and nothing was adjusted.
- The prompt file used here equals Appendix B word for word (926 words). It is the authors' text, so it is not in this
  repository: `code/prompt.txt` says where to copy it from.
- **Execution test on made-up files: passed, 45 of 45 checks.** Planted labels are read back, and the means and the ratio
  equal a separate computation. The regressions equal a standard statistics library. No number from it is kept.

**Corrected on 21 December 2026.** Rereading the paper found three errors in the regression code. None touches the main
output or the table above. Three new tests cover them, and all three fail on the earlier code.

- The county employment rate left out people with no occupation. The paper defines it over all working-age adults.
- A standard crosswalk with 6-digit occupation codes would have matched nothing, since O*NET codes are longer. The
  scores are now averaged to 6 digits first.
- The survey-weight switch was silently ignored in the county equation. It now stops with a message.

Nine choices that were in the code but not listed were added to the list of choices.

## 5. What it does not do
- It does not reproduce the 3.6, nor the means of 0.30, 0.14 and 0.51 for the three new models. Their ratings are not
  published.
- It does not ask any model to rate tasks. New ratings would be ours, not the authors'. The paper does not give the exact
  model versions, and its own repeated runs agree on 90.1 to 99.2 percent of tasks (Table A2).
- It does not estimate the employment effects. The regression code was run on made-up files only.
- It does not judge which model's ratings are right.

The work also found differences inside the paper, listed in `out/differences.txt`. One may matter to readers of the
appendix. Table A3 describes its measure as the share of tasks labelled E1 or E2. For the three new models, the printed
means are close to E1 plus half of E2 instead. For the original GPT-4 they fit E1 plus E2. This compares averages over
tasks with averages over occupations, so it is a sign and not a proof.

## 6. Choices the paper does not state
All 29 are in `out/choices.tsv`, with the place in the paper and the reason. The ones that matter most:

- Occupations in the mean: all 923, each counted once. Switches: `--occset`, `--empweights`.
- The label E3, which the prompt offers and the tables never use: counted as E2. Switch: `--e3`.
- The text after the prompt: an occupation line and a task line, as in the prompt's own examples. Switch: `--task-block`.
- Original GPT-4 scores: the published occupation file, which counts core tasks twice. The other columns are unweighted.
  Both versions give 0.14. Switch: `--gpt4`.
- Standard errors: clustered by occupation, as the text says. The Table 2 note says robust. Switch: `--se robust`.
- Exposure enters the regressions only through its interactions with the years, as equations 3 and 5 print. If the
  occupation groups are broad, the coefficient then also picks up level differences between occupations. No switch.
- People with no occupation are left out of the individual regressions. The paper does not say how it treats them.

## 7. How to get the data
- The three new sets of ratings: held by the authors, not published. Only they can share them. Not obtained.
- O*NET 30.0 task statements, task ratings and occupation data: public, onetcenter.org. Obtained.
- The original GPT-4 ratings of Eloundou et al.: public, github.com/openai/GPTs-are-GPTs. Obtained.
- For the regressions: the Current Population Survey, 2015 to 2024, public through IPUMS after free registration. The
  paper does not name the file, the occupation crosswalk or the source of the COVID-19 counts. Not obtained.

`inputs/SOURCES.tsv` gives the address, date, size and checksum of each file obtained. The repository holds no data.

Whoever has the ratings can compare with these printed values: means of 0.30, 0.14 and 0.51, the ratio 3.6, and the 27
counts of Figure 1. The main output matches if each mean rounds to its two printed digits and the ratio to 3.6.

## 8. How to run it
Python 3 with pandas and numpy (statsmodels for the test only). Run with Python 3.11.11, pandas 2.2.3, numpy 1.26.4 and
statsmodels 0.14.6, from the folder that holds `code/`. First put the public files in `inputs/` and the prompt in
`code/prompt.txt`.

```
python3 code/check_real.py
python3 test/run_test.py
python3 code/01_tasks.py
python3 code/02_requests.py --family OpenAI --model MODEL_ID --out out/requests.jsonl
python3 code/03_parse.py --replies REPLIES.jsonl --out LABELS.csv
python3 code/04_scores.py --labels "ChatGPT-5=A.csv" "Gemini 2.5=B.csv" "Claude 4.5=C.csv"
python3 code/05_agreement.py --pair A.csv B.csv
python3 code/06_did.py --persons PERSONS.csv --exposure EXPOSURE.csv
```

The first four run on the public files. The others need the ratings or the survey data. `README.md` lists every switch.

## 9. Files
- original/: none. The authors published no code or data.
- improved/ (the files of this work): `README.md`; `code/`, the six scripts and the check on real numbers;
  `out/`, the checks, the choices and the differences inside the paper; `test/`, the execution test
  and its result; `inputs/`, the list of sources and the 27 counts read from Figure 1.
