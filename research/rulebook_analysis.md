# Analysis of the rulebook

Written on 2026-10-28, before the system was built. It covers the training set's `rulebook.md` (142 lines). The answer checks it refers to are in
[train_analysis.md](train_analysis.md). Counts of questions per rule (§2 below) use regular expressions on unaccented text, so they are estimates.

**Summary.** The rulebook has about 60 rules in tables, plus the general sections §7–§10, and many of them go against common sense. Each
question set comes with its own rulebook, which can add, drop or change rules. So the system should treat the rulebook as a **specification
read at run time**, while the core rules (§1 revenue, §2 time) are best written as deterministic code.

## 1. Sections

| Section | Contents | Rules |
|---|---|---|
| Introduction | "If the question says otherwise, follow the question; if not, apply the default rules." Today = `as_of_date`. Records after today count as not yet happened, **except cancelled / returned status**: that follows the status written on the order, even if the return slip is dated after today | — |
| §1 Orders and revenue | which orders count as revenue, "how much money was made", which period an order belongs to, cancelled orders, number of orders, revenue of one order, by payment method, by customer group, cancellation rate, growth %, difference (as a number) | 11 |
| §2 Time | day X / today / yesterday, "up to the end of day X", from X to Y, last N days, over / above / below N, week, month M/Y, this month, year to date, month / quarter without a year, Tet, morning / afternoon shift | 12 |
| §3 Ranking | products (and the service fee), product groups, best sellers, "how many <unit> were sold", most profitable product, identifying customers, best staff member, average order value | 8 |
| §4 Debt | orders that count towards debt, debt of one order at day X, debt per customer, COD and e-commerce orders, debt age, new debt / repayments | 6 |
| §5 Stock, purchases, cost | purchase cost, purchased minus sold, average purchase price, stock in large units, stock value, out of stock at end of day, products with no sales, price of X on day D, effect of a price rise, cost price, gross profit, net profit | 12 |
| §6 By industry | industry rules override the general ones: coffee (sizes M/L), pharmacy (4 rules), building materials (deliveries in several trips) | 6 |
| §7 Cannot be answered | not enough data; no inferring from other columns; no data ≠ 0; a period partly inside the data is computed on the part that has data | — |
| §8 How files are written | names and codes, blank cells inherit, 4 order statuses, duplicate rows within one order, tables not kept by order, dates without a year | 6 |
| §9 Answers and scoring | the format of each type, rounding, how numbers / strings / lists / tables are compared, ties | — |
| §10 Terms | base unit and large unit; a unit with no conversion row has factor 1 | — |

## 2. Which rules the questions use most

Number of training questions that touch each group of rules:

| Group of rules | Questions |
|---|---|
| §1 Revenue (definition) | ~1,490 |
| §1 Number of orders | ~860 |
| §2 Day X / today / yesterday | 657 |
| §3 How many <unit> were sold (one product) | ~390 |
| §3 Identifying customers / top customers | ~290 |
| §2 "Up to the end of day X" (amounts remaining) | 256 |
| §1 Growth % | 255 |
| §3 Average order value | 231 |
| §2 This month / same period | 161 |
| §2 This week / last week | 142 |
| §1 Cancellation rate | 140 |
| §2 Thresholds ("above N" / "N or more") | 130 |
| §4 Debt (total, per customer) | 120 |
| §5 Purchase cost / suppliers | 114 |
| §6 Pharmacy (prescription, expiry, active ingredient, batch) | ~110 |
| §5 Products with no sales | 95 |
| §2 Morning / afternoon shift | 77 |
| §5 Stock value / stock | 71 |
| §5 Effect of a price rise | 70 |
| §3 How many <unit> were sold (all products) | 62 |
| §4 New debt / repayments | 54 |
| §6 Coffee sizes M/L | 46 |
| §2 Last N days | 46 |
| §1 By customer group | 44 |
| §1 Difference (as a number) | 41 |
| §5 Gross / net profit | 40 |
| §1 By payment method | 35 |
| §2 Year to date | 33 |
| §2 Month / quarter without a year | 24 |
| §7 Subjective questions / attributes not recorded | 19 |
| §3 Staff | 18 |
| §6 Building materials, delivery trips | 16 |
| §4 Debt age | 9 |
| §2 Tet | 5 |
| §5 Purchased minus sold | 4 |
| §5 Out of stock at end of day | 1 |

**The core of the task is §1 and §2:** the definitions of revenue and of an order, and how time periods are read, appear in most questions.
One mistake there makes many answers wrong at once.

## 3. Concepts that are easy to confuse

This is where the rulebook most often leads a system astray: one everyday word with several different definitions.

| Concept | The different definitions |
|---|---|
| **The amount of an order** | *Revenue* (§1) = sum of the line amounts (after line discounts; **not** minus the order-level discount, **no** VAT, **no** delivery fee). *Debt* (§4) = the unpaid part of the **order total** (after the order-level discount, **including** the delivery fee) |
| **Cost** (4 kinds) | *Gross profit*: quantity × the cost **written on the sales line**, not recomputed. *Stock value*: stock × the cost **in the catalogue**. *Cost tied up in a batch that expires soon*: stock left × **that batch's own** purchase price, not the average cost. *The "cost price" rule*: weighted average over batches at the time of sale (it describes how the data was generated) |
| **Which orders count** | *Revenue, number of orders, best sellers, products with no sales, price rises*: without cancelled and returned orders (a **partial** return also drops the whole order); orders in delivery count. *Cancellation rate*: the denominator is **all** orders placed in the period. *Debt*: only cancelled orders are dropped; **returned orders still count** if money is owed. *Price on day D*: **includes** lines of cancelled and returned orders. *Delivery trips*: include trips of orders that were later returned |
| **The "most" product** | *Best seller / sold the most*: by quantity in base units. *Most profitable*: by total gross profit |
| **Walk-in customers** | Not customers: not counted, not ranked, no row in the debt-per-customer table, **not part of the "retail" group**. But they **do count in total debt** and in the **denominator** of customer-group shares |
| **Service fee** | Not a product (not ranked, not counted), but **part of** revenue and of the denominator of product-group shares |
| **Money paid by customers** | A payment on the purchase day is **paid at purchase**, not a debt repayment. Refunds for returns are **not** subtracted from repayments. COD and e-commerce orders are **never** debt. Revenue by payment method follows the method **written on the order**: a debt order does not count as cash even if the customer later pays in cash; COD is not cash |

## 4. Rules that go against common sense

### 4.1 Time (§2)
- **"Last week"** is the **whole** previous week, Monday to Sunday, not the last 7 days. **"This week"** is Monday to the end of today.
- **"This month vs last month"**: take only **the same number of days** of last month. If last month has no such day, take all of last month.
- **"Last N days"** **includes today**.
- **"Over N, more than N, above N, below N"** exclude N; **"N or more"** includes N.
- **"Month M, quarter Q" without a year**: this year, unless that period is after today, then last year.
- **"Up to the end of day X"** (amounts remaining): everything **from the start of the data** to the end of day X, not just this month.
- **"Tet of year Y"**: from the 23rd of the last lunar month (lunar year Y−1) to the end of the 10th day of the first lunar month (lunar year Y),
  from `calendar.csv`. **"Compared with before Tet"**: the same number of days just before the 23rd of the last lunar month.
- **Morning shift** is 06:00–13:59, **afternoon shift** 14:00–21:59, by order creation time. In **"afternoon vs morning"**, the morning is the base.

### 4.2 Measures and filters
- **"How many <unit> were sold"**: only products whose **base unit** is that unit, including lines sold in a larger unit.
- **Products with no sales**: must have **sold before the period**.
- **Out of stock at end of day**: only products **bought to resell** (not drinks or dishes made on site). A product that ran out during the
  day but was restocked before the end of the day does not count.
- **Effect of a price rise**: take the **first** time the price reached that level; compare the N days from D (D included) with the N days just before D.
- **Purchase cost**: an "opening stock" slip is a purchase slip like any other. **Average purchase price**: weighted by purchased quantity, in the purchase unit.
- **Stock in large units**: `[whole large units, loose base units]`. With several unit levels, the loose part is still in base units.
- **Net profit**: gross profit minus **every item** in the month's expense book, including repairs and equipment.

### 4.3 Entities
- **Identifying customers:**
  - A shop with customer codes: each **code** is one customer, so two codes with the same name are two customers.
  - A shop without codes: by name. Two names that **differ only in spelling** are one customer; different letters or numbers are two customers.
- **Product groups**: exactly the group named in the question; groups with similar names are not merged.
- **Names** (§8): different names for the same thing are one thing; when the file has codes, go by the code.

### 4.4 By industry (§6)
- **Coffee:** sizes M/L come from the `(M)`/`(L)` suffix at the end of the name, case-insensitive.
- **Pharmacy:**
  - The active ingredient must be written **exactly** so; a combination of ingredients is a separate kind.
  - Batch closest to expiry: only batches in stock and **not yet expired**.
  - Products expiring in the next N days: expiry date from D to the end of D + N.
- **Building materials:** each trip of each order is one trip, including orders that were later returned.

### 4.5 Cannot be answered (§7) and reading files (§8)
- A period **entirely** outside the data, or information the shop does not record: answer `unanswerable`, **not 0**.
- A period only **partly** inside the data: **compute on the part that has data**.
- Information the file does not record is **not inferred from another column**, unless the rulebook says how.
- Blank cells in the later rows of a group **inherit from the group's first row**. A blank does not mean a walk-in customer or a completed order.
- Two identical rows **within one order** are an export error and count once. Identical rows of **two different orders** are two sales.
  In a **table not kept by order**, both rows count.
- A date without a year takes **the year of the sheet** it is in.

### 4.6 Answer format (§9)
- Each type has **exactly one format**; a wrong format is a wrong answer.
- **Rounding:** money with a fractional part is rounded to the dong, and an average of money is money. Percentages and other averages are rounded to 2 decimals.
- **Strings:** case, spaces and punctuation are ignored; any spelling found in the file, the code, or a customer name with its phone number
  as in the file is accepted. **Vietnamese accents must be right.**
- **Lists:**
  - Top k is sorted by the criterion, descending.
  - A "list" with a measure is sorted by the measure descending, ties by code ascending.
  - A list of products by expiry puts each product's earliest expiry first, ties by code.
  - A list that only filters, with no measure, is sorted by code ascending.
  - Ties go by code ascending (by name when there is no code).
- **Tables:** the first column is the object's name, the other columns are the measures in the order the question gives them.

## 5. How much was checked against the answers

| Level | Rules |
|---|---|
| **Checked against training answers** (about 35 rules, through 106/106 questions on 6 shops, see [train_analysis.md](train_analysis.md)) | Revenue, number of orders, cancellation rate, growth (vs last month and vs the same month last year), by channel, by payment method, by customer group, best staff member, customers by code, average order value (half up). Morning / afternoon shift, last week, this month vs the same period, last N days, Tet. Best sellers, how many <unit> were sold (size M/L over all drinks), gross profit, most profitable product. Debt (total, number of customers, top customers, debt age, older than N days, repayments in a period). Purchase cost, top supplier, purchased minus sold, average purchase price, whole / loose stock, stock value, products with no sales, price on day D, effect of a price rise. Pharmacy (prescription, active ingredient, expiring in N days and the cost tied up, batch closest to expiry). Delivery trips. Service fee in revenue. Duplicate rows within an order. Dates without a year. List order by expiry |
| **Asked in training questions but not checked** | Difference (as a number), year to date, month / quarter without a year. Walk-in customers in total debt, e-commerce orders. Out of stock at end of day, net profit. Customers by name (shops without codes). Blank cells inheriting. "Customers who bought" and the share of customers with N or more orders. Revenue rising every month (boolean) |

## 6. Where the rulebook is not clear

| Unclear point | Suggested handling |
|---|---|
| How money and percentages are rounded (only the average order value says "half a dong rounds up") | Round half up everywhere; this matched 100% of the checked training answers |
| Which shift an order outside 06:00–21:59 belongs to | No shift |
| Tet windows of different lengths (the last lunar month has 29 or 30 days) when comparing this Tet with last Tet | Compare the totals of each window; this matches the answer at `biz_123` (−14.45) |
| A period, or reference period, only **partly** inside the data | The data of every shop starts on the 1st of a month, so this mainly happens with **quarters or years** (e.g. "Q1/2025" when the data starts on 2025-02-01). By §7, compute on the part with data (February–March). If the reference period is **entirely** outside the data, the answer is `unanswerable`, as in training: `biz_106` starts on 2025-02-01, so "growth of February 2025 vs January 2025" is `unanswerable`. No training question checks the partial case, so be careful |
| A new industry with no §6 rule | Let the model read the shop's README and apply the general rules; if what is needed is not defined, abstain |
| "If the question says otherwise, follow the question": questions with their own criterion ("by money", "including cancelled orders", "not counting accessories") | Always extract the criterion stated in the question first, then apply the default rules |

## 7. What this means for the system

1. **A library of core rules in deterministic code, tested on the training set:**
   - Filtering valid orders for each purpose (revenue, debt, cancellation rate, price, delivery trips).
   - Revenue, number of orders, debt calculations.
   - A time-period parser following §2 (week, this month, same period, N days, Tet, month / quarter without a year).
   - Ranking with ties broken by code.
   - Rounding and answer formatting following §9.

   This covers most questions and should not be left to the model's own reasoning.
2. **Give the model the rulebook text** for industry rules and new rules. It is possible to pass only the sections that matter for the
   question, but the introduction, §7, §8 and §9 should always be included.
3. **Compare a new question set's rulebook with the known one** as soon as it arrives:
   - A **new** rule: have the model work from the rule's text.
   - A **dropped** rule: do not use the old definition; a question that still needs it goes to a path that reads the current rulebook text, or abstains.
   - A **changed** rule: do not reuse the old function. If only a parameter changed, reuse the function with the new value; otherwise treat
     it as a new rule. The code is frozen when the test set runs, so functions cannot be fixed then.
4. **An `unanswerable` gate following §7:** the shop does not record the kind of information the question needs, or the period is entirely
   outside the data. Where §6 is unclear, abstain.
