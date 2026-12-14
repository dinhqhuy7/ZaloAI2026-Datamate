# Analysis of `calendar.csv`

Written on 2026-10-28, before the system was built. It covers the training set's `calendar.csv` and the training questions that use it. The
time rules, including the Tet rule, are in [rulebook_analysis.md](rulebook_analysis.md) §2; the answers checked against the rulebook are in
[train_analysis.md](train_analysis.md).

**Summary.** The calendar is accurate. There are two easy traps: the `weekday` column is off by one from the way Vietnamese names the days
of the week, and the Tet window is very sensitive to a date being off by one.

## 1. Structure

- **1,461 rows, one per solar day**, continuous from 2024-01-01 to 2027-12-31, with no missing or repeated day. The calendar covers the whole
  data period of the shops (2025–2026) and every `as_of_date`.
- The rulebook says "look up the lunar calendar in the `calendar.csv` in the same folder", so always read the file that comes with the
  question set being run.

| Column | Meaning | Values |
|---|---|---|
| `date` | solar date | `YYYY-MM-DD` |
| `weekday` | day of the week | 1–7, **1 = Monday, 7 = Sunday** (ISO) |
| `lunar_day` | lunar day | 1–30 |
| `lunar_month` | lunar month | 1–12 |
| `lunar_year` | lunar year | **changes on the first day of Tet**, not on 1 January |
| `lunar_leap` | leap month | `true` / `false` |
| `holiday` | holiday name | empty on most days |

### 1.1 Trap: the `weekday` column is off by one from Vietnamese

In Vietnamese, the days from Monday to Saturday are numbered "thứ 2" to "thứ 7" (also written as words, "thứ Hai" to "thứ Bảy"), and Sunday
is "Chủ nhật".

| `weekday` | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
|---|---|---|---|---|---|---|---|
| Day | **Thứ 2** (Mon) | Thứ 3 (Tue) | Thứ 4 (Wed) | Thứ 5 (Thu) | Thứ 6 (Fri) | **Thứ 7** (Sat) | **Chủ nhật** (Sun) |

"Thứ X" in Vietnamese is `weekday = X − 1`. Matching "thứ 3" directly with `weekday=3` gives Wednesday instead of Tuesday. No training
question asks about a day of the week, so this mapping cannot be checked against training answers.

## 2. Accuracy of the lunar dates

Checked against known dates, all correct:

| Date | Solar date in the file |
|---|---|
| First day of Tet, year of Giáp Thìn 2024 | 2024-02-10 |
| First day of Tet, year of Ất Tỵ 2025 | 2025-01-29 |
| First day of Tet, year of Bính Ngọ 2026 | 2026-02-17 |
| First day of Tet, year of Đinh Mùi 2027 | 2027-02-06 |
| Leap 6th month of Ất Tỵ 2025 | 2025-07-25 → 2025-08-22 (29 days, `lunar_leap=true`) |
| Mid-Autumn 2025 (15th day of the 8th lunar month) | 2025-10-06 |
| Hung Kings' Commemoration 2025 (10th day of the 3rd lunar month) | 2025-04-07 |

- In 2024–2027 there is only one leap month (the 6th month of 2025). When looking up a lunar date, also filter on `lunar_leap=false`, so as
  not to return a day of the leap month.
- **Length of the last lunar month:** 30 days in 2023; 29 days in 2024, 2025 and 2026. So the Tet windows are not the same length every year (§4).

## 3. The `holiday` column

| Holiday | Date recorded in the file | 2024 | 2025 | 2026 | 2027 |
|---|---|---|---|---|---|
| New Year's Day | 01/01 | 01-01 | 01-01 | 01-01 | 01-01 |
| Tet | **only days 1–3** | 02-10 → 02-12 | 01-29 → 01-31 | 02-17 → 02-19 | 02-06 → 02-08 |
| Hung Kings' Commemoration | 10th day of the 3rd lunar month | 04-18 | 04-07 | 04-26 | 04-16 |
| 30/4 (Reunification Day) | 30/04 | ✓ | ✓ | ✓ | ✓ |
| 1/5 (Labour Day) | 01/05 | ✓ | ✓ | ✓ | ✓ |
| 2/9 (National Day) | 02/09 | ✓ | ✓ | ✓ | ✓ |
| Mid-Autumn | 15th day of the 8th lunar month | 09-17 | 10-06 | 09-25 | 09-15 |

- **Only the main day of each holiday is recorded.** There are no substitute days off, the Tet holiday is not recorded in full, and there are
  no "paydays" (which the organiser's task description mentions as a seasonal factor).
- **The rulebook defines a window only for Tet.** If a question asks about "the Mid-Autumn season" or "the 30/4 holiday" and the rulebook of
  that question set does not define a window, the question is ambiguous: abstain, or count only the exact day in the `holiday` column.

## 4. The Tet window (rulebook §2)

> Tet of year Y, the Tet season: from the solar date of the **23rd of the last lunar month** (lunar year Y − 1) to the **end** of the solar
> date of the **10th day of the first lunar month** (lunar year Y). **Compared with before Tet** = the same number of days just before the
> 23rd of the last lunar month.

| Tet | Tet window | Days | Before Tet | First day of Tet |
|---|---|---|---|---|
| 2024 | 2024-02-02 → 2024-02-19 | **18** (the last lunar month of 2023 has 30 days) | 2024-01-15 → 2024-02-01 | 2024-02-10 |
| 2025 | 2025-01-22 → 2025-02-07 | 17 | 2025-01-05 → 2025-01-21 | 2025-01-29 |
| 2026 | 2026-02-10 → 2026-02-26 | 17 | 2026-01-24 → 2026-02-09 | 2026-02-17 |
| 2027 | 2027-01-30 → 2027-02-15 | 17 | 2027-01-13 → 2027-01-29 | 2027-02-06 |

How to look it up: find the row with `lunar_year = Y−1`, `lunar_month = 12`, `lunar_day = 23`, `lunar_leap = false`, and the row with
`lunar_year = Y`, `lunar_month = 1`, `lunar_day = 10`, `lunar_leap = false`.

### 4.1 Checks

| Shop | Question | Our result | Answer |
|---|---|---|---|
| biz_106 | During Tet 2026, was revenue higher or lower than in the 17 days before Tet, and by what %? | Tet 93,720,000 / before Tet 161,198,000 → **−41.86** | −41.86 ✓ |
| biz_123 | By what % did revenue during Tet this year change compared with Tet last year? | **−14.45** | −14.45 ✓ |
| biz_123 | During Tet 2026, which product sold best? | Berberin 100mg Mekophar, bottle of 100 tablets | ✓ |

**Wrong readings give very different numbers** (`biz_106`, same question):

| Reading | Result |
|---|---|
| Correct: 23rd of the last lunar month → end of the 10th day, vs the 17 days just before | **−41.86** |
| Off by one day (11/02–27/02 vs 25/01–10/02) | −39.04 |
| Tet from the 1st to the 10th day, vs the 10 days before | −9.31 |

Questions often say "17 days before Tet" themselves, so this number can be used to cross-check the length of the computed window.

In `biz_106`, Tet was computed on data with duplicate rows within an order removed (129,416 → 126,186 rows), and with cancelled / returned
orders found through the shop's different status spellings ("hủy đơn", "Đã hủy", "trả lại", "Hoàn trả").

## 5. Questions that use the calendar

| | Training questions |
|---|---|
| Tet (vs before Tet, vs last Tet, Tet revenue, best seller during Tet) | 5 |
| Day of the week ("on average each <weekday>") | 0 |
| Mid-Autumn, 30/4, 1/5, 2/9, Hung Kings' Commemoration, New Year's Day | 0 |

The 5 Tet questions:
- `biz_106`: Tet 2026 vs the 17 days before Tet → −41.86
- `biz_123`: best seller during Tet 2026; Tet this year vs Tet last year → −14.45
- `biz_124`: Tet this year vs Tet last year → 23.02
- `biz_109`: Tet this year vs Tet last year → −26.22

**Every Tet question asks about Tet 2026**, or Tet 2026 vs Tet 2025. The `as_of_date` of these questions is always after Tet 2026.

## 6. How far the shop data covers the holiday windows

Using each shop's real start date and the last date in its README (see [train_analysis.md](train_analysis.md) §1.2), over the 30 training shops:

| Window | Full / partial / none |
|---|---|
| Before Tet 2025 (05/01–21/01) | 14 / 0 / 16 |
| **Tet 2025** (22/01–07/02) | 14 / **6** / 10 |
| 30/4–1/5/2025 | 27 / 2 / 1 |
| 2/9/2025 | 30 / 0 / 0 |
| Mid-Autumn 2025 (06/10) | 30 / 0 / 0 |
| Before Tet 2026 (24/01–09/02) | 30 / 0 / 0 |
| Tet 2026 (10/02–26/02) | 30 / 0 / 0 |
| 30/4–1/5/2026 | 30 / 0 / 0 |
| 2/9/2026 | 5 / 0 / 25 |

- **Shops that cover only part of Tet 2025** (all with data from 2025-02-01): `biz_105`, `biz_106`, `biz_113`, `biz_115`, `biz_118`, `biz_130`.
- **Shops that cover only part of 30/4–1/5/2025** (data from 2025-05-01): `biz_110`, `biz_116`.
- **The question generator asks about Tet only when the data covers it fully.** Every shop fully covers Tet 2026. "Compared with last Tet"
  appears only at shops with data from 2025-01-01 (`biz_109`, `biz_123`, `biz_124`).
- If a question asks about "last Tet" at a shop that covers only part of Tet 2025, §7 of the rulebook ("a period only partly inside the data
  is computed on the part that has data") gives a number that is hard to trust. No training question checks this case, so it is better to
  **abstain**.

## 7. What this means for the system

1. **A `tet_window(Y)` function** that looks up the `calendar.csv` of the question set being run: from the 23rd of the last lunar month
   (lunar year Y−1, `lunar_leap=false`) to the end of the 10th day of the first lunar month (lunar year Y). Together with a `pre_tet_window(Y)`
   function with the same number of days, just before it. Do not compute lunar dates with an outside library.
2. **Weekday mapping:** "thứ 2 … thứ 7, Chủ nhật" (and "thứ Hai … thứ Bảy") map to `weekday` 1…7. This off-by-one needs its own tests.
3. **"Tet this year / last year"** goes by the lunar year of `as_of_date`. If `as_of_date` is before this year's Tet window, records after
   today count as not yet happened. The training set has no such case, so be careful if one comes up.
4. **A coverage gate:** before computing a holiday window (especially last Tet and "before Tet"), check that the data covers it fully. If it
   covers only part of it, abstain; if it does not cover it at all, answer `unanswerable` (rulebook §7).
5. **Holidays with no window defined** (Mid-Autumn, 30/4, 1/5, 2/9, Hung Kings' Commemoration, New Year's Day): answer only if the rulebook
   of the question set has a rule for them; otherwise abstain.
