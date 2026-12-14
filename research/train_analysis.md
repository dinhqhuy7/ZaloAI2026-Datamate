# Analysis of the training set

Written on 2026-10-28, before the system was built. It covers only the training set (30 shops, 3,000 questions with answers).

**Summary.** We wrote small pandas solvers that read the raw files and apply the training rulebook, and recomputed 106 answers on 6 shops:
**all 106 matched**. Every mismatch on the first try was a bug in our solver, never an ambiguous or wrong answer. So the training answers are
deterministic, and the hard parts of the task are reading messy files, understanding the question, and knowing when to answer `unanswerable`.

## 1. What the training set looks like

### 1.1 Industries and question counts

| Industry | Shops | Simple shops (40 questions) | Full shops (118–119 questions) |
|---|---|---|---|
| Grocery | 101, 102, 103, 107, 108, 109 | 101, 107 | 102, 103, 108, 109 |
| Coffee / milk tea | 104, 105, 106, 110, 111, 112 | 110 | 104, 105, 106, 111, 112 |
| Building materials | 113–118 | 113, 114 | 115, 116, 117, 118 |
| Pharmacy | 119–124 | — | 119–124 |
| Restaurant | 125–130 | 125, 126 | 127, 128, 129, 130 |

The industry was inferred from the product names in the answers and from the product-group column. `biz_110` has only a list of invoices, no
order lines; its order values are small (35–81 thousand dong), so it is most likely a coffee shop.

- **7 simple shops:** one file, no customer codes, few columns. Each has exactly **40 questions**, and the answers are only of type number,
  date or string: **no percent, list, table, boolean or `unanswerable`**.
- **23 full shops:** 118–119 questions each, with every answer type.
- Total: 7 × 40 + 23 × ~118 = 3,000 questions.

### 1.2 Data period

We read the actual sale-date column, merged all sheets, and compared it with the "data up to …" line in each shop's README.

| Shop | Start | End (README) | Months | Sales rows / orders | Date source |
|---|---|---|---|---|---|
| biz_101 | 2025-06-01 | 2026-08-24 | 15 | 56,501 rows | `ban_hang.csv` / Ngày tháng |
| biz_102 | 2025-01-01 | 2026-06-16 | 18 | 86,029 rows | `DonHang_ChiTiet.xlsx` / Ngày đặt hàng |
| biz_103 | **2025-04-01** | 2026-07-09 | 16 | 18,133 rows | `DonHang_ChiTiet.xlsx` |
| biz_104 | 2025-04-01 | 2026-06-02 | 15 | 62,451 rows | `DonHang_ChiTiet.xlsx` |
| biz_105 | 2025-02-01 | 2026-06-24 | 17 | — | `SoBanHang_1.xlsx` + `SoBanHang_2026.xlsx` |
| biz_106 | 2025-02-01 | 2026-09-14 | 20 | 78,847 | `DanhSachHoaDon.xlsx` / Thời gian |
| biz_107 | 2025-03-01 | 2026-07-22 | 17 | 43,079 rows | `SoBanHang.xlsx` / ngay_ban |
| biz_108 | 2025-01-01 | 2026-05-29 | 17 | 31,501 orders | `DanhSachHoaDon.xlsx` |
| biz_109 | 2025-01-01 | 2026-08-05 | 20 | 33,065 orders | `DuLieuBanHang.xlsx` |
| biz_110 | 2025-05-01 | 2026-07-03 | 15 | 28,888 orders | `danh_sach_hoa_don.csv` |
| biz_111 | 2025-01-01 | 2026-08-19 | 20 | 66,469 orders | `don_hang.csv` |
| biz_112 | **2025-04-01** | 2026-07-31 | 16 | — | `So_chi_tiet_ban_hang_1.xlsx` + `_2026.xlsx` |
| biz_113 | 2025-02-01 | 2026-08-09 | 19 | 32,994 rows | `SoBanHang.xlsx` |
| biz_114 | 2025-01-01 | 2026-06-21 | 18 | 26,119 rows | `ban_hang.csv` |
| biz_115 | 2025-02-01 | 2026-05-16 | 16 | 28,721 rows | `So_chi_tiet_ban_hang.xlsx` |
| biz_116 | 2025-05-01 | 2026-09-03 | 17 | 39,889 rows | `Bao_cao_ban_hang.xlsx` |
| biz_117 | 2025-01-01 | 2026-05-20 | 17 | 25,228 rows | `SoBanHang.xlsx` / Ngày lập |
| biz_118 | 2025-02-01 | 2026-09-10 | 20 | 46,001 rows | `So_chi_tiet_ban_hang.xlsx` |
| biz_119 | 2025-01-01 | 2026-07-13 | 19 | 34,047 orders | `DanhSachHoaDon.xlsx` |
| biz_120 | 2025-01-01 | 2026-06-12 | 18 | 48,389 orders | `DanhSachHoaDon.xlsx` |
| biz_121 | **2025-03-01** | 2026-09-20 | 19 | 44,042 rows | `DonHang_ChiTiet.xlsx` |
| biz_122 | 2025-01-01 | 2026-07-17 | 19 | — | `DonHang_ChiTiet_1.xlsx` + `_2026.xlsx` |
| biz_123 | 2025-01-01 | 2026-06-28 | 18 | 33,630 orders | `pos.sqlite` / ThoiGianLap |
| biz_124 | 2025-01-01 | 2026-05-25 | 17 | 51,044 orders | `BanHang_HoaDon.xlsx` |
| biz_125 | 2025-01-01 | 2026-05-11 | 17 | 79,052 rows | `ban_hang.csv` |
| biz_126 | 2025-01-01 | 2026-06-06 | 18 | 66,429 rows | `SoBanHang.xlsx` |
| biz_127 | 2025-03-01 | 2026-07-28 | 17 | 33,874 orders | `don_hang.csv` |
| biz_128 | 2025-04-01 | 2026-09-07 | 18 | 26,505 orders | `DanhSachHoaDon.xlsx` |
| biz_129 | 2025-01-01 | 2026-08-14 | 20 | 38,499 orders | `don_hang.csv` |
| biz_130 | 2025-02-01 | 2026-08-29 | 19 | — | `So_chi_tiet_ban_hang_1.xlsx` + `_2.xlsx` |

- **15–20 months of data**, starting between 2025-01 and 2025-06 and ending between 2026-05 and 2026-09.
- **The real last date matches the README.** The 4 shops that seemed to differ (105, 112, 122, 130) split their data over several files; with all files merged, they match.
- **The start date explains many `unanswerable` answers.** `biz_103` and `biz_112` start in 04/2025, so every question about 02–03/2025 is
  `unanswerable`. The same holds for `biz_121` (starts 03/2025) asked about 02/2025, and `biz_106` (starts 02/2025) asked about 01/2025 or about
  growth from January to February. The start of the data is therefore a **reliable signal** for `unanswerable`.
- **Pick the right date column.** The files have many other date columns (birth date, customer creation date, batch expiry up to 2026-12,
  purchase date, payment date). Picking the wrong one gives a wrong period (for example data "from 2021" or "until 2026-12").

### 1.3 Kinds of data and `unanswerable` answers per shop

| Shop | Questions | Unans. | Files | Special data (from the README's "conventions" part) |
|---|---|---|---|---|
| biz_101 | 40 | 0 | 1 | Unit conversions listed in the README |
| biz_102 | 119 | 0 | 2 | Orders split into monthly sheets + a conversion sheet |
| biz_103 | 119 | **12** | 2 | Only an order book + conversions; data starts 04/2025 |
| biz_104 | 119 | 0 | 2 | Same as 102 |
| biz_105 | 119 | 5 | 6 | Hand-kept book; returns written as negative numbers; price list; stock; purchases |
| biz_106 | 119 | 7 | 10 | POS: debt per payment, stock, purchases, cost price |
| biz_107 | 40 | 0 | 1 | One-sheet book, no order id, no customers |
| biz_108 | 119 | 0 | 7 | Software export: closing debt balance, stock, purchases, customer groups, channels, staff |
| biz_109 | 118 | 2 | 2 | POS: debt per payment, stock, purchases, cost price |
| biz_110 | 40 | 0 | 1 | Only a list of invoices (no order lines); closing debt balance |
| biz_111 | 118 | 0 | 5 | CSV files joined by codes: debt per payment, customer groups, channels, payment methods |
| biz_112 | 118 | **12** | 3 | Detailed book + catalogue, cost price; no customers, purchases, stock or debt; starts 04/2025 |
| biz_113 | 40 | 0 | 1 | One-sheet book |
| biz_114 | 40 | 0 | 1 | Flat CSV |
| biz_115 | 118 | 0 | 4 | Payment due dates, deliveries in several trips, cost price |
| biz_116 | 118 | 0 | 1 (4 sheets) | Same as 115 |
| biz_117 | 118 | 3 | 7 | Hand-kept book; returns as negative numbers; price list; stock; purchases; due dates; deliveries |
| biz_118 | 118 | 6 | 4 | Due dates, deliveries; no stock or purchases |
| biz_119 | 118 | 0 | 10 | Complete: closing debt, stock, purchases, batches / expiry dates, prescription drugs |
| biz_120 | 118 | 0 | 10 | Same as 119, plus cost price |
| biz_121 | 118 | 7 | 2 | Batches / expiry, drugs; no debt or stock; starts 03/2025 |
| biz_122 | 118 | 4 | 9 | Batches / expiry, drugs, purchases |
| biz_123 | 118 | 2 | 1 (sqlite) | POS with 17 tables: debt per payment, stock card, purchases, cost price, batches |
| biz_124 | 118 | 2 | 13 | Many sources: debt, stock, purchases, cost price, batches, price list, expense book |
| biz_125 | 40 | 0 | 1 | Flat CSV, service fee |
| biz_126 | 40 | 0 | 1 | One-sheet book, service fee |
| biz_127 | 118 | 0 | 5 | CSV files joined by codes: debt, service fee |
| biz_128 | 118 | 0 | 8 | Software export: closing debt, stock, purchases, tables, service fee |
| biz_129 | 118 | 0 | 5 | CSV files joined by codes: debt, service fee |
| biz_130 | 118 | 8 | 3 | Detailed book + catalogue, cost price; no customer codes |

**Patterns:**
- **`unanswerable` answers cluster in shops that lack a kind of data**, or that start late: 103 (12), 112 (12), 130 (8), 106 (7), 121 (7), 118 (6), 105 (5).
- **Shops of the same size get almost the same questions.** When a shop lacks a kind of data (stock, purchases, debt, channels, customer
  groups, expiry dates, customers), the questions about it are `unanswerable`.
- **Shops with a history of every payment** (106, 109, 111, 123, 124, 127, 129) get questions about debt at past dates. **Shops with only a
  closing debt balance** (108, 110, 119, 120, 128) get debt questions only at the last date of the data.

### 1.4 Answer types per shop

| Shop | number | percent | list | date | string | table | boolean | unans. |
|---|---|---|---|---|---|---|---|---|
| biz_101 | 34 | 0 | 0 | 4 | 2 | 0 | 0 | 0 |
| biz_102 | 80 | 20 | 13 | 5 | 1 | 0 | 0 | 0 |
| biz_103 | 59 | 31 | 7 | 5 | 2 | 0 | 3 | 12 |
| biz_104 | 83 | 22 | 6 | 5 | 3 | 0 | 0 | 0 |
| biz_105 | 67 | 25 | 12 | 3 | 5 | 0 | 2 | 5 |
| biz_106 | 72 | 19 | 11 | 1 | 3 | 5 | 1 | 7 |
| biz_107 | 35 | 0 | 0 | 4 | 1 | 0 | 0 | 0 |
| biz_108 | 72 | 33 | 4 | 6 | 4 | 0 | 0 | 0 |
| biz_109 | 75 | 18 | 13 | 3 | 3 | 2 | 2 | 2 |
| biz_110 | 35 | 0 | 0 | 5 | 0 | 0 | 0 | 0 |
| biz_111 | 72 | 29 | 9 | 6 | 0 | 2 | 0 | 0 |
| biz_112 | 73 | 25 | 5 | 1 | 0 | 0 | 2 | 12 |
| biz_113 | 35 | 0 | 0 | 2 | 3 | 0 | 0 | 0 |
| biz_114 | 31 | 0 | 0 | 6 | 3 | 0 | 0 | 0 |
| biz_115 | 82 | 23 | 3 | 9 | 1 | 0 | 0 | 0 |
| biz_116 | 80 | 22 | 10 | 6 | 0 | 0 | 0 | 0 |
| biz_117 | 67 | 24 | 11 | 6 | 5 | 0 | 2 | 3 |
| biz_118 | 62 | 32 | 5 | 6 | 7 | 0 | 0 | 6 |
| biz_119 | 81 | 24 | 5 | 5 | 3 | 0 | 0 | 0 |
| biz_120 | 82 | 25 | 6 | 3 | 2 | 0 | 0 | 0 |
| biz_121 | 57 | 31 | 11 | 5 | 4 | 0 | 3 | 7 |
| biz_122 | 59 | 38 | 8 | 5 | 2 | 0 | 2 | 4 |
| biz_123 | 68 | 16 | 13 | 4 | 11 | 3 | 1 | 2 |
| biz_124 | 59 | 25 | 11 | 6 | 9 | 3 | 3 | 2 |
| biz_125 | 35 | 0 | 0 | 3 | 2 | 0 | 0 | 0 |
| biz_126 | 30 | 0 | 0 | 6 | 4 | 0 | 0 | 0 |
| biz_127 | 73 | 23 | 14 | 4 | 2 | 2 | 0 | 0 |
| biz_128 | 87 | 22 | 2 | 4 | 3 | 0 | 0 | 0 |
| biz_129 | 75 | 22 | 8 | 9 | 2 | 2 | 0 | 0 |
| biz_130 | 64 | 29 | 6 | 8 | 1 | 0 | 2 | 8 |

In the full shops, more `unanswerable` answers go with more percent answers (103, 118, 121, 122). The question generator probably replaces
questions that would be `unanswerable` with ratio or growth questions, which need only sales data.

## 2. Recomputing the answers from the rulebook: 106/106 match

| Shop | Format | Questions | Intents checked | Result |
|---|---|---|---|---|
| biz_101 | Grocery, one flat CSV | 10 | monthly revenue, revenue of one day, orders yesterday, orders in Q4, revenue of one product in a month, price on day D per unit | **10/10** |
| biz_108 | Grocery, software export, 7 xlsx files | 22 | monthly revenue; average order value (round half up); cancellation rate; growth % vs last month and vs the same month last year; revenue of wholesale customers; share of the loyal group (a given month and this month); revenue by channel; revenue per staff member; best staff member; top customer by money; morning-shift revenue; afternoon vs morning shift (a month and last week); best day; top 5 best sellers; purchase cost in a month; average purchase price; stock at end of day; price on day D; list of 2 channels | **22/22** |
| biz_111 | Coffee, 5 CSV files joined by codes | 13 | customers still in debt; top 5 debtors (table); debt repaid in a month (5 months); cups of size M and size L over all drinks; cups yesterday; top 5 customers by revenue; vs the same period last year; share of the smoothie group | **13/13** |
| biz_123 | Pharmacy, POS sqlite with 17 tables | 17 | stock value at catalogue cost; product with the highest gross profit; debt in 3 age buckets (0–7, 8–15, >15 days); debt older than 15 days; customers in debt at a past date; batch closest to expiry; cost tied up in stocked batches that expire soon; products expiring in the next 120 days; Tet revenue vs last Tet; best seller during Tet; customers with 4 or more orders; purchased minus sold; revenue by active ingredient; revenue of prescription drugs; monthly revenue; price of one tablet on day D | **17/17** |
| biz_117 | Building materials, hand-kept book, 7 xlsx files | 35 | monthly revenue; month-to-date vs the same days last month (6); last 30 days; delivery trips in a month (9); stock in whole and loose units (4); stock (2); average purchase price (3); purchase cost in a month; top supplier by purchase cost; effect of a price rise over 7/14/30 days (4); products with no sales in 7 days (3) | **35/35** |
| biz_125 | Restaurant, one flat CSV with a service fee | 9 | revenue per month and quarter; orders per quarter; best-selling dish; plates of one dish; price on day D; best day | **9/9** |

### 2.1 Rules confirmed by the answers

- **Revenue** is the sum of line amounts (after line discounts) of orders that are not cancelled and not returned, dated by the order date.
  Orders in delivery count. In `biz_108`, an order's "total goods value" equals the sum of its lines exactly.
- **Average order value** = revenue / number of valid orders, rounded to the dong, half rounded up.
- **Cancellation rate** = cancelled orders / **all** orders placed in the period (including returned and in-delivery orders), 2 decimals.
- **Growth %** = (period / reference period − 1) × 100, negative for a fall. "Same period last year" is the same month a year earlier.
- **Morning shift** is 06:00–13:59 and **afternoon shift** 14:00–21:59, by order creation time. "Afternoon vs morning" uses the morning as the base.
- **"Last week"** is the whole previous week, Monday to Sunday. If today is Monday 2026-05-18, last week is 2026-05-11 to 2026-05-17.
- **Best seller** is by quantity converted to the base unit, without cancelled and returned orders.
- **Customers** are identified by customer code; walk-in customers are not counted.
- **Average purchase price** = Σ(quantity × unit price) / Σ quantity, in the purchase unit asked for (e.g. "carton"), without cancelled
  purchase slips, rounded to the dong.
- **Price on day D** = the price of one base unit, from the sales lines of day D.
- **"How many size-M cups, over all drinks"** = the converted quantity of products whose base unit is "cup" and whose name contains "(M)".
- **Debt:**
  - Orders that count towards debt: not cancelled, not COD.
  - Debt of an order = order total − payments dated up to the end of day X; the order is in debt when this is > 0.
  - Customers in debt are counted by customer code.
  - **Debt repaid in a period** = payments on debt orders (not cancelled) made **after the purchase day** and inside the period.
  - Computed this way, the answers match to the dong (e.g. 2,711,832).
  - **Debt age** = days from the order date to the question date. The buckets are 0–7, 8–15 and over 15 days; "older than 15 days" means age > 15.
  - A shop with only a due-date book and no record of payments (`biz_117`): "top 3 customers still in debt" is `unanswerable`.
- **Stock:**
  - Stock at the last date of the data comes from the stock file. In sqlite, it is `TonCuoi` (closing stock) of the item's last stock-card
    row up to the question time.
  - **Stock value** = stock × the cost of one base unit from the catalogue; only items in stock count.
  - **Whole and loose stock** = `[stock // factor, stock % factor]`, e.g. `[19, 2]` is 19 trucks of 4 m³ and 2 m³.
- **Purchased minus sold:** purchases by the date of the purchase slip (the stock card gives the same result); sales are the quantities of
  orders that count as revenue; both in the same unit.
- **Gross profit** of a line = line amount − quantity × the cost written on the sales line (per sales unit).
- **Pharmacy** (rulebook §6):
  - Prescription drugs are taken from the flag in the drug catalogue.
  - **Revenue by active ingredient** counts only drugs whose ingredient is written **exactly** so. A combination of ingredients is a separate kind.
  - **Batch closest to expiry:** among batches still in stock and not yet expired, the one with the earliest expiry date. Stock left in a
    batch = purchased − sold + returned by customers.
  - **Cost tied up in a batch that expires soon** = stock left × that batch's own purchase price, in base units.
  - **List of products expiring soon** is ordered by each product's earliest expiry date.
- **Tet of year Y** runs from the 23rd of the last lunar month to the end of the 10th day of the first lunar month, looked up in
  `calendar.csv`: Tet 2025 is 2025-01-22 to 2025-02-07, Tet 2026 is 2026-02-10 to 2026-02-26.
- **Effect of a price rise:** compare quantities (base unit) in the N days from day D (D included) with the N days just before D,
  without cancelled and returned orders.
- **Month to date vs the same period last month:** the reference period is day 1 to the same day number of last month. "Last N days" includes today.
- **Products with no sales in the last N days:** products that sold (in a valid order) before the period but are in no valid order inside it.
- **Delivery trips in a month:** count distinct (order id, trip number) pairs whose delivery date falls in the month.
- **Air-conditioned room service fee:** counts as revenue, but is not ranked as a dish.
- **A date without a year** ("7/4" in a sheet named "Tháng 04-2025") takes the sheet's year (§8).

### 2.2 Lessons from recomputing

1. **Merge the different spellings of a product name.** On the first run, the top 5 of March 2026 at `biz_108` had its first two places
   swapped: "Snack Oishi tôm cay 40g" also appeared as "Snack Oishi tom cay 40g" and "Snack Oishi Tôm Cay 40g". Merged, it sold 792 packs,
   ahead of Mì Hảo Hảo (727 packs), as in the answer. Group by product code when there is one, otherwise by a normalised name (no accents,
   lower case, single spaces).
2. **Customer names in the answers have the phone number removed.** The files sometimes write a customer as "name + phone number" or
   "name (phone number)"; the answer gives the name alone and lists the original spelling as an `alias`. The scoring accepts both, but
   returning the name without the number is safer.
3. **Get the period right before computing.** One period error ("last week" off by one week) turned the afternoon-vs-morning answer into
   15.86 instead of −5.36. Wrong periods were the biggest source of errors.
4. **Software exports are dirty too:**
   - Money in xlsx stored as text.
   - Quantities written with a unit ("2 ly", "1 phần").
   - Several date formats in one column: "1 thg 1 2025", Excel serial `45829`, `dd/mm/yyyy`.
   - Tables that must be joined by codes (`Số KH` to `ma_kh`, `ID SP` to `SKU`).
5. **Reading xlsx is slow.** Reading all 30 shops with `openpyxl` took over 10 minutes. Convert each shop once (Parquet or SQLite) and reuse
   it; on the test set this time also counts against the 6-hour budget.

## 3. How the question generator works

### 3.1 Intents by shop size
Intents were classified with regular expressions, so the counts are off by about ±5–10%.

- **The 7 simple shops get only a narrow set of intents:**

  | Intent | Questions |
  |---|---|
  | Total revenue | 112 |
  | Revenue of a product | 40 |
  | Quantity sold | 31 |
  | Best day | 29 |
  | Number of orders | 28 |
  | Top sellers | 14 |
  | Products with no sales | 13 |
  | Price on day D | 9 |

  These shops have **no** questions on cancellation rate, growth, average order value, shares or customers, even though their data has a status column.
- **Common intents**, in almost every full shop:

  | Intent | Questions | Shops | Per shop |
  |---|---|---|---|
  | Total revenue | 494 | 30 | 7–27 |
  | Number of orders | 267 | 27 | 4–16 |
  | Revenue of a product / group | 255 | 30 | 4–24 |
  | Growth % | 202 | 23 | 4–17 |
  | Average order value | 164 | 23 | 4–13 |
  | Cancellation rate | 140 | 22 | 1–10 |

- **Rare intents**, only in shops with the matching kind of data:

  | Intent | Questions | Shops | Per shop |
  |---|---|---|---|
  | Effect of a price rise | 70 | 12 | 2–9 |
  | Average purchase price | 62 | 14 | 1–10 |
  | Stock | 53 | 17 | 1–9 |
  | New debt / repayments | 50 | 8 | 2–12 |
  | Gross / net profit | 46 | 12 | 1–12 |
  | Purchases / suppliers | 42 | 10 | 1–7 |
  | Total debt | 31 | 7 | 1–9 |
  | Batches / expiry | 22 | 9 | 1–6 |
  | Top debtors | 21 | 9 | 1–5 |
  | **Delivery trips** | 16 | **2** | 7–9 |
  | Staff | 15 | 5 | 1–7 |
  | **Debt age** | 8 | **3** | 1–4 |

### 3.2 Time parameters
- **The month asked about, relative to the first month of data:**

  | Position | Questions | Of which `unanswerable` |
  |---|---|---|
  | Before the data starts | 22 | 14 |
  | The first month | 134 | 3 |
  | The second month | 122 | 2 |
  | The third month or later | 1,666 | 18 |

  - The generator **deliberately asks about months before the data starts**. Most of the 8 "before the data" questions that are not
    `unanswerable` come from the regex reading "Q4/2025" as "month 4/2025".
  - Questions about the first month can be answered, except growth questions (there is no previous month to compare with).
  - The 18 `unanswerable` answers in the last group come from shops that lack a kind of data.
- **`as_of_date`:** 2,372 questions use the last date of the data. The other 628 are spread evenly over the data period, about 24–85
  questions per 10% of the period.
- **Intents of the questions whose `as_of_date` is earlier than the last date:**

  | Intent | Questions |
  |---|---|
  | Total revenue | 212 |
  | Number of orders | 138 |
  | Growth % | 57 |
  | Average order value | 38 |
  | Revenue of a product | 34 |
  | Products with no sales | 25 |
  | Total debt | 25 |
  | Top sellers | 23 |
  | Quantity | 21 |
  | Payment method / channel / shift | 14 |
  | Top customers | 12 |
  | Top debtors | 9 |

  **No stock question in the training set has an `as_of_date` earlier than the last date.**

## 4. Which rules change the answer

Measured on `biz_108` over 17 months: compute revenue and the other measures for each month the right way and in "naive" ways, then count
the months that differ.

| Naive method | Months that differ | Size of the error |
|---|---|---|
| Count returned orders as revenue | 17/17 | ~1.85% of revenue |
| Count cancelled orders as revenue | 17/17 | ~3.34% |
| Count every order | 17/17 | ~5.19% |
| Subtract the order-level discount ("total after discount") | **17/17** | **only ~0.06%** |
| Leave out orders in delivery | 1/17 | orders in delivery appear only in the last 3 days of data |
| Cancellation rate over valid orders (or valid + cancelled) instead of all orders | 17/17 | — |
| Average order value truncated instead of rounded half up | 8/17 | — |
| Average order value with `round()` (banker's rounding) instead of half up | 0/17 | no difference on this data, but half up is still the right rule |
| Top 5 sellers by unconverted quantity | 17/17 | — |
| Top 5 sellers by money | 17/17 | — |
| Top 1 grouped by raw name (spellings not merged) | 3/17 | — |

Numbers and percentages must match exactly, so **no rule is "small" enough to skip**: an error of 0.06% is still a wrong answer.

At `biz_125`, leaving the "service fee" line out of revenue makes November 2025 off by 5.95 million (the right value is 688,156,000).

## 5. Data traps found while recomputing

### 5.1 Duplicate rows from a faulty export
Rulebook §8 says: two rows of **the same order** that are identical in every cell are an export error and count once. Identical rows of two
different orders are two sales. In a table not kept by order, identical rows in the same file both count.

| Shop | File / table | Duplicate rows | Total rows |
|---|---|---|---|
| biz_117 | `SoBanHang.xlsx` | 473 | 33,805 |
| biz_123 | `chi_tiet_don` (sqlite) | 1,208 | 64,149 |
| biz_127 | `chi_tiet_don.csv` | 2,899 | 131,192 |
| biz_106 | `DanhSachHoaDonChiTiet_1/2.xlsx` | ~2,496 + 734 (raw count, not confirmed) | ~129k |

- **Impact:** without removing duplicates, `biz_117` revenue is about 1.4% too high and 11 of its 35 questions are wrong; `biz_123` revenue
  for December 2025 is wrong (212.05 million instead of 206.23 million), and so are the Tet, prescription and active-ingredient questions.
- **Fill the order id down before looking for duplicates.** In books that write the order details only on the first row, counting on the
  raw rows flags valid rows: `biz_103` seems to have 11,728 of 45,582 rows duplicated, but most are different orders buying the same item.
- **A table with no order id keeps its duplicate rows** (e.g. the book of `biz_107`).
- The other xlsx shops were **not fully checked**.

### 5.2 Rulebook §6–§10 hold many important rules
- **§6 By industry:**
  - Coffee: sizes M/L are read from the `(M)`/`(L)` suffix of the name, case-insensitive.
  - Pharmacy: prescription drugs, products expiring in the next N days, revenue by active ingredient, batch closest to expiry.
  - Building materials: deliveries in several trips.
- **§7 Cannot be answered:**
  - No data is not the same as zero.
  - A period entirely outside the data, or information the shop does not record, gives `unanswerable`.
  - **A period only partly inside the data is computed on the part that has data.**
  - Do not infer information from another column unless the rulebook says how.
- **§8 How files are written:**
  - Different names for the same thing are one thing; when the file has codes, go by the code.
  - Blank cells in the later rows of a group take the value of the group's first row.
  - Every order has exactly one of 4 statuses.
  - The duplicate-row rule (§5.1 above).
  - A date without a year takes the sheet's year.
- **§9 Answers:**
  - Each type has exactly one format.
  - Rounding: money to the dong; percentages and other averages to 2 decimals.
  - List order: a "list" with a measure is sorted by the measure descending, then by code; a list by expiry puts the earliest first;
    without a measure, by code ascending; ties by code.
  - Table: the first column is the object's name, the others follow the order in the question.
- **§10 Terms:** a unit with no conversion row is a base unit, factor 1.

### 5.3 Other mistakes made while recomputing

| Mistake | Shop | Effect | Right way |
|---|---|---|---|
| Product spellings not merged | biz_108 | Top 5 with the first two swapped | Group by code, or by normalised name |
| Wrong "last week" | biz_108 | 15.86 instead of −5.36 | The whole previous week, Monday to Sunday |
| Products expiring soon listed by name | biz_123 | Wrong list order | Sort by earliest expiry date |
| Dates in `phieu_nhap` (purchase slips) partly unparsed | biz_123 | "Purchased minus sold" gave −326 instead of 10 | Parse every format: `dd/mm/yyyy`, Excel serial, "1 thg 1 2025" |
| Active ingredient matched by "contains" | biz_123 | 6.40 million instead of 1.24 million | Count only drugs whose ingredient is written exactly so |
| Guessing the accents of an unaccented dish name | biz_125 | "Tom nuong moi" guessed as "muối" | Match against the catalogue: it is "Tôm nướng **mọi**" |
| Duplicates not removed | biz_117, biz_123 | Every revenue and quantity question wrong | §5.1 |

**Several date formats in one column:**
- `biz_117` `Ngày lập`: "1/1", "7/4" (no year), "4 thg 4 2025", Excel serial.
- `biz_123` `NgayLap`: `dd/mm/yyyy` (16,758 rows), Excel serial (8,437 rows), "dd thg m yyyy" (8,435 rows).

**Money and quantity formats:**
- `biz_117`: money as "1tr440", "720.000đ", "16,56tr", "1,84tr", "247k"; quantities as "2 thùng", "1 cây".
- `biz_111`: quantities as "1 ly", "2 ly", "1 phần".

**The sqlite stock card is the most reliable source for purchases and for stock at a point in time.** Purchases of Salonpas in
January 2026 taken from the stock card (480 packs) match the answer.

## 6. Conclusions

- **The training answers are deterministic.** With the data loaded and cleaned correctly and the rulebook applied correctly, common intents
  can reach close to 100%. The real difficulties are:
  - Understanding the question: wording, time periods, proper names.
  - Handling new shops and industries, including thin READMEs.
  - Deciding when to answer `unanswerable` and when to abstain.
- **The training set is a reliable test bed for each component:** loader, time parser, name normalisation, rulebook functions. Every
  mismatch can be traced to one specific bug.
- **Two reliable signals of `unanswerable`:**
  1. The shop lacks the kind of data the question needs.
  2. The period asked about (or the reference period) is before the data starts.
- **Priorities for the loader**, from §5:
  1. Drop report-title rows, total rows, note rows and repeated headers.
  2. Fill the order details down, then drop duplicate rows within an order (keep them if the table is not kept by order).
  3. Parse every date format, including taking the year from the sheet name.
  4. Parse money and quantities.
  5. Merge the different spellings of product and customer names.
- **The rulebook is the specification**, so the model should see it in full. Sections §6–§10 hold many rules that common sense gets wrong:
  active ingredient written exactly so, batch cost at the batch's own purchase price, list order, periods only partly inside the data.
- The checking solvers were one-off scripts and are not part of this repo.
