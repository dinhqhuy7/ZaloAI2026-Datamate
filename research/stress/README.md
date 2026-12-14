# Stress bench

The test sets contain shops, data layouts and rulebook lines that never appear in the training set.
To see how the system copes with them, the team simulated such cases from the training set alone, without using any test data.
The bench has two parts.

**1. Simulated data layouts.** A training shop is rewritten so that its data *looks* different but *says* the same thing,
so the training answers stay correct. Each change (a "mutation") follows the ways of writing that rulebook §8 and the shop READMEs allow:
other labels for order status, payment, channel and walk-in customers, other column names (with or without a README description), columns typed without
diacritics, shuffled or extra columns, other date formats, money in thousands of đồng, order info only on the first row of an order,
order status written in the note column, report title and total rows, one sheet per month, numbers written by hand ("x2", money in words),
and `tong_hop`, which combines several of them. `goc` writes the shop out again with no change, as the baseline.
The rebuilt databases are then scored with the verified template SQL of `datamate/tests/verify_answers.py`, so this part measures
the database-building step only, not question understanding. Each question is counted as correct, wrong (a silent error, the worst case)
or blank (the database could not provide the data).

**2. New rule lines.** Five sets of self-written rulebook lines (for example "a *big order* is an order of 300,000 đồng or more"),
each with new questions. The answers are computed by hand-written SQL on the training databases. Some lines need columns outside the
standard tables (driver, area, birthday...), which simulates an unseen industry; a shop without that data gets the answer `unanswerable`.
The new lines are written as an extra rulebook section (`luat.md`, "## 11. Luật bổ sung") next to the questions.
Shops in the held-out list of `datamate/query/evaluate.py` are not used.

## Modules
| Module | What it does |
|---|---|
| `mutate.py` | Builds one simulated split per mutation: rewritten shop files and README, plus the questions, answers, rulebook and calendar of the chosen shops |
| `run.py` | For each mutation: builds the split, runs `datamate.run_all` on it (optionally with `--llm`), scores it, prints a table |
| `score.py` | Scores the databases of one split with the template SQL: correct / wrong / blank per shop |
| `report.py` | Rescores earlier runs (no rebuild) and prints a table, one row per mutation and one column per run; `--holdout` adds a table for chosen shops only |
| `diff.py` | Compares two builds of the same split question by question and prints the questions whose result changed |
| `new_rows.py` | Writes the new rule lines (`luat.md`) and their questions, answers and `meta.jsonl` (rule line of each question); `--bo` picks the set (1–5) |
| `regold.py` | After an answer function is fixed: recomputes the answers of the given rule lines, drops questions that became ties, rescores result files |
| `rule_bank.py` | Builds a "rule line -> plan" example store from sets 1–4; each JSON plan (sets 1–2) or SQL query is run and kept only if it matches the answer |

## How to run
Run from the repo root. First build the training databases (see the main [README](../../README.md)):
```bash
python -m datamate.run_all <train set>/data --out <DB folder> --skip-tables
```

Simulated data layouts (all mutations, or a few with `--muts`), then a summary table of several runs:
```bash
python -m research.stress.run <train set> <out folder> --train-out <DB folder>/<train set folder name> --shops biz_101 biz_120 --tag rules
python -m research.stress.run <train set> <out folder> --train-out <DB folder>/<train set folder name> --shops biz_101 biz_120 --tag llm --llm
python -m research.stress.report <out folder> rules llm
python -m research.stress.diff <out folder>/goc <out folder>/goc/out_rules/goc <out folder>/goc/out_llm/goc
```
One mutation only: `python -m research.stress.mutate <train set> <out folder> --train-out <DB folder>/<train set folder name> --mut ten_cot --shops biz_101`.
With `--llm`, the LLM server must be running (`DATAMATE_LLM_URL`, see [docker/README.md](../../docker/README.md)).

New rule lines, then the example store:
```bash
python -m research.stress.new_rows <train set> <DB folder>/<train set folder name> <question set folder> --bo 1
python -m research.stress.rule_bank <train set> <DB folder>/<train set folder name> <question set folder> --bo 1 --out <example store>.jsonl
```
For sets 3–4, `rule_bank.py` appends `luat.md` to each shop's rulebook before checking the SQL.
The example store is read by `datamate/query/answer.py --luat-examples`.

## Requirements
- The training set, which is not included in this repo.
- The libraries in [requirements.txt](../../requirements.txt), plus `openpyxl` (used by `mutate.py` to write Excel files, and so also needed by `run.py` and `report.py`).
- No GPU, except for `run.py --llm`.

Names, rule lines, questions and log messages are in Vietnamese, as in the rest of the code; see the term list in the main README.
