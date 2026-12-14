# Analysis of the baseline and how it was improved

Written on 2026-11-14 (in Vietnamese, for the team); this shortened English version was prepared on 2026-12-14. It covers only the training set
(30 shops, 3,000 questions with answers) and the team's own generated data.

> **Earlier code.** This analysis looks at versions of the system from 12 to 14 November 2026, which are **older than the code in this repo**.
> Some files and functions it names were later renamed, rewritten or removed. Where a name is mentioned below, we say whether it still exists
> in this repo's [`datamate/`](../datamate/), and for each bug whether the code here still has it.

**Summary.** At that time the system scored about 0.94 on the training set (score = (correct − wrong) / questions). Most of the lost score
came from how the two answer tiers (JSON plan and SQL) were combined, from an example store that covered only some plan operations, and from
rulebook rules hard-coded in Python. Changing only the combining step, with no prompt change, raised Qwen3.5-9B from 0.9383 to **0.9513** on
the training set. A later code review found **8 concrete bugs**; the most serious one silently turned off the module that protects against
a changed rulebook. The later improvements (section 10) added a 4B question-cleaning model with entity masking, a detector for rules whose meaning
changed, readers for four unusual ledger formats, and a fix for a DuckDB crash under many threads.

## 1. How the system looked at that time

- **Data layer** (`datamate/loader/`, once per question set): read the files, cut tables, parse cells, map columns to standard names using
  the README, a name dictionary, value patterns and the LLM for the rest, merge tables, and write one DuckDB database per shop. A few time
  settings were read from the rulebook: first day of the week, shift hours, Tet, and whether "last N days" includes today. (The class that
  held them, `SplitRules`, is not in this repo; rulebook parsing is now in `loader/shopmeta.py`, `parse_rulebook`.)
- **Question layer** (`datamate/query/`, per question): fix typing errors (Vietnamese Telex), build standard fact tables `_f_*`
  (`facts.py`), then run two independent tiers: a JSON plan computed by Python, and SQL. Each tier asked the LLM at temperature 0, 0.5 and
  0.9 and accepted an answer once two calls agreed. `hybrid.py` combined the tiers.
- Submitted model: Qwen3.5-9B. Qwen3-8B was used only for comparison.

The training set was split into 25 **development shops** and 5 **held-out shops** (`biz_107`, `biz_111`, `biz_113`, `biz_123`, `biz_126`;
356 questions). When answering a question, examples from the same shop were never shown to the model.

## 2. Scores before the changes

| Configuration | All 3,000 | 25 development shops | 5 held-out shops |
|---|---|---|---|
| Qwen3.5-9B, with Telex cleaning | 0.9363 | 0.9365 | 0.9354 |
| Qwen3.5-9B, + a rule for "% change" questions (starting point for §4) | 0.9383 | 0.9387 | 0.9354 |
| Qwen3-8B, with period hints and "slow-moving item" hints | 0.9390 | 0.9474 | 0.8764 |
| Qwen3-8B, slow-moving hints removed (starting point for §4) | 0.9337 | 0.9414 | 0.8764 |
| An older system + Qwen3-8B FP16 (reference only) | 0.9437 | 0.9414 | 0.9607 |

## 3. What lowered the score

These causes were checked against the code of that time.

1. **The combining step ignored how stable each tier was.** A tier that settled after its first two calls is more reliable than one that
   needed a third call. Also, when both tiers concluded "the shop has no such information", the system left the question blank instead of
   answering `unanswerable` (rulebook §7).
2. **The example store had gaps.** The JSON store (1,689 lines) covered only 7 of the 12 operations of the plan language: `tb` (average),
   `max`, `hang_e` (slow-moving items), `dem_e` (count of those) and `so_ngay` (number of days) had no example at all. The SQL store could
   translate only a few question forms. Both stores were built from a fixed list of question patterns (`query/from_kind.py`,
   `query/plan_sql.py`, both still in this repo).
3. **Rulebook rules were hard-coded.** Which order statuses count (`OK_ORDER` in `tests/verify_answers.py` and `facts.py`, still there),
   which line types do not count as revenue, what "this month" means and how a missing year is guessed, and the rounding mode. The team's own
   principle was that such rules should be read from the rulebook.
4. **No self-check of the shop data.** The main table was picked only by its number of columns and rows. Nothing cross-checked it: share of
   empty dates, line amount different from quantity × price, or a README that mentions cancellations while the status column has one value.
5. **Original column names were in the prompt, but the database used standard names.** The LLM sometimes wrote the original name. The
   reverse mapping (`_meta_columns.original_name`) was already in the database but not used by `plan.py` or `sql_tier.py`. It was added later
   as `query/alias.py` (in this repo).
6. **Many LLM calls.** Both tiers always ran in full (4 to 12 calls per question), although for most questions the two tiers agreed on the
   first call.

## 4. Changes tried on the combining step

Each change touched only how answers were combined or normalised, not the prompts, so it could be decided by re-running the saved LLM
outputs of a single model.

| Change | What it does | Decision |
|---|---|---|
| Both tiers say "no information" | Answer `unanswerable` (missing source) when the shop's README describes its columns | **Kept.** Qwen3.5-9B: +13 correct, 0 new wrong; Qwen3-8B: +2, 0 wrong |
| Prefer the tier that agreed with itself early | When the tiers differ, take the one whose first two calls agreed | **Kept.** Net gain, but some questions got worse (Qwen3.5-9B: 14 up, 5 down; Qwen3-8B: 9 up, 3 down) |
| Drop a tier whose answer type does not fit the question | A percent when no ratio is asked; a name when "how many" is asked (negated clauses handled); true/false when no yes/no is asked | **Kept** |
| Products from the product list | `la_mat_hang` ("is a product") also looks the name up in the product list (for example a service fee, when sales lines have only a code) | **Kept** |
| Dates inside a name result | `to_record` accepts `YYYY-MM[-DD]` inside a dict and returns type `date` | **Kept** |
| "greater than" → "growth" | For a "% change" question that is not a yes/no question | **Kept** |
| Two-column month table → list | `shape()` for questions saying "respectively / in order" | **Kept**, only for these existing phrases |
| Blank when one tier answers and the other says "no data" | — | **Rejected.** The analysis it came from measured a lower score on every model and set; this was not re-checked |

## 5. Results after the changes

Re-run from the saved LLM outputs. 15 questions needed a new model call and kept their old result.

| Model | Before | After | 5 held-out shops, before → after |
|---|---|---|---|
| Qwen3.5-9B | 0.9383 | **0.9513** | 0.9354 → 0.9466 |
| Qwen3-8B | 0.9337 | 0.9403 | 0.8764 → 0.8792 |

A live run with Qwen3-8B (float16, two T4 GPUs, 8 threads, 28 new calls, 749 seconds, 0 errors) gave **0.9437** on all 3,000 questions
(2,897 correct, 66 wrong, 37 blank), 0.9523 on the development shops and 0.8792 on the held-out shops: 19 questions better and 3 worse than
before. Per change, for Qwen3.5-9B: early self-agreement +12 / −5, "both say no information" +13, the rest +4.

## 6. What was rejected, and a caveat

- **Combining two models** (Qwen3.5-9B + Qwen3-8B): about 17.9B parameters in total, above the contest's limit of 15B, which counts every
  model used at inference time, even if they are not loaded together.
- **Text patterns fitted to the wording of specific training questions** (for example extra phrases for "from month A to month B", or
  special cases for unaccented customer names): rejected as overfitting.
- **Caveat on the held-out shops.** The analysis this section builds on looked at held-out scores of several versions before choosing one,
  so the held-out shops are no longer a one-time test. The held-out numbers above only show that nothing went backwards.

## 7. The baseline of 14 November

Between 13 and 14 November the code changed in three large steps:

1. **A merge with a teammate's branch** that added: a self-repair loop for the data layer (`loader/tu_sua.py`), reverse mapping of original
   column and table names (`query/alias.py`), a check of the rule assumptions hard-coded in the code (`query/luat_goc.py`), and better table
   recognition and cross-table links in `mapping.py`, `build.py` and `facts.py`. All these files are in this repo.
2. **An optional SQL referee** (`solve_sql_referee` in `sql_tier.py`), called by `hybrid.py` when the tiers differ, off by default. It is
   **not** in this repo.
3. **A team-trained question-cleaning model**: Qwen3.5-4B + LoRA, which hides entity names as `<ENT_i>` before rewriting the question. The
   first version (`norm_llm.py`) is not in this repo; it was replaced by `query/normalize_all.py` (section 10.1).

### 7.1 Data layer

| Module (all in this repo) | Role | Added by the merge |
|---|---|---|
| `read_files.py` | Reads `.xlsx/.xls/.xlsm`, `.csv` (guesses encoding and separator), `.sqlite/.db`; repairs file names mis-decoded as CP437 | — |
| `header.py` | Finds the header row and two-level group headers, drops labelled total rows and unlabelled total rows at the end of a table, merges sheets of the same book | `ledger_kind` / `khac_loai`: stops a sales sheet from being merged with a purchase, return, cancellation, stock or payment sheet that has the same columns |
| `parsers.py` | Numbers and money with units, dates (Excel serials, `dd/mm` vs `mm/dd`), order status, walk-in customers, phone numbers split from names | `EXTRA_STATUS` for status labels found by the self-repair loop; more labels for failed transactions |
| `repair.py` | Numbers written in Vietnamese words, numbers and dates mixed with text, then the LLM fixes the most frequent bad values, with a size check | — |
| `readme.py`, `conventions.py` | Parses the shop README; the LLM extracts settings such as money scale, status column, walk-in labels and "not recorded" items, cross-checked against the real columns | `_salvage` recovers JSON cut off by the token limit |
| `mapping.py` | Maps original columns to standard names in six levels: README column → README hint → name dictionary / built-in names (with an accent-clash guard, e.g. "Hạng" vs "Hàng") → value patterns → value rules → LLM, plus cross-table links | Expense books, order-header books, linking order ids of detail tables, linking debt-payment books, return books, service sessions, payment methods |
| `build.py` | Merges tables split by period, assigns table roles, fills blank cells within an order and within a day, drops duplicate lines, normalises status, separates customers whose names differ only in accents, unit conversions, writes DuckDB | Line discounts detected over the whole table; order status read from a `note` column when at least 5 rows and at least 0.5% of rows mention cancel/return; role overrides for the self-repair loop |
| `shopmeta.py` | Reads `calendar.csv`, stores `rulebook.md` in a `_rulebook` table, guesses the shop's industry | — |
| `tu_sua.py` | **New.** Checks the new database for problems (no sales book, no sale dates, every table classified as "other", all statuses NULL, a leftover total row doubling the money, empty sold quantities). If there is one, asks the LLM once and rebuilds into a temporary folder; the rebuild replaces the old one only if the old problems are gone and no new one appears | Turned on by `DATAMATE_TU_SUA=1` |

### 7.2 Question layer

```mermaid
flowchart TD
    Q["Question"] --> N1["Telex fix, entity names protected"]
    N1 --> N2{"4B cleaning on?"}
    N2 -- "yes" --> NL["Mask entities, 4B rewrites, unmask"]
    N2 -- "no / error" --> CTX["Shop context: fact tables, raw table summary, industry rules"]
    NL --> CTX
    CTX --> P["JSON plan tier"]
    CTX --> S["SQL tier"]
    P --> H["Combine"]
    S --> H
    H --> OUT["Format answer"]
```

The combining step at that time: (1) drop a tier whose answer type does not fit the question; (2) both say "no information" →
`unanswerable`, through a guard; (3) only one tier answers → take it; (4) the tiers differ → SQL referee if on, then the tier that agreed with
itself in its first two calls, then a default tier per answer type. The combining logic in this repo is different: it also uses how similar
the question is to the example store (section 10.2).

## 8. Eight bugs found in the 14 November code

### Bug 1 (serious): the rule-change check was imported but never called

`hybrid.py` imported `luat_goc.cham` as `luat_cham`, but after the merge no code path called it. The unit tests called `luat_goc.cham`
directly, so all tests passed, while in a real run the whole `luat_goc.py` module (281 lines) was dead code. On a question set whose
`rulebook.md` changes a base rule, the JSON tier (which runs on fact tables with the old rules built in) would still answer, and be wrong
(−1), instead of leaving the question blank (0).

**Status:** fixed soon after by calling it in `solve_both()`, with a test that goes through the real call path. In this repo `solve_both()`
in `hybrid.py` ends with `luat_cham(ctx, r)`.

### Bug 2: the word "phần" makes any question look like a ratio question

`_ASKS_RATIO` in `compose.py` contained `\bphan\b`. In restaurants and similar shops "phần" (portion) is a common unit ("how many portions
of broken rice"), and "phân" appears in product names ("phân bón", fertiliser). After accents are removed both become `phan` and match. The
same pattern was used by three filters (the JSON tier, the SQL tier and the combining step), so for any question with these words a wrong
`percent` answer was no longer caught. Real ratio phrases ("phần trăm", "tỉ lệ", "tỷ trọng") were already matched by other parts of the
pattern. This was older than the merge, not a regression.

**Proposed fix:** remove `\bphan\b`; to be measured once on its own because it changes filtering. **In this repo** `_ASKS_RATIO` in
`compose.py` still contains `\bphan\b`.

### Bug 3: the Docker health check only asks for the model list

While waiting for vLLM to start, `docker/run.sh` called `GET /v1/models`. That only shows the HTTP layer is up: if the vLLM engine hangs
after the routes are registered, `/v1/models` still returns 200. (The client code in `loader/llm.py` already rotated between server URLs on
retries.)

**Proposed fix:** check with a one-token `POST /v1/chat/completions`. **In this repo** `up()` in `docker/run.sh` still checks `/v1/models`.

### Bug 4: the first 4B cleaning version masked too little

The first version (`norm_llm.py`) was an approximate rebuild: it ran on the original question, masked only some basic names and did not pass
the shop's rules. The team's second version masks five kinds of entities and adds the nearest rule lines to the input (details in section 10.1).

**Status:** replaced; **this repo** has only `query/normalize_all.py`.

### Bug 5: README column descriptions were lost for columns mapped by the dictionary

In `mapping.py`, when a column had a README description that matched no description rule and the column then fell through to the name
dictionary or the built-in names, the description field was passed as `None` instead of `d.description`. So the README description was
missing from `_meta_columns`. This mattered when the name dictionary grew: on 4 training shops (`biz_115`, `biz_116`, `biz_118`, `biz_124`)
columns such as "Hạn thanh toán" (due date) were now mapped by the dictionary instead of the LLM, so they lost both the description and the
LLM note, and the column text in the prompt changed. This may explain part of a −0.003 change on those 4 shops, which was within noise.

**Proposed fix:** pass `d.description if d else None` in those two branches; to be measured once because it changes the prompt. **In this
repo** those two branches in `mapping.py` still pass `None`.

### Bug 6: dead code in `mapping.py`

After line-discount detection moved to `_line_discount_by_value` in `build.py`, the old function `line_discount_values` was no longer used.
The source also listed the constants `_PAY_COL` and `_ORDER_DISC_NAME` as dead. The cleanup was done on another branch of the code.

**In this repo** `line_discount_values` is still defined and, by a search of the code, never called. `_PAY_COL` and `_ORDER_DISC_NAME` are
present and used by `payment_method_values` and `order_discount_names`, which are called.

### Bug 7: wrong statistics after the self-repair loop

1. In `run_all.py`, `r = run_shop(...)` runs first. If self-repair is on, `tu_sua.vong(...)` runs `run_shop` again in a temporary folder and
   copies the repaired `.duckdb`, `_mapping.csv` and `_build.csv` back, but `r` is not updated. So `report.csv` and the log line still show
   the table, column and row counts of the broken build.
2. In `run_shop()`, `EXTRA_STATUS` is set only inside the build step, after the loop that writes the status coverage into `_mapping.csv`.
   So that coverage does not count the status labels found by self-repair.

Only reports were wrong, not answers. **Proposed fix:** set `EXTRA_STATUS` before the mapping loop and update `r` when the repair is accepted.
**In this repo** both patterns are still in `run_all.py`.

### Bug 8: queries on original tables do not filter valid orders

When a JSON plan queries an original shop table that has `order_id`, `_raw_view` in `plan.py` joins the order table to add the order date,
`hop_le` (counts as revenue) and the order revenue. But `_raw_source` never adds the `hop_le` condition, unlike `_source` for standard fact
tables. If the LLM does not add `hop_le = true` itself, a revenue sum on an original table also counts cancelled and returned orders.

**Proposed fix (not measured):** in `_raw_source`, when the view has `hop_le`, the table is an order table and the plan neither asks for all
statuses nor filters status itself, add `COALESCE(hop_le, TRUE)`. **In this repo** `_raw_source` still adds no such filter.

## 9. Remaining bottlenecks and the roadmap (as of 14 November)

**Bottlenecks:**

1. **A changed rulebook only leads to a blank answer.** `luat_goc.py` detects that a base rule changed (valid order statuses, whether order
   discounts, vouchers, points, delivery fees or VAT count in revenue, the rounding mode, whether "this month" ends today) and blanks the
   question (0). It does not pass the new rule to the code that computes the answer (+1). On the team's generated set of 300 questions with
   changed rules, blanking caps the score on the affected questions at 0.
2. **The example stores still came from fixed patterns.** `from_kind.py` and `plan_sql.py` translated only the ~1,689 training questions
   matched by patterns, leaving ~1,300 harder ones without an example (operations `tb`, `max`, `hang_e`, `dem_e`, `so_ngay`, `dem_giao`,
   `dem_hieu`, `ngoai`, or queries on original tables). For such a question on a new shop, retrieval (BM25) could only return examples of
   other operations.
3. **High inference cost.** At least two calls per tier per question, plus repair calls and the referee. For easy questions (over 75% of the
   set) both tiers already agreed at temperature 0.
4. **The 15B parameter limit.** Qwen3.5-9B + Qwen3.5-4B ≈ 13B is allowed; any referee must reuse one of these two models, not a third one.

**Roadmap**, in order of safety:

| Step | What | Status then | In this repo |
|---|---|---|---|
| 1 | Fix the bugs of §8 one by one, measuring the ones that change behaviour (bugs 2 and 5) separately | Bug 1 fixed, dead code removed, the rest waiting | See each bug above |
| 2 | Compute with the new rule instead of blanking: read valid statuses, revenue formula (order discount, shipping, tax, service fee) and rounding mode from the rulebook and pass them to the fact tables and the SQL helpers | Planned | — |
| 3 | Grow the example stores from the system's own correct answers: on the 25 development shops (never the 5 held-out ones), keep each question that the patterns cannot translate but whose LLM plan gives the gold answer and passes all checks, and translate it to SQL as well. This fills the operations with no example, with no new hand-written pattern | Planned | — |
| 4 | Stop early: when both tiers answer at temperature 0 and agree, skip 0.5 and 0.9. Checkable exactly by re-running on the saved LLM outputs (all temperature-0 calls exist), but not from per-question logs, which keep only the final result of each tier | Planned | Not as described; the default policy still asks both tiers. An optional policy (`dpc` in `hybrid.py`) asks the JSON tier once at temperature 0 |

## 10. Later improvements, in detail

These came from the team's next code update, also dated 14 November. All the functions named in this section are in this repo unless
stated otherwise.

### 10.1 Question cleaning with Qwen3.5-4B, second version (`query/normalize_all.py`)

1. **The shop's rules go into the prompt.** Before calling the 4B model, the cleaner reads the shop's `_rulebook` and takes the 3 rule lines
   nearest to the question:
   ```text
   Luật liên quan:            (related rules)
   <3 rule lines>

   Câu hỏi: <masked question>  (question)
   ```
   So the model keeps the shop's own terms instead of replacing them with a common metric.
2. **Entity masking** (`extract_and_mask`), five kinds:
   - text in quotes;
   - names found in the shop's database in 15 standard columns (`product_name`, `category`, `active_ingredient`, `brand`, `customer_name`,
     `customer_group`, `supplier_name`, `staff_name`, `driver_name`, `expense_category`, `vehicle` (also the vehicle name before a plate
     number), `service_desc`, `pet_name`, `branch`, `warehouse`) and in `_product_aliases`, at least 4 characters long and not a generic word,
     matched with and without accents at word boundaries;
   - dates (`dd/mm/yyyy`, `m/yyyy`, but not right after "quý" / "Q", quarter);
   - product, staff and customer codes;
   - money amounts written with dots.
3. **Four layers of checks on the output** (`postprocess_and_validate`):
   - no foreign script (Cyrillic, CJK); every `<ENT_k>` kept; no "Tháng " (month) added before an `<ENT_k>` that is not a month; long
     explanations in brackets added by the model removed;
   - a yes/no question stays yes/no; quarter codes Q1–Q4 kept; "how much money" may not turn into "how many customers / orders / products";
   - a redundant "là bao nhiêu" ("is how much") is cut before "as a list" in name-list questions; repeated words removed; "Tháng " added
     before an `M/YY` at the start.
4. **The example stores are cleaned the same way.** When cleaning is on, the example stores switch to their cleaned versions
   (`*_norm.jsonl`), the Telex fixer is turned off (`DATAMATE_TELEX=0`) so it does not edit an already cleaned question, and the original
   question is kept in a field `goc`.
5. **No extra GPU memory.** `docker/run.sh` runs the models one after another: 9B builds the databases → stop → 4B cleans all questions →
   stop → 9B answers. If the 4B step fails in any way, the original questions and example stores are used.

### 10.2 Rule selection, changed-rule detection, single "which ... most" answers

1. **`rule_rows()`** (`compose.py`) also reads definition bullets starting with `- **`, not only table rows.
2. **`near_rules_q()`** joins three sources of rules: the shop's industry rules (`_split_rules`); the base rule for the question's topic,
   always included (`_topic_common_rules`: "orders that count as revenue", "orders that count towards debt", or "purchases in the period" /
   "stock"); and the top-k nearest rule lines, matched on both the cleaned and the original question.
3. **`has_drifted_rule()`** (`hybrid.py`) compares the definitions of the matched rule lines with the training rulebook. It returns true when
   word overlap is below 0.35, when the negation flips ("không" / "bỏ", not / drop) around the keywords cancel, return, discount, delivery
   fee or VAT, or when the metric changes (quantity, revenue, gross profit, number of orders, number of days). Then the question is no longer
   treated as "familiar" (the example store no longer represents the current rule). When the tiers differ, an unfamiliar question leans to
   the SQL tier, unless one tier agreed with itself more in its first two calls.
4. **`_ASKS_SINGLE_TOP`** in `compose.shape()`: for a question like "which supplier was paid the most?" (asking for "which / who ... most",
   with no measure and no date asked), a one-row, two-column SQL result (name, number) becomes a `string` answer with the name.
5. **Unit conversion guessed from price ratios** (`infer_price_ratio_conversions` in `build.py`) caused regressions in the team's tests (for
   example −14 on the generated training set), so it is behind `DATAMATE_QUY_DOI_GIA`, off by default.

### 10.3 Readers for four unusual ledger formats

Each is behind a switch that is on by default (see [docker/README.md](../docker/README.md)).

| Switch | Code | Problem and solution |
|---|---|---|
| `DATAMATE_POS_PHANG` | `read_files.py`, `_flatten_pos` | **SQLite exported from point-of-sale software.** Tables store integer foreign keys (`customer_id`, `product_id`, `status_id`) to lookup tables, and times as Unix timestamps (seconds or milliseconds). The reader joins the lookup tables to replace ids by codes and names, adds `<base>_name` and `<base>_group`, renames `id` to `<singular>_id`, and converts timestamps to Vietnam time (UTC+7) |
| `DATAMATE_SO_NGAY`, `DATAMATE_TT_SO_PHU` | `read_files.py`, `_day_sections`, `_side_book_keys`; `build.py` | **Hand-written books split by "Ngày dd/mm" (day) rows, and side books tracking orders.** (1) If a sheet has at least 3 separator rows with a single "Ngày dd/mm" cell, that date becomes a `Ngày` column for the rows below, and the per-day order number becomes an order id `dd/mm/yyyy-n`. (2) A side book keyed by (date, order number) or `dd/mm-n` gets the same order id. (3) In `reconcile_status()`, if the main sales book has no status column and the side book gives a status for between 5 orders and 50% of all orders, statuses come from the side book (orders not in it are completed). (4) Short conversions such as "bao=25" (bag = 25) and a "base unit" column (`_unit_like_col`) are understood |
| `DATAMATE_GOP_NGUON` | `build.py`, `_stt_order_ids`, `_union_sales_sources` | **Several sales sources, and row numbers per order.** (1) If a sales book has no `order_id` but its row-number column is filled only on the first row of each order (blank together with the date on at least 95% of rows), the order id becomes `<sheet>-<number>`. (2) If a shop has two or more `sales_lines` tables from different files (for example a counter book, a marketplace export and an online order book), their date/time and status columns are normalised and they are joined into one `sales_lines` table, with a `channel` column taken from the sheet or file name |

### 10.4 Matching unknown product names, and a DuckDB crash

1. **`match_unknown_names`** (`build.py`, switch `DATAMATE_KHOP_TEN`). For product names in sales or purchase lines that are not in the
   product list, stock or price history, and not in `_product_aliases`:
   - if the name is a whole-word prefix of **exactly one** listed product, it is added as an alias;
   - otherwise, for names on at least 3 rows (at most 60 names, only when the shop lists at most 150 products), the LLM is asked once to map
     local or short names to listed ones (for example "bố thắng" → "má phanh", brake pad; "ruột xe" → "săm", inner tube; "bình" →
     "ắc quy", battery).
2. **Process crash with many threads.** When SQL written by the LLM names a table or view that does not exist, the DuckDB Python client by
   default tries a *replacement scan*: from inside its C++ code it looks in the Python stack for a variable of that name (for example a
   DataFrame). With many worker threads and LLM timeouts this caused `Fatal Python error: PyEval_SaveThread` and killed the whole answering
   process; one real run lost about 30 answers this way. The fix, in `ShopContext.__init__` (`compose.py`):
   ```python
   try:
       self.con.execute("SET python_enable_replacements = false")
   except duckdb.Error:
       pass
   ```
   DuckDB then raises a `CatalogException` at once, without touching Python frames.

### 10.5 Fine-tuning Qwen3.5-9B: technique and a warning

The training scripts are in [finetune/qwen9b/](../finetune/qwen9b/); the data and runs are described in
[finetune/README.md](../finetune/README.md).

- QLoRA 4-bit (nf4, double quantisation, bfloat16 compute), r = 16, alpha = 32, all linear layers except vision, MTP and `lm_head`, on one
  24 GB GPU, sequences up to 12,288 tokens.
- The trainer passes `logits_to_keep = n + 1`, so logits are computed only for the answer at the end of the sequence instead of for
  ~10k positions × 248k vocabulary; this saved about 9 GB of GPU memory. It catches out-of-memory errors, skips samples that are too long and
  resumes from the latest checkpoint.
- **Warning 1, contamination.** The training data included the organiser's training example store. So scores on the training set,
  including the 5 held-out shops, **no longer measure generalisation** for this adapter. Only sets kept apart from its training data are
  valid for measuring it.
- **Warning 2, prompt format.** The training samples were made with the prompts of the earlier code, before the second 4B cleaning
  version. When the adapter is used with cleaned questions or changed prompts in `compose.py` / `sql_tier.py`, each change should be measured
  step by step on the same vLLM setup.
