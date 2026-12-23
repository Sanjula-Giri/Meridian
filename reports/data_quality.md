# Data Quality Profile: Regional Sales Performance

> **SYNTHETIC DATA.** This report profiles a synthetic export made by `src/generate_sample.py`. Every row has `data_source = SYNTHETIC`. It is not real company data.

| Item | Value |
| --- | --- |
| Raw file | `data/raw/synthetic_sales_raw.csv` |
| Raw rows | 20,250 |
| Raw columns | 20 |
| Data label | SYNTHETIC |
| `data_source` column values | SYNTHETIC |
| Currency | USD ($) — assumed |
| Fiscal year start | 01-01 (month-day) — assumed |
| Exact duplicate copies removed from profile counts | 250 |
| Rows in duplicate groups | 500 |
| Rows after exact duplicate removal | 20,000 |
| SHA-256 of raw file | `5e93043287c12b20b0794685c6027c67193999139b7ba458ff66887de2ca3d76` |
| Profile generated at | 2026-12-23 13:00 UTC |
| Synthetic metadata seed | 42 |
| Synthetic period | 2023-01-01 to 2025-12-31 |
| Synthetic file generated at | 2026-12-23T12:58:46+00:00 |

## 1. Field coverage and types

Scope: the field table uses the **20,000** rows after exact duplicate removal, unless stated otherwise. The raw file has 20,250 rows. Expected fields come from `config.yaml`; source columns are mapped there.

| Field | Source column | Inferred raw type | Non-null | Null | Null % | Unique | Example values |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `order_id` | `order_id` | str | 20,000 | 0 | 0.00% | 9,752 | ORD-2023-04736, ORD-2023-00347, ORD-2023-00371 |
| `order_date` | `order_date` | str | 19,975 | 25 | 0.12% | 1,096 | 2023-12-27, 2023-06-08, 2023-03-09 |
| `ship_date` | `ship_date` | str | 19,950 | 50 | 0.25% | 1,106 | 2023-12-31, 2023-06-10, 2023-03-14 |
| `region` | `region` | str | 19,920 | 80 | 0.40% | 20 | Northeast, Midwest, West |
| `state` | `state` | str | 20,000 | 0 | 0.00% | 24 | Connecticut, Massachusetts, Minnesota |
| `city` | `city` | str | 20,000 | 0 | 0.00% | 30 | Hartford, Boston, Minneapolis |
| `customer_id` | `customer_id` | str | 20,000 | 0 | 0.00% | 496 | CUST-0344, CUST-0471, CUST-0203 |
| `segment` | `segment` | str | 20,000 | 0 | 0.00% | 4 | Consumer, Small Business, Corporate |
| `product_id` | `product_id` | str | 20,000 | 0 | 0.00% | 34 | EL-107, AC-505, FN-202 |
| `category` | `category` | str | 20,000 | 0 | 0.00% | 5 | Electronics, Accessories, Furniture |
| `sub_category` | `sub_category` | str | 20,000 | 0 | 0.00% | 17 | Mobile, Tech Accessories, Seating |
| `sales_rep` | `sales_rep` | str | 20,000 | 0 | 0.00% | 13 | REP-007, REP-006, REP-005 |
| `quantity` | `quantity` | int64 | 20,000 | 0 | 0.00% | 11 | 1, 3, 2 |
| `unit_price` | `unit_price` | float64 | 20,000 | 0 | 0.00% | 32 | 49.0, 19.0, 149.0 |
| `discount` | `discount` | float64 | 19,970 | 30 | 0.15% | 2,287 | 0.1816, 0.02, 0.0 |
| `cost` | `cost` | float64 | 19,985 | 15 | 0.07% | 218 | 29.0, 8.2, 96.0 |
| `sales` | `sales` | float64 | 19,960 | 40 | 0.20% | 11,447 | 40.1, 18.62, 149.0 |
| `profit` | `profit` | float64 | 20,000 | 0 | 0.00% | 8,374 | 11.1, 10.42, 53.0 |
| `product_name` (optional) | `product_name` | str | 20,000 | 0 | 0.00% | 34 | Portable Power Bank, Phone Case, Guest Chair |
| `data_source` (optional) | `data_source` | str | 20,000 | 0 | 0.00% | 1 | SYNTHETIC |

### Missing or ambiguous fields

- **Required fields missing: none.** All 18 expected fields are present and mapped.
- **Extra descriptive fields present:** `product_name`, `data_source`. They are not part of the 18 expected fields (Q9).
- **Unmapped raw columns:** none. Every raw column appears in `column_mapping`.
- **`quantity`:** 60 negative values. Assumption: possible returns; keep and flag, do not delete without approval (Q5).
- **`cost`:** 15 missing values. Assumption: `cost` is total line cost and `profit = sales - cost`; confirm both the definition and the missing-value treatment (Q6, Q8).
- **`discount`:** 30 missing, 0 outside 0 to 1. Assumption: discount is a decimal fraction, not a percent (Q7, Q8).
- **`order_date`:** 25 missing and 20 invalid using format `YYYY-MM-DD`. Missing or invalid order dates are quarantine candidates under the plan.
- **`ship_date`:** 50 missing and 15 invalid. The plan has no explicit rule for these; propose flagging or imputing in Phase 2 (Q8).
- **`region`:** 80 missing, 0 unmapped spellings after variant lookup. Missing regions are quarantine candidates; variants map through `region_variants` in `config.yaml` (Q3).
- **`sales`:** 75 rows have a recorded value that differs from `quantity * unit_price * (1 - discount)` by more than $0.01. Phase 2 must correct, flag, or quarantine them; ask before changing values (Q12).

## 2. Missing values summary

| Field | Missing rows | Share of rows |
| --- | --- | --- |
| `order_date` | 25 | 0.12% |
| `ship_date` | 50 | 0.25% |
| `region` | 80 | 0.40% |
| `discount` | 30 | 0.15% |
| `cost` | 15 | 0.07% |
| `sales` | 40 | 0.20% |

- Total missing cells: **240** across **240** rows (1.20% of the 20,000 deduplicated rows).
- Quarantine fields named in the plan: `order_date`, `region`, and `sales`. Complete rows missing at least one of these: **145** (missing-value rows only; invalid order dates are counted in section 5).

## 3. Duplicates and repeated keys

| Check | Rows | Note |
| --- | --- | --- |
| Raw file | 20,250 | Before any removal |
| Exact duplicate copies | 250 | Exact copies of an earlier row, all columns equal |
| Rows in exact duplicate groups | 500 | First copy plus all copies |
| Rows after exact duplicate removal | 20,000 | Basis for sections 1, 2, 4, 5, 6 and 7 |
| Exact duplicates remaining after removal | 0 | Must be zero |

- Distinct `order_id` values after dedupe: **9,752** (average 2.05 lines per order). Repeated `order_id` alone is normal for multi-line orders.
- Repeated `order_id` + `product_id` pairs (after exact dedupe): **60** pairs covering **120** lines; **60** pairs have line values that differ.
- The plan says to **flag these pairs, not delete them**. They stay in the clean data unless you decide otherwise.

| order_id | product_id | Lines in pair | quantity | discount | sales |
| --- | --- | --- | --- | --- | --- |
| ORD-2023-01308 | EL-110 | 2 | 3 | 0.0000 | $177.00 |
| ORD-2023-01308 | EL-110 | 2 | 5 | 0.0500 | $280.25 |
| ORD-2023-01313 | EL-110 | 2 | 2 | 0.1205 | $103.78 |
| ORD-2023-01313 | EL-110 | 2 | 3 | 0.1705 | $146.82 |
| ORD-2023-01608 | EL-107 | 2 | 4 | 0.0473 | $186.73 |
| ORD-2023-01608 | EL-107 | 2 | 5 | 0.0973 | $221.16 |
| ORD-2023-03130 | FN-207 | 2 | 1 | 0.1145 | $229.34 |
| ORD-2023-03130 | FN-207 | 2 | 2 | 0.1645 | $432.79 |
| ORD-2023-03265 | OS-305 | 2 | 1 | 0.0000 | $14.00 |
| ORD-2023-03265 | OS-305 | 2 | 3 | 0.0500 | $39.90 |

First five repeated pairs, with each line shown. All differences are visible in the line values.

## 4. Numeric ranges

Values are parsed from the raw text with coercion. Invalid text counts non-blank values that are not numeric. All counts use the 20,000 deduplicated rows.

| Field | Valid | Invalid text | Missing | Min | Median | Mean | Max | Negative |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `quantity` | 20,000 | 0 | 0 | -3.00 | 2.00 | 2.14 | 10.00 | 60 |
| `unit_price` | 20,000 | 0 | 0 | 9.50 | 64.00 | 154.96 | 899.00 | 0 |
| `discount` | 19,970 | 0 | 30 | 0.0000 | 0.0627 | 0.0711 | 0.2820 | 0 |
| `cost` | 19,985 | 0 | 15 | -1,228.00 | 77.50 | 179.11 | 2,700.00 | 60 |
| `sales` | 19,960 | 0 | 40 | -1,533.51 | 123.63 | 247.16 | 3,596.00 | 60 |
| `profit` | 20,000 | 0 | 0 | -432.89 | 41.59 | 67.96 | 1,140.00 | 67 |

- **Negative values:** quantity 60, unit_price 0, discount 0, cost 60, sales 60, profit 67.
- Negative quantity lines are **possible returns**. The plan says to ask before removing them (Q5). They also make sales, cost, and usually profit negative for those rows.
- Discount values outside 0 to 1: **0**. Discount range: 0.0000 to 0.2820 (assumed fraction; Q7).
- Invalid numeric text: none in any numeric field.

## 5. Date quality

| Field | Valid | Missing | Invalid | Earliest | Latest |
| --- | --- | --- | --- | --- | --- |
| `order_date` | 19,955 | 25 | 20 | 2023-01-01 | 2025-12-31 |
| `ship_date` | 19,935 | 50 | 15 | 2023-01-02 | 2026-01-06 |

- Date format used for validation: `%Y-%m-%d` (ISO year-month-day).
- Invalid `order_date` examples: `2023-13-01`, `2024-02-30`, `2025-00-10`, `31/12/2024`, `not-a-date`.
- Invalid `ship_date` examples: `2023-11-31`, `2024-00-15`, `2024-02-30`, `2025-13-05`, `unknown`.
- Rows where `ship_date` is before `order_date`: **0**. Lead time range on valid pairs: 1 to 6 days.
- Order dates span 2023-01-01 to 2025-12-31. Ship dates can fall after the last order date; the date dimension must cover both ranges.

## 6. Category values

### Region spellings and mapping

| Raw region value | Normalised key | Maps to | Status | Rows |
| --- | --- | --- | --- | --- |
| West | `west` | West | canonical | 4,836 |
| WEST | `west` | West | variant | 44 |
| west | `west` | West | variant | 34 |
| " West " | `west` | West | variant | 32 |
| Midwest | `midwest` | Midwest | canonical | 4,091 |
| mid west | `midwest` | Midwest | variant | 42 |
| Mid-West | `midwest` | Midwest | variant | 30 |
| MIDWEST | `midwest` | Midwest | variant | 26 |
| Northeast | `northeast` | Northeast | canonical | 3,824 |
| north east | `northeast` | Northeast | variant | 33 |
| NORTH EAST | `northeast` | Northeast | variant | 29 |
| North East | `northeast` | Northeast | variant | 28 |
| Southeast | `southeast` | Southeast | canonical | 4,197 |
| south east | `southeast` | Southeast | variant | 35 |
| SOUTH EAST | `southeast` | Southeast | variant | 32 |
| South East | `southeast` | Southeast | variant | 31 |
| Southwest | `southwest` | Southwest | canonical | 2,522 |
| SOUTHWEST | `southwest` | Southwest | variant | 20 |
| South West | `southwest` | Southwest | variant | 18 |
| southwest | `southwest` | Southwest | variant | 16 |

- Blank region values: **80** (not shown in the table).
- Region rows by status: canonical **19,470**, variant **450**, unmapped **0**.

### Value counts for category fields

#### `segment` (4 distinct values)

| Value | Rows | Share |
| --- | --- | --- |
| Consumer | 8,896 | 44.5% |
| Corporate | 5,599 | 28.0% |
| Small Business | 4,006 | 20.0% |
| Government | 1,499 | 7.5% |

#### `category` (5 distinct values)

| Value | Rows | Share |
| --- | --- | --- |
| Electronics | 7,573 | 37.9% |
| Office Supplies | 3,821 | 19.1% |
| Furniture | 3,635 | 18.2% |
| Accessories | 2,611 | 13.1% |
| Apparel | 2,360 | 11.8% |

#### `sub_category` (17 distinct values)

| Value | Rows | Share |
| --- | --- | --- |
| Computing | 2,671 | 13.4% |
| Mobile | 2,530 | 12.7% |
| Tech Accessories | 1,559 | 7.8% |
| Filing | 1,444 | 7.2% |
| Audio | 1,334 | 6.7% |
| Paper | 1,328 | 6.6% |
| Seating | 1,322 | 6.6% |
| Bags | 1,052 | 5.3% |
| Writing | 1,049 | 5.2% |
| Smart Home | 1,038 | 5.2% |
| Storage | 1,007 | 5.0% |
| Desks | 798 | 4.0% |
| Tops | 696 | 3.5% |
| Footwear | 631 | 3.2% |
| Outerwear | 591 | 3.0% |
| Tables | 508 | 2.5% |
| Headwear | 442 | 2.2% |

#### `sales_rep` (13 distinct values)

| Value | Rows | Share |
| --- | --- | --- |
| REP-004 | 2,196 | 11.0% |
| REP-005 | 2,009 | 10.0% |
| REP-001 | 1,754 | 8.8% |
| REP-002 | 1,615 | 8.1% |
| REP-003 | 1,600 | 8.0% |
| REP-009 | 1,493 | 7.5% |
| REP-011 | 1,443 | 7.2% |
| REP-010 | 1,379 | 6.9% |
| REP-008 | 1,345 | 6.7% |
| REP-007 | 1,313 | 6.6% |
| REP-012 | 1,302 | 6.5% |
| REP-013 | 1,279 | 6.4% |
| REP-006 | 1,272 | 6.4% |

#### `state` (24 distinct values)

| Value | Rows | Share |
| --- | --- | --- |
| California | 2,139 | 10.7% |
| Florida | 1,325 | 6.6% |
| Texas | 1,214 | 6.1% |
| Minnesota | 1,179 | 5.9% |
| Pennsylvania | 1,005 | 5.0% |
| Oregon | 985 | 4.9% |
| Michigan | 946 | 4.7% |
| North Carolina | 932 | 4.7% |
| Georgia | 841 | 4.2% |
| New York | 815 | 4.1% |
| Oklahoma | 766 | 3.8% |
| Connecticut | 760 | 3.8% |
| (other values) | 7,093 | 35.5% |

#### `city` (30 distinct values)

| Value | Rows | Share |
| --- | --- | --- |
| Minneapolis | 1,179 | 5.9% |
| Philadelphia | 1,005 | 5.0% |
| Portland | 985 | 4.9% |
| Detroit | 946 | 4.7% |
| Charlotte | 932 | 4.7% |
| San Diego | 869 | 4.3% |
| Atlanta | 841 | 4.2% |
| New York | 815 | 4.1% |
| Oklahoma City | 766 | 3.8% |
| Hartford | 760 | 3.8% |
| Los Angeles | 752 | 3.8% |
| Newark | 735 | 3.7% |
| (other values) | 9,415 | 47.1% |

### Identifier fields (cardinality only)

| Field | Distinct | Missing | Most common value | Rows for most common |
| --- | --- | --- | --- | --- |
| `order_id` | 9,752 | 0 | ORD-2024-01373 | 5 |
| `customer_id` | 496 | 0 | CUST-0403 | 310 |
| `product_id` | 34 | 0 | EL-110 | 1,439 |
| `product_name` | 34 | 0 | Wireless Keyboard and Mouse | 1,439 |

## 7. Business-rule checks

Checks use the 20,000 deduplicated rows, before any quarantine or correction. All arithmetic uses the saved values and a tolerance of $0.01.

### Sales verification

Rule checked: `sales = quantity × unit_price × (1 - discount)`, rounded to 2 decimals.

| Measure | Value |
| --- | --- |
| Rows checked | 19,930 |
| Matching rows (within tolerance) | 19,855 |
| Mismatching rows | 75 |
| Mismatch share of checked rows | 0.38% |
| Largest absolute difference | $106.25 |
| Rows not checkable | 70 |
| Why not checkable | discount missing: 30; sales missing: 40 |

Example mismatches (largest differences first):

| order_id | product_id | quantity | unit_price | discount | Recorded sales | Expected sales | Absolute difference |
| --- | --- | --- | --- | --- | --- | --- | --- |
| ORD-2025-06075 | EL-105 | 2 | 699.00 | 0.0500 | $1,434.35 | $1,328.10 | $106.25 |
| ORD-2023-05084 | EL-106 | 2 | 379.00 | 0.0000 | $818.64 | $758.00 | $60.64 |
| ORD-2024-00361 | EL-103 | 2 | 329.00 | 0.0000 | $605.36 | $658.00 | $52.64 |
| ORD-2023-05749 | FN-205 | 3 | 219.00 | 0.0300 | $688.27 | $637.29 | $50.98 |
| ORD-2023-04827 | EL-106 | 3 | 379.00 | 0.1467 | $921.69 | $970.20 | $48.51 |

These mismatches are reported, not corrected. Phase 2 needs your decision: correct to the formula, flag, or quarantine (Q12).

### Profit verification

Rule checked: `profit = sales - cost`, rounded to 2 decimals. `cost` is assumed to be total line cost (Q6).

| Measure | Value |
| --- | --- |
| Rows checked | 19,945 |
| Mismatching rows | 0 |
| Rows not checkable | 55 |
| Why not checkable | sales missing: 40; cost missing: 15 |

No profit mismatches were found within the tolerance on checkable rows.

### Recorded totals before cleaning corrections

| Metric | Value | Basis |
| --- | --- | --- |
| Total recorded sales | $4,933,241.65 | 19,960 rows have a sales value; includes negative return lines |
| Total recorded profit | $1,359,194.39 | 20,000 rows have a profit value; includes negative return lines |
| Total units (sum of quantity) | 42,833 | Includes negative return quantities |
| Rows with a missing sales value | 40 | Excluded from the sales total |

Totals are shown as recorded in the raw data. They are not yet cleaned or reconciled and must not be used as final KPIs.

## 8. Synthetic provenance and injected issues

| Item | Value |
| --- | --- |
| Label | SYNTHETIC |
| Warning | Synthetic data for demonstration and testing only. Not real sales data. |
| Generator | `src/generate_sample.py` |
| Seed | 42 |
| Period | 2023-01-01 to 2025-12-31 |
| Raw rows | 20,250 |
| Base order lines generated | 19,940 |
| Repeat-pair lines added | 60 |
| Clean lines before defects | 20,000 |
| Exact duplicate rows appended | 250 |
| Expected quarantined rows | 165 |
| Expected clean fact rows | 19,835 |

Planned injected issues (groups are disjoint before duplicates are appended):

| Issue key | Rows |
| --- | --- |
| missing_order_date | 25 |
| invalid_order_date | 20 |
| missing_region | 80 |
| missing_sales | 40 |
| missing_ship_date | 50 |
| invalid_ship_date | 15 |
| missing_discount | 30 |
| missing_cost | 15 |
| region_variant | 450 |
| negative_quantity_return | 60 |
| sales_mismatch | 75 |

Synthetic entities: products = 34, customers = 500, sales_reps = 13, regions = 5, cities = 30, states = 24.

The numbers in sections 1 to 7 are measured from the file. Section 8 records what the generator planned to inject.

## 9. Questions for approval

These questions are tracked in `docs/assumptions.md`. The current handling is an assumption, not an approved rule.

| ID | Topic | Question |
| --- | --- | --- |
| Q1 | Currency | Is USD the correct reporting currency? The build currently uses USD. |
| Q2 | Fiscal year | Does the fiscal year start on 1 January? Give the start month and day if it differs. |
| Q3 | Regions | Are the five regions (West, Midwest, Northeast, Southeast, Southwest) and the state-to-region map correct? |
| Q4 | Sales targets | Do real sales targets exist? If not, should Phase 4 omit FactTarget and Target Attainment, or use a clearly labelled synthetic target file? |
| Q5 | Negative quantities | Should negative quantities be kept as returns (they reduce sales and profit), or quarantined as errors? The generator created 60 negative-quantity lines for approval. |
| Q6 | Cost definition | Does the cost field mean total cost for the order line? The build defines profit = sales - cost. If cost is a unit cost, confirm the profit formula. |
| Q7 | Discount scale | Is discount a fraction from 0 to 1, or a percent from 0 to 100? The synthetic file uses a 0 to 1 fraction. |
| Q8 | Missing values outside quarantine rules | The plan quarantines rows with a missing order date, region, or sales. How should Phase 2 treat the other missing values (ship date, discount, cost)? Options are impute, flag, or quarantine. |
| Q9 | Extra columns | Are the extra descriptive fields product_name and data_source acceptable? data_source labels every row as SYNTHETIC. |
| Q10 | Legacy workspace files | The earlier backend, frontend, reports, and data/raw/regional_sales_raw.csv files are still in the workspace. Should I keep them beside the new build, archive them, or remove them? |
| Q11 | Power BI PBIP scaffold | No powerbi/RegionalSales.pbip scaffold exists yet. Please save a blank report in Power BI Desktop as powerbi/RegionalSales.pbip before Phase 5, or confirm that the build should stop at build_guide.md. |
| Q12 | Sales mismatch handling | Some rows have a recorded sales value that differs from quantity x unit_price x (1 - discount). Should Phase 2 correct sales to the formula, flag the rows without changing them, or quarantine them? |

## 10. Reproduce this profile

```bash
python src/generate_sample.py    # only if the synthetic raw file is missing
python src/profile.py            # reads data/raw and writes reports/data_quality.md
```

`src/profile.py` never writes to `data/raw`.
