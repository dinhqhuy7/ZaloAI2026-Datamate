# DataMate — team Fall to Fly, Zalo AI Challenge 2026

DataMate answers Vietnamese questions about the sales books of small shops, such as "revenue of last year's fourth quarter"
or "which customer owes the most". It reads each shop's files (CSV, XLSX, SQLite), builds a database for the shop,
and uses an LLM to answer the questions from that database.

This is the team's source code for the **DataMate** task of Zalo AI Challenge 2026.

> **Not included:** the contest data, the training data, the few-shot example store, and the model weights.
> They belong to the organiser or are too large for git. See [docker/README.md](docker/README.md) and [finetune/README.md](finetune/README.md).

## The task
Each shop has a folder of files (orders, stock, debt...) and a `README.md` describing them. A question looks like:
```json
{"id": "q_0001", "business_id": "...", "question": "...", "as_of_date": "2026-05-31"}
```
`as_of_date` is the question's "today". Each question set also comes with a `rulebook.md` (how to compute answers) and a `calendar.csv` (holidays, lunar dates).

The answer is one JSON line per question:
```json
{"id": "q_0001", "type": "number", "answer": 125000000}
```
The type is one of `number`, `percent`, `date`, `string`, `list`, `table`, `boolean`, `unanswerable` (the shop does not record that information)
or `abstain` (no answer). A correct answer scores +1, a wrong one −1, `abstain` 0.

## How it works
```mermaid
flowchart LR
    L[("Shop ledgers")] --> B["Build database"] --> DB[("DuckDB")]
    Q[("Questions")] --> C["Clean questions"]

    subgraph A["Answer"]
        J["JSON plan"] --> H["Combine"]
        S["SQL"] --> H
    end

    DB --> A
    C --> A
    H --> O["submission.jsonl"]
```

1. **Build the database** ([datamate/loader/](datamate/loader/)): read the shop's files, clean them, give the columns standard names, and save one DuckDB database per shop.
2. **Clean the questions** ([datamate/query/normalize_all.py](datamate/query/normalize_all.py)): a small model fixes typos, abbreviations and missing accents.
3. **Answer** ([datamate/query/](datamate/query/)): the LLM answers each question in two ways, as a JSON plan that Python computes and as an SQL query.
   If both agree, the answer is submitted; otherwise the system picks one or abstains.

A detailed diagram of every step: [docs/pipeline.svg](docs/pipeline.svg).

## Models
| Model | Used for | License |
|---|---|---|
| Qwen3.5-9B + LoRA | building the database, answering | Apache-2.0 |
| Qwen3.5-4B + LoRA | cleaning the questions | Apache-2.0 |

About 14.3 billion parameters in total. The two models run one after the other on the same GPUs, served by vLLM.
Exact model revisions are in [docker/README.md](docker/README.md).

## Repo structure
| Folder | Contents |
|---|---|
| [datamate/](datamate/) | The main code: `loader/` builds the databases, `query/` cleans and answers the questions |
| [docker/](docker/) | The run script `run.sh` and the `Dockerfile` |
| [finetune/](finetune/) | The synthetic-data generator and the fine-tuning code for the two models |
| [tests/](tests/) | Unit tests, no GPU or model needed |
| [docs/](docs/) | The detailed pipeline diagram |
| [research/](research/) | Research notes: data and rulebook analyses, experiments, and a test bench for unseen shops |

## Quick start
**Run the tests** (Python 3.11):
```bash
pip install -r requirements-dev.txt
pytest tests
```

**Answer without a GPU** (a simpler mode with fixed SQL templates and no LLM; questions it does not recognise get `abstain`):
```bash
pip install -r requirements.txt
python -m datamate.run_all <question set>/data --out <DB folder> --skip-tables
python -m datamate.submit <question set> <DB folder>/<question set folder name> --out submission.jsonl
```

**Full run** with both models on a GPU: see [docker/README.md](docker/README.md).

## Reading the code
Most names, prompts and log messages in the code are in Vietnamese, because the task is Vietnamese; comments and docs are in English.
`datamate/tests/verify_answers.py` is used at run time (by `compose.py` and `submit.py`), not a test.

Common Vietnamese terms:

| Term | Meaning |
|---|---|
| `don`, `dong_ban`, `ton`, `no` | order, sales line, stock, debt (the views `v_don`, `v_dong_ban`, `v_ton`, `v_no`) |
| `nguon`, `phep`, `cot`, `ky`, `loc`, `nhom` | source (table), operation, column, period, filter, group (keys of a JSON plan) |
| `tong`, `dem`, `tb` | sum, count, average |
| `hoan_thanh`, `huy`, `tra_hang`, `dang_giao` | order status: completed, cancelled, returned, in delivery |
| `tra_loi`, `khong_ghi`, `thieu_nguon`, `ngoai_ky`, `khong_chac` | result: answered, not recorded, missing source, outside the data period, not sure |
| `luat`, `luat_goc`, `luat_doi` | rule, rules built into the code, rules changed by a question set |
| `tu_sua` | the database's self-repair loop |
| `bo_sinh`, `thu_vien_goc`, `nganh` | data generator, its base library, industry |
| `kehoach`, `ke_hoach` | plan |

`§N` in comments means section N of the contest's `rulebook.md` (the team's copy, in Vietnamese:
[finetune/bo_sinh/thu_vien_goc/rulebook.md](finetune/bo_sinh/thu_vien_goc/rulebook.md)):

| § | Topic |
|---|---|
| §1 | Orders and revenue |
| §2 | Time (week, quarter, "last N days", Tet) |
| §3 | Ranking, and what counts as the same item or customer |
| §4 | Debt |
| §5 | Stock, purchases, cost, profit |
| §6 | Rules per industry |
| §7 | When the answer is `unanswerable` |
| §8 | How data is written in the files |
| §9 | Answer format and scoring |
| §10 | Units |

## Third-party material
- **Models:** Qwen3.5-9B and Qwen3.5-4B, Apache-2.0. The weights are not in this repo.
- **Vietnamese syllable list:** [datamate/query/am_tiet_viet.txt](datamate/query/am_tiet_viet.txt) comes from the Viet74K word list by Ho Ngoc Duc
  ([github.com/duyet/vietnamese-wordlist](https://github.com/duyet/vietnamese-wordlist), GNU GPL v2). It is used to check typo fixes.
