# Improvement of "How (un)Stable Are LLM Occupational Exposure Scores? Evidence from Multi-Model Replication" (Yin, Vu and Persico)

NBER Working Paper 35110, April 2026.

**What was improved, and how it was checked: see the report, [IMPROVEMENT-REPORT.md](IMPROVEMENT-REPORT.md).**

This repository holds the code of one improvement made by the census of quantitative analyses of AI and the US economy.
It holds code, notes, a test and the 27 counts printed in the paper's Figure 1, and no other data.

| Folder | What it holds | Who wrote it |
|---|---|---|
| `original/` | A README: the authors published no code or ratings, and where we looked | (nothing of the authors' to copy) |
| `improved/` | Python code for every step behind Table 2, every unstated choice a switch, checks on public files, and a test on made-up files | the census project |

## How to get the data

- **The three new sets of ratings** (ChatGPT-5, Gemini 2.5, Claude 4.5): not published. Only the authors can share them.
- **O*NET 30.0** (tasks, task ratings, occupations): public, https://www.onetcenter.org/.
- **The original GPT-4 ratings** (Eloundou and others): public, https://github.com/openai/GPTs-are-GPTs.
- **Current Population Survey** for the regressions: https://cps.ipums.org/, free with registration.

Addresses and checksums of the files used are in `improved/inputs/SOURCES.tsv`.

## Running

Python 3 with pandas and numpy (statsmodels for the test only). From `improved/`, with the public files in `inputs/`:

    python3 code/check_real.py     # the checks on real numbers
    python3 test/run_test.py       # made-up files, execution test only

The other scripts and their switches are in `improved/README.md`.
