# Assumptions and Open Questions

This file records every assumption made while building the project. Each assumption is a default that needs approval. Update this file when an answer changes a rule.

## Human setup status

| Setup item | Status | Notes |
|---|---|---|
| Sales data in `data/raw/` | Synthetic data generated | There was an older `data/raw/regional_sales_raw.csv` from an earlier build. It does not contain `customer_id`, `sales`, or `profit` and does not match the 3-year, ~20,000-line plan. It was left untouched. A new `data/raw/synthetic_sales_raw.csv` was generated for this build. |
| Power BI Desktop installed | Unknown | Not checked here. |
| PBIP save option enabled | Unknown | Not checked here. |
| Blank `powerbi/RegionalSales.pbip` scaffold | Not present | This must be saved in Power BI Desktop by a human before Phase 5. |
| Currency confirmed | No, assumed USD | See A1. |
| Fiscal year start confirmed | No, assumed 1 January | See A2. |
| Regions confirmed | No, assumed five US regions | See A3. |
| Sales targets confirmed | No targets supplied | See A4. |

## Assumptions

| ID | Area | Assumption | Why | How to change |
|---|---|---|---|---|
| A1 | Currency | USD is the reporting currency, with the `$` symbol and 2 decimal places for money values. | The plan asks to confirm currency but gives no currency. USD matches the US regions. | Change `project.currency` and `project.currency_symbol` in `config.yaml`. |
| A2 | Fiscal year | The fiscal year starts on 1 January and ends on 31 December. | The plan asks to confirm the fiscal start but gives none. | Change `project.fiscal_year_start` in `config.yaml` and adjust the date table and YTD logic in Phase 4. |
| A3 | Regions | The project uses five US regions: West, Midwest, Northeast, Southeast, and Southwest. The state and city lists are synthetic and fixed in `src/generate_sample.py`. | The plan allows 4 to 5 regions. Five regions give enough detail for state and city drill-down. | Edit `REGION_CITIES` in `src/generate_sample.py` for synthetic data, and `region_variants` in `config.yaml` for mapping real data. |
| A4 | Sales targets | No real sales targets exist. Phase 4 should omit `FactTarget` and `Target Attainment %` unless a real target file is supplied or a clearly labelled synthetic target file is approved. | The plan says to add `FactTarget` only if real targets exist, and synthetic targets must be labelled. | Provide a target file with region, month, and target amount. |
| A5 | Raw data source | The existing `data/raw/regional_sales_raw.csv` is treated as legacy from an earlier build. It is not edited or used. The new raw file is `data/raw/synthetic_sales_raw.csv`. | The plan says never edit files in `data/raw/`. The old file lacks fields needed by the plan. | Point `paths.raw_file` in `config.yaml` to a real export, or tell me to remove or archive the old file. |
| A6 | Synthetic data label | The synthetic export is labelled in three ways: every row has `data_source = SYNTHETIC`, a metadata JSON file carries the label and injected-issue counts, and the profile report starts with a synthetic-data warning. | The plan requires all synthetic outputs to be labelled. | Keep the label if synthetic data remains. Remove `data_source` only if the extra column is rejected. |
| A7 | Synthetic period and size | The synthetic export covers 2023-01-01 to 2025-12-31 (36 complete months). It has 20,000 clean lines before quarantine: 19,940 base lines plus 60 repeated order/product lines. It adds 250 exact duplicate rows, for 20,250 raw rows. | The plan asks for about 20,000 order lines over 3 years. | Change `synthetic` values in `config.yaml` and run `python src/generate_sample.py --force`. |
| A8 | Synthetic defects | Defect groups are disjoint so each issue can be counted exactly. Duplicates are appended after defects and shuffled. Injected counts are in `config.yaml` under `synthetic.defects` and in `data/raw/synthetic_sales_raw.metadata.json`. | Disjoint groups make the Phase 2 reconciliation `raw = fact + rejected + removed duplicates` exact. | Edit `synthetic.defects` and regenerate with `--force`. |
| A9 | Discount scale | `discount` is a decimal fraction from 0 to 1, not a percent from 0 to 100. Synthetic discounts range from 0 to 0.35. | The plan formula is `quantity × unit_price × (1 - discount)`, which assumes a fraction. | If real data stores percent values, change the formula to divide by 100 and update `config.yaml`. |
| A10 | Cost and profit | `cost` is total cost for the order line. `sales = quantity × unit_price × (1 - discount)`. `profit = sales - cost`. | The plan lists `cost` but does not say whether it is a unit cost or a line total. Line total cost makes `profit = sales - cost` direct. | If `cost` is a unit cost, change the profit formula to `sales - quantity × cost` in Phase 2 and Phase 4. |
| A11 | Date format | Valid dates in the raw export use ISO format `YYYY-MM-DD`. | The raw export is synthetic. ISO dates are unambiguous. | Change `date_format` in `config.yaml` for a real export, or map dates during cleaning. |
| A12 | Negative quantities | Negative quantities are possible returns. They stay in the data as flagged rows until a human approves a rule. The synthetic file has 60 such lines, and they reduce sales, cost, and usually profit. | The plan says to treat negative quantities as possible returns and ask before removing them. | Answer Q5. If they are errors, quarantine them in Phase 2. |
| A13 | Repeated order/product pairs | Repeated `order_id` + `product_id` pairs with different line values are flagged and kept. The synthetic file has 60 such pairs. | The plan says to flag these pairs and not delete them. | Confirm the flag output format in Phase 2. |
| A14 | Extra columns | `product_name` and `data_source` are extra descriptive fields in the raw export. They are mapped in `config.yaml` and listed as optional fields. | Product names make product reporting readable. `data_source` labels every row as synthetic. | Answer Q9. If strict 18 columns are required, remove both fields from the generator. |
| A15 | Entity consistency | Each customer has one fixed segment and one fixed city, state, and region. Each product has one fixed category and sub-category. Each sales rep has one home region. | This keeps dimension attributes consistent for a star schema. | Change the generator if real data has changing customer attributes over time. |
| A16 | Synthetic scale | The generator creates 34 products, 500 customer profiles, 13 sales reps, 5 regions, 30 cities, and 24 states. Of the 500 customer profiles, 496 appear in order lines. | These counts are enough for category, customer, rep, and geographic analysis. | Edit `PRODUCTS`, `CUSTOMER_COUNT`, and `REPS` in `src/generate_sample.py`. |
| A17 | Customer concentration | Customer selection uses a fixed seeded weight so some customers order more often. Regional product weights also differ. | This gives Phase 3 meaningful concentration and category-mix questions. | Remove the weights in `_build_customers` and `_product_probabilities` if uniform data is preferred. |
| A18 | Profile scope | Unless stated otherwise, all profile counts use rows after exact duplicate removal (20,000 rows after dedupe in the current file), not the raw 20,250 rows. | Duplicate copies would double-count defects and make checks hard to reconcile. | Change `profile.py` if raw-row counts are preferred for every section. |
| A19 | Raw data is read-only | `src/profile.py` only reads the raw file. `src/generate_sample.py` never overwrites an existing raw file unless `--force` is given. | The plan says never edit files in `data/raw/`. | No change needed. |
| A20 | Existing workspace | The earlier `backend/`, `frontend/`, `reports/` files, and `data/raw/regional_sales_raw.csv` were kept as a baseline commit. The new build adds files in the plan layout beside them. | Removing existing work without approval would be destructive. | Answer Q10. |
| A21 | Git repository | The workspace had no git repository. I ran `git init` locally and made a baseline commit, then a Phase 1 commit. Nothing was pushed. | The plan asks for a commit after each phase. | No change needed unless you want a different history. |

## Open questions

| ID | Topic | Question | Current handling |
|---|---|---|---|
| Q1 | Currency | Is USD the correct reporting currency? | Assumed USD. |
| Q2 | Fiscal year | Does the fiscal year start on 1 January? Give the start month and day if it differs. | Assumed 1 January. |
| Q3 | Regions | Are the five regions (West, Midwest, Northeast, Southeast, Southwest) and the state-to-region map correct? | Assumed as listed in `config.yaml`. |
| Q4 | Sales targets | Do real sales targets exist? If not, should Phase 4 omit `FactTarget` and `Target Attainment %`, or use a clearly labelled synthetic target file? | Not included in Phase 1. Phase 4 waits for an answer. |
| Q5 | Negative quantities | Should negative quantities be kept as returns, or quarantined as errors? | Kept and treated as returns; not removed. |
| Q6 | Cost definition | Does `cost` mean total cost for the order line, or unit cost? | Assumed total line cost; `profit = sales - cost`. |
| Q7 | Discount scale | Is `discount` a fraction from 0 to 1, or a percent from 0 to 100? | Assumed fraction from 0 to 1. |
| Q8 | Missing values outside quarantine rules | How should Phase 2 treat missing `ship_date`, `discount`, and `cost`? Options are impute, flag, or quarantine. | Not decided. Phase 1 reports the counts only. |
| Q9 | Extra columns | Are `product_name` and `data_source` acceptable extra fields? | Included and mapped as optional fields. |
| Q10 | Legacy workspace files | Should the earlier backend, frontend, reports, and raw file stay, move to an archive, or be removed? | Kept in place, untouched. |
| Q11 | Power BI PBIP scaffold | Can you save a blank `powerbi/RegionalSales.pbip` in Power BI Desktop before Phase 5? | Not present. PBIP and PBIR work cannot start without it. |
| Q12 | Sales mismatch handling | Should Phase 2 correct mismatched `sales` values to the formula, flag them, or quarantine them? | Not decided. Phase 1 reports mismatches only; no values changed. |

## Current default positions for Phase 2 (pending approval)

- Remove exact duplicate rows.
- Quarantine rows with a missing or invalid `order_date`, a missing `region`, or a missing `sales`.
- Map region spelling variants through `region_variants`; standardise text with trim and consistent casing.
- Keep negative quantities as returns with a flag.
- Keep repeated `order_id` + `product_id` pairs with different values and add a flag.
- Do not change mismatched `sales` or missing `cost` / `discount` / `ship_date` values until the questions above are answered.
- Do not create `FactTarget` without an approved target file.
