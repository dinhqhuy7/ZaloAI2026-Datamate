# Experiments on the training set

Written after the contest from the team's lab notebook. Most experiments ran between 2026-11-10 and 2026-11-14. This file covers the
experiments with a clear result on the contest's training set (30 shops, 3,000 questions with answers). One study on example selection
was measured on synthetic shops the team generated; it is marked as such.

> **Numbers come from different code versions.** The system changed between experiments, and several models were used. Compare numbers
> only within one table (or one paragraph), never across tables. Each table names the model it was measured with.

**Summary.**
- The last train score of the system before fine-tuning, with Qwen3.5-9B: **PA 0.952** on the full train set (2,907 correct, 51 wrong,
  42 abstained) and **0.947** on the 5 held-out shops.
- Run-to-run noise on the full train set is small: two runs of the same code differ on 27 of 3,000 answers, **0.0010 PA**.
- The changes that helped most were in **how the two tiers are combined** (0.9383 → 0.9513 with Qwen3.5-9B), a **check on the shape of SQL
  answers** (+0.0050 to +0.0060) and **fixing Telex typing errors** in questions (0.9313 → 0.9363).
- Several ideas that sounded good lost points or did nothing: always trusting the JSON tier when the tiers disagree, expanding
  abbreviations, keeping accents in the customer-name key, and a reranker for picking few-shot examples.
- Qwen3.5-9B beat Qwen3-8B on the same code, mostly on held-out shops (0.9354 against 0.8539 before the small-model fixes).
- Train scores say little about shops with unfamiliar layouts. On team-generated shops, an earlier version with Qwen3-8B scored between
  −0.203 and +0.340, while the same version scored 0.939 on train. Train was used as a regression test, not as a forecast.

## How we measured

- **Score.** PA = (correct − wrong) / number of questions. `abstain` counts 0. `unanswerable` is a normal answer, right or wrong like any other.
- **Held-out shops.** 5 train shops (`biz_107`, `biz_111`, `biz_113`, `biz_123`, `biz_126`; 356 questions) were removed from the few-shot
  example store. For every question, the examples from its own shop were removed too. The other 25 shops (2,644 questions), called
  **tuning shops** below, were used to find and choose changes. A change was kept only if the held-out score did not drop, checked once.
- **Replay from cache.** Every LLM call was cached by prompt and parameters. Rerunning with the old cache calls the model only for prompts
  that changed, so a replay shows the effect of one change in minutes. A replay with "0 answers changed" only proves the prompts did not
  change. To split the effect of several mechanisms, we also replayed against a fake server that fails every new prompt, and counted
  those questions apart.
- **Hardware.** Most runs: Qwen3.5-9B or Qwen3-8B with full weights (bf16) on an A100, served by vLLM 0.33.0. Some later runs: two T4 GPUs
  in float16. The Qwen3.5-9B AWQ run of the earlier system used an RTX 2080 Ti.
- **The earlier system.** The team first built a separate system, then on 2026-11-10 moved to the codebase in this repo. The earlier system
  is used below only as a reference point.

## 1. Reference runs and noise

| Run | Model | Questions | Correct / wrong / abstain | PA |
|---|---|---|---|---|
| First version of this system, held-out shops | Qwen3.5-9B | 356 | 340 / 11 / 5 | 0.924 |
| Full train, run a | Qwen3.5-9B | 3,000 | 2,860 / 84 / 56 | 0.9253 |
| Full train, run b (same code, fresh cache) | Qwen3.5-9B | 3,000 | 2,861 / 82 / 57 | 0.9263 |
| Earlier system, full train | Qwen3-8B FP16 | 3,000 | 2,874 / 43 / 83 | 0.9437 |
| This system before fine-tuning, full train (after sections 2–6) | Qwen3.5-9B | 3,000 | 2,907 / 51 / 42 | 0.952 |

- **Held-out shops, first version:** `biz_107` 1.000, `biz_111` 0.949, `biz_113` 1.000, `biz_123` 0.822, `biz_126` 1.000. The earlier
  system scored 0.961 on the same 356 questions.
- **Noise.** Runs a and b differ on 27 answers (0.90%); 22 of them change the score, in both directions, and the totals differ by 0.0010.
  On the held-out shops: run a 341 / 10 / 5 (0.930), run b 341 / 12 / 3 (0.924). The cause is that some calls sample at temperature 0.5
  or 0.9 with a fixed seed, and vLLM batches parallel requests differently from run to run. Below, changes of one or two thousandths are
  treated as noise.
- **Compared with the earlier system,** the first full run was 0.018 lower and had **almost twice as many wrong answers** (84 against 43),
  but fewer abstentions (56 against 83).
- **Cost** (A100 80 GB, two runs sharing the GPU): building the databases of 25 shops took 998 s; answering 3,000 questions took 4,088 s
  (about 0.73 questions per second per run); about 13,400 model calls per run (13,408 and 13,423), with 0 network errors.
- The last row is a live run. A replay from cache of the same code had given 0.9513 (held-out 0.9466); the live run matched it.

## 2. Models and quantisation

**Earlier system, same code, different models:**

| Model | Full train PA | Held-out PA (356 questions) |
|---|---|---|
| Qwen3-8B FP16 | 0.9437 | 0.961 |
| Qwen3-8B AWQ | 0.9257 | 0.938 |
| Qwen3.5-9B AWQ | 0.9187 | 0.921 |
| Qwen3-4B | — | 0.904 |

Quantising Qwen3-8B to AWQ lowered the full train score from 0.9437 to 0.9257. Qwen3.5-9B AWQ on an 11 GB RTX 2080 Ti took 4 h 30 min for 3,000 questions,
and only fit with the language part of the model loaded and a small KV cache. Later work used full weights.

**This system, same code, Telex fix on, each model also building its own databases:**

| | Qwen3-8B | Qwen3.5-9B |
|---|---|---|
| Full train PA | 0.9090 | 0.9363 |
| Correct / wrong / abstain | 2,845 / 118 / 37 | 2,877 / 68 / 55 |
| Tuning shops PA | 0.9164 | 0.9365 |
| Held-out shops PA | **0.8539** | **0.9354** |
| Percent answers: PA (wrong) | 0.862 (39) | 0.938 (16) |
| Boolean answers: PA | 0.696 | 1.000 |
| Date answers: PA | 0.945 | 1.000 |
| `unanswerable` answers: PA | 0.686 | 0.743 |
| Number answers: wrong / abstain | 45 / 12 | 31 / 25 |

- **Qwen3-8B made almost twice as many wrong answers.** Its percent errors were not wrong types (35 of the 37 wrong percent answers on
  tuning shops were percents) but a **wrong formula**: answers off by exactly 100 (125.55 for 25.55; 110.88 for 10.88; 102.25 for 2.25;
  96.29 for −3.71). The SQL computed the ratio x/y instead of the change (x − y)/y. Section 3 fixes this.
- On the first 269 train questions the two models were close (0.9219 and 0.9294). The gap only shows on more questions, and most on the
  held-out shops.
- After the fixes of sections 3 and 4, Qwen3-8B reached 0.9437 on the full train set, close to Qwen3.5-9B's 0.9513, but its held-out score
  stayed much lower (0.8792 against 0.9466).
- **Decision:** Qwen3.5-9B became the working model.

**Prompt size and speed** (measured on train questions):

| Measure | Result |
|---|---|
| Prompt of the answer step, 300 questions, Qwen3.5 tokenizer | median 8,860 tokens, p95 10,180, max 10,854; plus at most 900 output tokens |
| Prompt of the JSON tier, 20 questions, Qwen3-8B tokenizer | median 9,002 tokens (7,613–9,862), of which the rulebook part 6,054 |
| The training rulebook | Qwen3-8B 4,745 tokens; Qwen3.5-9B 4,464 tokens (about 6% fewer) |
| Generation speed on two T4 GPUs (float16), per stream | Qwen3.5-9B about 12 tokens/s; Qwen3-8B about 27 tokens/s |

## 3. Fixes aimed at the smaller model (Qwen3-8B)

All rows: Qwen3-8B, full train set, databases built by Qwen3-8B. The rows are cumulative.

| Step | Change | Full train PA | Held-out PA | Answers changed |
|---|---|---|---|---|
| 0 | Starting point (same code as section 2) | 0.9090 | 0.8539 | — |
| 1 | "% change" questions: trust JSON when the tiers disagree (section 4) | 0.9157 | 0.8596 | 13 |
| 2 | Period hints + rewrite "% change" SQL that has no minus sign | 0.9297 (2,875 / 86 / 39) | 0.8764 | 56 score changes: 39 up, 17 down |
| 3 | + "how many" questions with a negated clause; + hint for "unsold item" questions | 0.9390 (2,891 / 74 / 35) | 0.8764 | 18: 17 up, 1 down |
| 4 | Remove the "unsold item" hint | 0.9337 (2,881 / 80 / 39) | 0.8764 | 12: 1 up, 11 down |
| 5 | New rules for combining the tiers (section 4) | 0.9437 (2,897 / 66 / 37) | 0.8792 | 19 up, 3 down |

- **Period hints.** For questions with a relative period ("last month", "same period last year", "last N days", "this week"), the code
  finds the period and the JSON prompt gives it to the model to copy. On the 757 train questions with such periods: 0.8798 → 0.9062
  (+0.0264). Qwen3.5-9B scored 0.9392 on the same questions without hints. A first version read "last month" from today's date, which is
  wrong for "the month before month M"; it was fixed before this number. **Kept as an option, off by default:** with Qwen3.5-9B it changes
  the prompt of 2,755 of the 3,000 questions, and that was never measured.
- **"% change" SQL with no minus sign.** In the Qwen3-8B logs of the tuning shops, "% change" SQL with a minus sign (outside string
  literals) was right 155 times and wrong 45 times; without one, **right 2 times and wrong 52 times** (the formula 100·x/y). Such SQL is now
  sent back for one rewrite. On the 757 questions: tuning shops (677 questions) 0.9069 → 0.9291 (correct 643 → 650, wrong 29 → 21);
  held-out (80 questions) 0.9000, unchanged. With Qwen3.5-9B only 2 questions had no minus sign, both right, so the check barely touches
  the stronger model. **Kept.**
- **Negated clause.** "How many" questions with a negated clause (for example "no one bought any") must get a number; SQL that returns
  names is sent back. 15 train questions match, and all their answers are numbers. **Kept.**
- **"Unsold item" hint, and why it was removed.** 29 train questions ask which items did not sell in a period; Qwen3-8B skipped the right
  plan operation in 15 of them. The hint was removed because it targets one question family, which the team's rules forbid. Removing it
  cost 0.0053, and 11 of the 12 changed answers were such questions. **Root cause:** the few-shot example store (1,689 lines) covered only
  7 of the 12 operations of the plan language; average, max, unsold-item ranking, unsold-item count and day count had no example at all.
  The general fix is an example store that covers every operation.
- **Effect on Qwen3.5-9B.** Without the period hints, these fixes change the prompt of only 7 of 3,000 questions.

## 4. Combining the two tiers

Each question is answered by the JSON tier and the SQL tier; [datamate/query/hybrid.py](../datamate/query/hybrid.py) combines them.

**Where the answers come from** (Qwen3.5-9B, tuning shops, first full run):

| Group | Result |
|---|---|
| Both tiers agree | 2,200 questions, 99.5% right |
| Tiers disagree | 122 questions; JSON right 91 times, SQL right 54 times; the rule in use scored +36 net |
| Submitted answer right | 2,525 (95.5%) |
| At least one tier right | 2,559 (96.8%): a perfect choice adds at most 34 correct and removes 34 wrong, **+0.026 PA** |
| No tier right | 85 (3.2%): 28 wrong + 57 abstained |
| Both tiers agree and are wrong | 10 |

- 32 of the 34 questions a perfect choice would win are disagreements: 25 where SQL was taken and JSON was right, 7 the other way.
- Errors are spread over the shops; the lowest shop scored 0.831. No shop was broken.
- **Accuracy by the gold answer's type:** number 98.2%, percent 96.8%, string 95.7%, date / boolean / table 100%, **list 85.6%** (24 wrong,
  32% of all wrong answers). 14 of the 24 wrong lists were a single number for a question that needs several ("revenue of each of the 3
  months", "how many full boxes and how many loose units").
- Later, over the whole train set: when the tiers agree the answer is right 99.5% of the time (Qwen3-8B 2,469 of 2,481; Qwen3.5-9B 2,507
  of 2,516). The weakest groups: tiers disagree on an unfamiliar question kind and SQL is taken (50% right with Qwen3-8B, 67% with
  Qwen3.5-9B); only SQL answers (85.7%, Qwen3-8B); tiers disagree on a familiar kind and JSON is taken (76%). Across shops, the share of
  questions where the tiers agree correlates with accuracy: 0.56 (Qwen3-8B), 0.82 (Qwen3.5-9B).

**Experiments:**

| Change | Model | Result | Decision |
|---|---|---|---|
| When the tiers disagree, always take JSON | Qwen3.5-9B | Tuning shops: always JSON +60, current rule +36, always SQL −14. Held-out (11 disagreements, two runs): current +7, always JSON −1 / −3, always SQL +3 / +5. A loss of 8 points = 0.022 PA | Dropped |
| Abstain when only one tier answers | Qwen3.5-9B | Only SQL answers: 76 questions, 69 right, 7 wrong; abstaining loses 62 points. Only JSON answers: 142 questions, 135 right, 7 wrong; abstaining loses 128 | Dropped |
| Check the shape of SQL answers | Qwen3.5-9B | Full train 0.9253 / 0.9263 → **0.9313** (2,866 / 72 / 62); held-out 0.9298, unchanged; 13 answers changed, **0 got worse** | Kept |
| "% change" questions: trust JSON when the tiers disagree | both | Qwen3.5-9B 0.9363 → 0.9383 (held-out unchanged); Qwen3-8B 0.9090 → 0.9157 (held-out 0.8539 → 0.8596) | Kept |
| New combining rules (below) | both | Qwen3.5-9B 0.9383 → **0.9513** (held-out 0.9354 → 0.9466, no held-out answer worse); Qwen3-8B 0.9337 → 0.9437 | Kept |
| Vote between three systems (below) | Qwen3-8B + Qwen3.5-9B | Tuning shops 0.9792, held-out 0.9579 | Dropped |
| A fine-tuned 3B referee picks a tier when they disagree | Qwen2.5-Coder-3B | +27 → +29 on 41 disagreements, about +0.002 PA | Dropped |

- **"Always JSON"** looked good on the tuning shops but went the other way on the held-out shops. The held-out sample is small (11
  questions), but the drop is far above the 0.001 noise, so the rule was not changed.
- **Shape check of SQL answers.** Some questions need several numbers: "each month / respectively / in order / give N numbers" (but not
  "average"), "full boxes … loose units" (but not "even or odd"), and "top N" questions that ask only for names. If the SQL returns a single
  number, the model gets one retry; if it still fails, the SQL tier gives no answer. The text patterns were chosen on the tuning shops:
  46 matching questions, 44 with a list answer and 2 `unanswerable`; the system had submitted a number 11 times, never right. Of the 13
  changed answers: wrong → abstain 6, **wrong → right 6** (the model rewrote a list), wrong → wrong 1. Wrong answers fell from 84 to 72.
- **"% change" questions.** A text pattern matches 268 train questions, 99% of them with a percent answer. On questions where the tiers
  disagree:

  | Model, shops | Disagreements | Current rule | Always JSON | Always SQL |
  |---|---|---|---|---|
  | Qwen3.5-9B, tuning | 23 | +5 | **+11** | −15 |
  | Qwen3-8B, tuning | 94 | +44 | **+62** | −66 |
  | Qwen3-8B, held-out | 7 | +3 | **+5** | −7 |
  | Qwen3.5-9B, held-out | 0 | — | — | — |

  It held for both models and on the held-out shops. The full replay changed 3 answers with Qwen3.5-9B (tuning shops +0.0022) and 13 with
  Qwen3-8B (tuning shops 0.9164 → 0.9232).
- **New combining rules:** (1) if both tiers say the shop does not record the information, answer `unanswerable` (§7); (2) when the tiers
  disagree, prefer the tier that gave the same answer on its first two tries; (3) drop a tier whose answer type does not fit the question
  (a percent when none was asked, a name for "how many", true/false for a question that is not yes/no); plus small fixes. Effect per
  mechanism with Qwen3.5-9B: self-agreement 14 up, 5 down; "both say not recorded" +13, 0 wrong; the rest +4. With Qwen3-8B: 19 up,
  3 down (tuning shops 0.9414 → 0.9523). A first report said the self-agreement rule made no answer worse; the replay found 5.
- **Vote between three systems:** the earlier system, this system with Qwen3-8B (after section 3) and this system with Qwen3.5-9B.

  | Rule | Tuning shops PA | Held-out PA |
  |---|---|---|
  | Submit when at least 2 of 3 agree, else the earlier system's answer | **0.9792** (2,601 submitted, 6 wrong) | 0.9579 |
  | Submit only when all 3 agree | 0.8922 (0 wrong) | — |
  | Vote of this system's two models only | 0.9338 | — |
  | Best single system | 0.9474 (this system, Qwen3-8B) | 0.9607 (earlier system); 0.9354 (Qwen3.5-9B); 0.8764 (Qwen3-8B) |

  The earlier system and this one fail on different questions: on the tuning shops, when they give the same answer (92% of questions),
  it is right 2,429 times and **wrong 0 times**. Voting between two models on the same code adds little, because their errors share the
  same data layer. **Dropped:** it needs two different LLMs, together over the contest's 15B-parameter limit, and two codebases; the team
  chose to keep one system.
- **Referee.** A fine-tuned Qwen2.5-Coder-3B (section 8) chose between the tiers on 41 disagreements from a live Qwen3.5-9B train log:
  +27 → +29 (3 up, 2 down). Always JSON gave +13, always SQL −3, and a perfect choice +37. About +0.002 PA, inside the noise.

## 5. Question normalisation

**How much do messy questions cost?** (Qwen3.5-9B, tuning shops)

| Questions | Count | Wrong | PA |
|---|---|---|---|
| With accents | 1,958 | 2.2% | 0.9346 |
| Without accents | 686 (26%) | 2.8% | 0.9227 |
| With abbreviations | 1,043 | 2.3% | 0.9300 |

The gap is 0.012 on 26% of the questions, so fixing every unaccented question would add about +0.003 overall.

**Rule-based normaliser, three levels** (Qwen3.5-9B, full train, compared with the same code without normalisation: full 0.9313,
tuning 0.9315, held-out 0.9298):

| Level | Questions with a fix | Full train | Tuning | Held-out | Decision |
|---|---|---|---|---|---|
| Telex typos only ("vowis ddown", "thangs") | 236 (8%) | **0.9363** (2,877 / 68 / 55) | 0.9365 | **0.9354** | Kept |
| Telex + abbreviation dictionary (103 entries + 52 shop terms) | 1,403 (47%) | 0.9353 | 0.9368 | 0.9242 | Dropped |
| Telex + 37 regional words | — | 0.9367 | 0.9372 | 0.9326 | Neutral, optional |

- **Telex only:** 21 answers changed, 16 up and 5 down. On the questions that had a fix, PA went from 0.8856 to 0.9492: the model misreads
  strings that are not Vietnamese words.
- **The dictionary part** (compared with Telex only) changed 55 answers on the tuning shops, 25 up and 26 down: noise. Qwen3.5-9B already
  understands common abbreviations ("dthu", "bn", "dc"); expanding them only changes the prompt, and the model samples again.
- **Regional words** compared with Telex only: 7 answers changed, 3 up and 4 down. Such words are rare in train, so neither benefit nor
  harm can be shown.
- Protecting product and customer names blocked 20 wrong "fixes" on the tuning shops (for example "gas" → "gá").

The final system cleans questions with Qwen3.5-4B + LoRA instead (see "Not covered").

## 6. Building the database

| Change | How it was checked | Result | Decision |
|---|---|---|---|
| Customer-name key keeps accents | All 30 train databases rebuilt; full train replayed (Qwen3.5-9B) | 0.9313 → **0.9223** (2,852 / 85 / 63); tuning 0.9315 → 0.9213; held-out 0.9298, unchanged | Dropped |
| Split customer names only on a real conflict; skip tables that have customer codes | md5 of every table and column against the old databases | 30 of 30 train databases byte-identical, so the score stays 0.9313 | Kept |
| Rounding with `Decimal` (exact halves were off with binary floats) | Held-out replay | 0 answers changed | Kept, for correctness |
| Week start, shifts, Tet and "last N days" read from the rulebook | Train rulebook; held-out replay | Same values as the hard-coded ones; prompts identical word for word; 0 answers changed | Kept |
| Order-header books read as sales tables; five steps that link tables within a shop | All 30 train databases rebuilt from cache; hash of every table | 0 of 30 train shops changed (the linking steps changed 11 of 15 team-generated shops) | Kept |
| A teammate's data-layer code merged (column aliases, return books, rulebook checks, …) | Full train, live run (Qwen3.5-9B) | 0.9520 → 0.9487 (2,901 / 55 / 44); held-out 0.9466 → 0.9438; 7 up, 14 down | Kept (within the noise) |
| A second merge of the teammate's code | All 30 train databases rebuilt | 29 of 30 identical; one shop changed only the source label of one column | Kept, no score |

- **The accent-keeping key.** The new databases differed from the old ones only in the text of the `customer_key` column and in its
  description line; the customer groups were identical, and no train shop has two names that differ only by accents. Both texts are in
  the SQL prompt of every shop that has the column. Result: 45 answers changed, 11 up and 27 down. In the noise run (a against b), 27
  changed, 13 up and 9 down. A sign test gives p ≈ 0.01: a real loss with no benefit.
- **The first merge.** In the 25 shops whose database did not change, correct answers went from 2,316 to 2,317. The whole drop is in 4 of
  the 5 shops whose database changed: −2, −5, −1, −3 points (the fifth shop 0). In three of them a due-date column was now labelled by the
  name dictionary instead of the LLM: same meaning, but its description line left the prompt, so debt questions were sampled again.
- **Lesson:** every piece of text in the database ends up in a prompt. Checking that the database "means the same" is not enough; a change
  to the database needs a full train run against a control.

## 7. Few-shot example selection: a reranker

Measured on **synthetic shops generated by the team**, not on the contest's train set. On the train example store itself, the Jaccard
selector already puts an example of the right kind in its top 6 for 99.2% of questions, so train cannot show a gain.

**Setup.** Qwen3-Reranker-0.6B (Apache-2.0, 0.596B parameters) reorders the top 20 of the Jaccard selector; the final pick is unchanged
(at most 2 examples per kind, 6 in total). An example is "relevant" when its plan signature matches the question's gold plan: coarse (how
parts are combined + source and operation) or fine (+ column and grouping). Three synthetic sets were used to choose and two as a test.

**Zero-shot** (coarse labels; share of questions with a relevant example in the top 6):

| Selector | Set 1 | Set 2 | Set 3 |
|---|---|---|---|
| Jaccard | 0.843 | 0.838 | 0.904 |
| Reranker, question text only | 0.836 | 0.838 | 0.904 |
| Reranker, question + plan summary | 0.838 | 0.811 | 0.912 |

The number of relevant examples in the top 6 fell on every set (set 1: 3.19 → 2.50). The top 20 of Jaccard only reaches 0.84–0.92: the
store lacks some operations, so reordering cannot help much.

**LoRA fine-tune** (r=16, lr 1e-4, 300 steps, 15,930 pairs: 6,372 positive, 9,558 negative; team-generated data only; 2,728 training
questions identical to evaluation questions removed). Fine labels:

| Set | Top 6 has a relevant example: Jaccard → fine-tuned | Top 1 relevant: Jaccard → fine-tuned |
|---|---|---|
| Set 1 | 0.806 → 0.760 | 0.699 → 0.725 |
| Set 2 | 0.802 → 0.793 | 0.703 → 0.784 |
| Set 3 | 0.864 → 0.864 | 0.792 → 0.848 |
| Test set A | 0.815 → 0.815 | 0.739 → 0.769 |
| Test set B | 0.747 → 0.716 | 0.668 → 0.675 |

- Better at top 1, never better at top 6, which is what the answer prompt uses. The number of relevant examples in the top 6 was lower on
  every set (test set A: 2.43 → 2.22). The test sets are small: one question in test set A is 0.8 points.
- Set 1 comes from the same generator as the training data, so its numbers are for reference only.
- The loss reached about 0 by step 150: templated data makes the task too easy. A run at lr 2e-4 diverged to NaN; an earlier run had 98%
  positive pairs because the Jaccard top-N in the team's store almost always shared the label, so negatives were then drawn from the whole
  store.
- **Dropped.** The better investment is an example store that covers every plan operation (section 3).

## 8. Fine-tuning

**Qwen2.5-Coder-3B for the SQL tier (dropped).** LoRA r=16, alpha=32 on q, k, v, o, gate and up projections of
Qwen2.5-Coder-3B-Instruct (fp16); lr 2e-4, 1 epoch, 8 samples per step. Run 1: 1,149 samples from 20 train shops. Run 2 continued from
run 1 at lr 1e-4 with 1,012 samples (Qwen3.5-9B answers as teacher labels, checked gold SQL from team-generated shops, 300 samples of run
1). Measured as one SQL attempt at temperature 0 plus one repair, on databases built by Qwen3.5-9B. The score is net: correct − wrong, not
divided by the number of questions.

| Set | Questions | 3B base | LoRA run 1 | LoRA run 2 |
|---|---|---|---|---|
| 5 train shops not used in training | 591 | +153 | +408 | +431 |
| 5 held-out train shops | 356 | +145 | +288 | +293 |

- Fine-tuning raised the net score of the small model a lot on both sets; run 2 against run 1 is within the noise.
- A third run (2,374 samples) was trained but not measured on these sets. Used as a referee between the two tiers, it added about
  +0.002 PA (section 4).
- With Qwen3.5-9B it would total 12.74B parameters (9.65B + 3.09B), under the 15B limit. The team stopped this direction; the 3B model's
  research-only license was also a risk.

## Not covered

- **Scores on the contest's test sets** are not reported here.
- **The final fine-tuned models.** The Qwen3.5-9B answer LoRA was trained partly on questions from the train example store, so its train
  and held-out scores would mean nothing; it was not scored on train. The Qwen3.5-4B question cleaner was only run on 150 train questions
  as a check (it rewrote 128, returned 21 unchanged, and 1 fell back to rules), with no score. That check found one bug: product names with
  "(M)" lost their ")" because the name placeholder did not cover the closing bracket.
- **Experiments without a clear result,** such as runs stopped by server failures, and runs on team-generated shops other than section 7.
