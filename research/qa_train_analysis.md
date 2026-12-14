# Analysis of the training questions and answers

Written on 2026-10-28, before the system was built. It covers the 3,000 question–answer pairs of the training set (30 shops). The structure of
the training set, the 106/106 recomputed answers and the data traps are in [train_analysis.md](train_analysis.md); the rules the answers
follow are in [rulebook_analysis.md](rulebook_analysis.md).

Intents were classified with regular expressions on unaccented text, so the counts are off by about ±5–10%. Some questions land in the wrong
intent (for example a revenue question counted as "number of orders"), so the value ranges in §1.2 use only the clean groups. The
classification script is not part of this repo.

**Summary.** The answer type is almost fully decided by the intent of the question. Numbers are always whole, percentages have at most
2 decimals, a top-N list always has exactly N items, and a name in an answer is the catalogue name with its code and unaccented spelling as
aliases. The same question asked on a different `as_of_date` gets a different answer. So the system needs a formatting step per intent after
the computation, and answers cannot be memorised from the question text.

## 1. Answers by intent

### 1.1 Answer type by intent

| Intent | Questions | Answer types |
|---|---|---|
| Total revenue | 494 | number 461, list 16 (several periods), date 8, unanswerable 7 |
| Number of orders | 267 | number 244, list 20, unanswerable 3 |
| Revenue of a product / product group | 255 | number 239, date 7, list 7, unanswerable 2 |
| Growth % | 202 | percent 199, unanswerable 2 |
| Quantity sold in a unit | 174 | number 173, unanswerable 1 |
| Average order value | 164 | number 164 |
| Cancellation rate | 140 | percent 139, unanswerable 1 |
| Share % (product group, channel, customer group) | 131 | percent 121, unanswerable 7 |
| Best day | 124 | date 122, unanswerable 2 |
| Cancelled / returned orders | 119 | number 113, list 3 |
| Top products | 95 | list 62, string 30, unanswerable 2 |
| Top customers | 90 | list 39, string 38, unanswerable 6 |
| Products with no sales | 86 | number 68, percent 12 |
| Effect of a price rise | 70 | percent 70 |
| Average purchase price | 62 | number 58, unanswerable 4 |
| Price on day D | 58 | number 58 |
| Stock | 53 | number 31, list 15 (whole / loose units), unanswerable 7 |
| New debt / repayments | 50 | number 34, list 14, unanswerable 2 |
| Gross / net profit | 46 | number 27, string 7, list 7, unanswerable 5 |
| Revenue by payment method / channel / shift | 43 | number 41, list 1, string 1 |
| Purchases / suppliers | 42 | number 34, string 7, unanswerable 1 |
| Total debt / customers still in debt | 31 | number 31 |
| Orders / days over a threshold | 26 | number 26 |
| Batches / expiry dates | 22 | number 11, date 5, list 3, unanswerable 3 |
| Top debtors | 21 | table 19, unanswerable 2 |
| Revenue rising every month | 21 | boolean 21 |
| Delivery trips | 16 | number 16 |
| Staff | 15 | number 9, string 4, unanswerable 2 |
| Debt age / overdue debt | 8 | number 4, list 4 |
| Subjective questions / outside the data | 8 | unanswerable 8 |

**The type is almost fully decided by the intent.** `unanswerable` answers are spread over almost every intent at a low rate (0–13%),
because they depend on whether the shop records that kind of data, not on the wording of the question.

### 1.2 Value ranges

These are the ranges of the real training answers. They can serve as sanity checks before an answer is submitted.

| Intent | Type | Min | Median | Max | Note |
|---|---|---|---|---|---|
| Cancellation rate | percent | 0.64 | 1.91 | 4.35 | |
| Growth % vs the previous period | percent | −55.17 | 0.83 | 149.43 | **94/199 negative** |
| Effect of a price rise | percent | −82.86 | 4.29 | 391.3 | 32/70 negative, 2 equal to 0 |
| Share % | percent | 2.27 | ~11.3 | ~79 | Estimate: some "what % does … contribute" questions were put in other groups by the regular expressions |
| Average order value | number | 69 thousand | 161 thousand | 1.6 million | depends on the industry |
| Price on day D | number | 1.6 thousand | 44 thousand | 1.0 million | |
| Average purchase price | number | 16 thousand | 145 thousand | 988 thousand | |
| Quantity sold in a unit | number | 9 | 129 | 6,066 | |
| Delivery trips in a month | number | 290 | 796 | 1,015 | |
| Debt repaid / collected by the whole shop in a month | number | 1.4 million | 3.1 million | 31.7 million | A question about one customer returns a list of 2 much smaller numbers, e.g. `[900, 300]` |
| Gross profit | number | −62.3 million | 41.3 million | 356.5 million | one negative value (a net profit) |

- **Numbers are always whole** in the training set (1,884/1,884), even the average order value and the average purchase price, because they
  are amounts of money rounded to the dong. The scoring rules allow 2 decimals, but no training answer has any.
- **Percentages have at most 2 decimals** and can be negative or above 100.
- **Only 4 answers are 0:**
  - 2 percent answers: the quantity sold did not change after a price rise (`biz_130`, `biz_112`).
  - 2 number answers: no products without sales (`biz_117`, `biz_116`).
  - By rulebook §7, "no data" is not "0": a period outside the data is `unanswerable`, not 0.

## 2. Lists and tables

### 2.1 Length

- **Questions with a top N:** 123/123 lists or tables have **exactly N items** (N = 3 or 5). The training set has no case with fewer than N
  candidates. The scoring rules say that when there are fewer than N candidates, the answer is all of them.
- **No list has only 1 item.** A "the most …" question always gets a string, never a one-item list.
- **Lists without an N in the question:**

  | Form | Questions | Example question | Example answer (items separated by ";") |
  |---|---|---|---|
  | 2 numbers | 55 | "how much revenue at the counter, and how much by phone"; "how much new debt, and how much was repaid"; "how many whole boxes, how many loose tablets" | `[149738300, 6739400]`, `[139000, 46333]`, `[19, 2]` |
  | 3 numbers | 27 | "revenue of the 3 consecutive months ending in month X"; "debt by age 0–7, 8–15, >15 days" | `[197963000, 207089500, 208231500]`, `[437700, 862750, 59867]` |
  | Names without an N | 1 | "which products expire in the next 120 days and are still in stock" | 11 names, sorted by earliest expiry date |

### 2.2 Order

- **Top N:** by the criterion, descending; ties by code ascending. By the scoring rules, questions with a tie at position N were removed from
  the question set.
- **Several quantities:** in **exactly the order the question gives them**. For the same two channels, "Zalo OA and at the counter" gives
  `[Zalo, counter]`, while "at the counter, … by phone" gives `[counter, phone]`.
- **Time series:** in time order, oldest month first. Many questions say so: "write 3 numbers in time order", "from the oldest month to the newest".
- **Products listed by expiry:** the product with the earliest expiry date first (rulebook §9).

### 2.3 Tables

- 19 questions, all "top N customers with the most debt, with the amount owed".
- The columns are always `["khach_hang", "so_tien_no"]` (customer, amount owed); the number of rows is N.
- Scoring rules: columns are matched by name, and by position if the names do not match; the order of rows does not matter.

## 3. Dates and booleans

### 3.1 Dates

| Form | Questions | Question |
|---|---|---|
| `yyyy-mm-dd` | 129 | "which day had the highest revenue", "by revenue, which day sold best", "when does the batch closest to expiry expire" |
| `yyyy-mm` | 16 | All are "of months A, B, C, which month had the highest revenue" |

**The day with the highest revenue is most often a Saturday:**

| Day | Sat | Sun | Mon | Wed | Thu | Fri | Tue |
|---|---|---|---|---|---|---|---|
| Questions | 42 | 23 | 23 | 12 | 12 | 12 | 5 |

This fits the organiser's description of the data as "seasonal (Tet, Mid-Autumn, holidays, paydays, weekends)".

### 3.2 Booleans

- 23 questions: **13 false, 10 true**.
- All are of the form "did revenue rise every month over 3 months", "was each month higher than the one before", "is it true that month B
  was higher than month A and month C higher than month B".

## 4. Ranking criteria

Training questions usually **state the criterion**, so there is little ambiguity:

| Wording | Questions | Criterion | Type |
|---|---|---|---|
| "spent the most", "bought for the most money" | ~30 | the customer's revenue (by customer code) | list / string |
| "bought the most orders / the most times" | ~11 | number of orders | string |
| "by revenue, which day sold best" | 29 | revenue per day | date |
| "sells well", "hottest", "sold the most", "best seller" | 66 | quantity converted to the base unit | list 41 / string 25 |
| "most profitable", "highest gross profit" | 6 | total gross profit | string |
| "best salesperson" | 4 | revenue per staff member | string (**the staff code**, such as `NV001`, because the data records only the seller's code) |
| "supplier we bought the most from (by money)" | ~7 | purchase cost | string |

- **No training question uses an implicit criterion**, that is, a ranking word whose criterion is not stated in the question and has to come
  from the rulebook. So the training answers cannot check how such criteria are handled.

## 5. Gold answers and `alias`

### 5.1 Rules

Checked against the data of `biz_108` and `biz_111`:

- **The gold answer is the name in the catalogue**, with full accents. It never includes a phone number: 0/578 names.
- **`alias` holds:**
  - **The code** (`SP0036`, `KH0015`), if the shop has codes.
  - **Spellings that are still different after normalisation under the scoring rules.** Mostly the unaccented spelling ("Snack Oishi tom
    cay 40g", or a customer name without accents) and the customer name written with a phone number ("name + phone number", "name (phone number)").
- **Not in `alias`:** variants that differ only in case, spaces or punctuation ("TƯƠNG ỚT CHINSU 250G", "Tương  ớt Chinsu 250g"), because
  the scoring rules already treat them as the same.

Examples:
```json
{"type": "string", "answer": "<customer name, with accents>", "alias": ["KH0015", "<the same name, without accents>"]}
{"type": "list", "answer": ["Snack Oishi tôm cay 40g", "Mì Hảo Hảo tôm chua cay", "..."],
 "alias": [["SP0036", "Snack Oishi tom cay 40g"], ["SP0016"], ["..."]]}
```

### 5.2 Counts

| | Names |
|---|---|
| Code in the alias | 362 |
| No code in the alias (the shop has no product or customer codes, e.g. `biz_114`, `biz_122`, `biz_125`) | 216 |
| The answer is a staff code (`NV001`…) | 7 |
| Gold answer made of ASCII characters only | 26 (names that have no accents to begin with: "Bia Tiger lon", "Coca-Cola lon", "Pepsi 330ml", "NV001"…) |

## 6. Identical questions in the same shop

There are 16 pairs of word-for-word identical questions in the same shop. In every pair the `as_of_date` differs, and the answer changes
exactly with the date:

| Shop | Question | as_of → answer |
|---|---|---|
| biz_110 | what was the shop's revenue yesterday? | 2026-06-27 → 4,695,500; 2026-02-15 → 1,216,000 |
| biz_103 | compared with the same period last month, rev from the start of this month to the end of today… | 2025-09-27 → 0.92; 2025-09-22 → 6.1 |
| biz_117 | how many products still on sale sold nothing in the last 7 days | 2026-02-15 → 4; 2025-04-06 → 1 |
| biz_118 | by what % did revenue from the start of this month to today rise or fall | 2026-03-13 → 23.42; 2025-10-22 → −23.95 |
| **biz_112** | **tell me last week's rev** | **2026-03-16 → 73,676,500; 2026-03-21 → 73,676,500** (the same "last week") |

**The answer depends entirely on `as_of_date`**, so answers cannot be memorised by question text. The `biz_112` pair shows that two
`as_of_date`s in the same week (16/03 and 21/03/2026) give the same "last week", and therefore the same answer.

## 7. What this means for the system

1. **A formatting step per intent**, run after the computation:
   - Money and counts: whole numbers; money rounded to the dong, half a dong rounded up.
   - Percentages: 2 decimals, with a minus sign for a fall.
   - "Which day" gives `yyyy-mm-dd`; "which month" gives `yyyy-mm`.
   - Top N gives a list of exactly N items. "The most …" gives a string.
   - Several quantities: a list in exactly the order of the question. A series of months: a list in time order.
   - Top debtors: a table with the columns `khach_hang`, `so_tien_no`.
   - Staff: return the code, if the data records only the code.
2. **Returned names:** group by code, then take the name from the catalogue (with accents). If the shop has no catalogue, take the most
   frequent accented spelling. Remove phone numbers from customer names.
3. **Sanity checks following §1.2**, for example a cancellation rate outside 0–10%, an average order value far from the shop's prices, or a
   negative quantity. For such an answer it is better to abstain than to submit (a wrong answer is −1, `abstain` is 0).
