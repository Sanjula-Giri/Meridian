# Regional Sales Performance Analysis and Visualization

An end-to-end data analytics project for **Meridian Retail Group** (synthetic dataset). It covers data cleaning, exploratory data analysis (EDA), KPI reporting, interactive dashboarding, and a Power BI build kit for regional sales performance.

The workspace includes a Python pipeline (pandas, NumPy, matplotlib), a FastAPI service, and an interactive Next.js dashboard. The web dashboard and the Power BI kit read from the same cleaned dataset, so every number matches.

## Highlights

- **8,382 raw rows to 8,298 clean order lines** across 30 columns, with every cleaning action logged.
- **$4.51M net revenue**, **$1.27M gross profit**, **28.2% margin**, and **100.4% target attainment** across FY2023-FY2026.
- **5 regions, 5 categories, 20 products, 4 channels, and 4 customer segments**.
- **Interactive dashboard** with filters for year, region, category, channel, and segment; KPI cards with prior-year comparisons; monthly trend chart with hover details; regional target bars; category donut; channel cards; region-by-category heatmap; and top products table.
- **EDA report** with data quality audit, six key findings, scorecard tables, seven presentation-ready PNG charts, and six recommendations.
- **Power BI kit** with a star schema (8 tables), 8 relationships, 12 DAX measures, a custom theme, a four-page report blueprint, and a step-by-step build guide.

## Deliverables

| Deliverable | Path |
|---|---|
| Raw sales export with intentional quality issues | `data/raw/regional_sales_raw.csv` |
| Cleaned and preprocessed sales dataset | `data/processed/regional_sales_cleaned.csv` |
| Monthly revenue targets by region | `data/processed/sales_targets.csv` |
| Data quality report | `reports/data_quality_report.json` |
| EDA report (Markdown) | `reports/eda_report.md` |
| Presentation-ready charts (7 PNG files) | `reports/figures/` |
| Dashboard payload (facts, targets, summary, findings) | `reports/dashboard_data.json` |
| Power BI star-schema tables | `data/powerbi/*.csv` |
| Power BI DAX measures, theme, and build guide | `data/powerbi/measures.dax`, `theme.json`, `PowerBI_Build_Guide.md` |
| Complete Power BI kit (zip) | `reports/regional_sales_powerbi_kit.zip` |

## Architecture

```text
Synthetic sales generator (seeded, with defects)
        |
        v
Cleaning and validation (pandas)  -->  data/processed/regional_sales_cleaned.csv
        |                                           |
        v                                           v
Monthly regional targets              Power BI star schema + DAX + theme + guide
        |                                           |
        +-------------------+-----------------------+
                            v
        EDA, KPIs, figures, report, dashboard payload
                            |
                            v
        FastAPI (/api/overview, downloads, figures)
                            |
                            v
        Next.js dashboard: Dashboard | EDA report | Power BI kit
```

## Quick start

Prerequisites: Python 3.10+ and Node.js 18.18+ (Node 20+ recommended).

### 1. Backend and data pipeline

```bash
cd backend
python -m venv .venv
# Windows (Git Bash): source .venv/Scripts/activate
# macOS / Linux:      source .venv/bin/activate
pip install -r requirements.txt
python run_pipeline.py
python -m uvicorn main:app --host 127.0.0.1 --port 8000
```

`python run_pipeline.py` regenerates the raw data, cleaned data, targets, Power BI kit, figures, EDA report, and dashboard payload. Generated artifacts are already included in this repository. If they are missing, the API runs the pipeline automatically on startup.

### 2. Frontend

Open a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:3000`.

The Next.js server proxies `/api/*` to `http://127.0.0.1:8000`. To use another backend URL, set `SALES_API_URL` before starting Next.js.

### Production build

```bash
cd frontend
npm run build
npm run start
```

## Dashboard guide

The dashboard has three sections in the top navigation:

1. **Dashboard** - interactive sales performance view with filters, KPIs, and charts.
2. **EDA report** - data quality audit, findings, scorecard tables, chart gallery, and recommendations.
3. **Power BI kit** - star schema, copyable DAX measures, report blueprint, build steps, and file downloads.

### Filters and comparisons

- **Year**: `All years` shows four-year totals. KPI delta chips compare the latest year (FY2026 vs FY2025). Selecting a single year shows that year's KPIs and compares it with the prior year. FY2023 has no prior-year baseline in the dataset.
- **Region**: select from the dropdown or click a row in **Regional performance**. Click the selected row again to clear the region filter.
- **Category, Channel, Segment**: slice every KPI and chart.
- **Target allocation**: targets are set by region and month. When a category, channel, or segment filter is active, targets are allocated to the filtered rows by revenue share. The filter bar shows a flag when this applies.

### KPI definitions

| KPI | Formula |
|---|---|
| Net revenue | Sum of revenue (`gross sales - discount amount`) |
| Gross profit | Sum of profit (`net revenue - total cost`) |
| Profit margin | Gross profit / net revenue |
| Orders | Distinct order IDs |
| Units sold | Sum of quantity |
| Average order value | Net revenue / distinct orders |
| Discount rate | Discount amount / gross sales (weighted) |
| Target attainment | Net revenue / target revenue |

## Dataset and method

The dataset is synthetic and built with a fixed seed (`42`), so every run produces identical results.

- **Period**: January 2023 to December 2026.
- **Regions**: West, Southeast, Northeast, Midwest, Southwest (with states and cities).
- **Categories and products**: Electronics, Furniture, Office Supplies, Apparel, Accessories (four products per category).
- **Channels**: Online, Retail Store, Partner, Direct Sales.
- **Segments**: Consumer, Corporate, Small Business, Government.
- **Targets**: top-down annual plans by region, split across months with a seasonal pattern and planning variance.

### Data quality issues injected into the raw export

| Issue | Count | Cleaning treatment |
|---|---:|---|
| Exact duplicate rows | 40 | Removed |
| Mixed casing / whitespace | 48 rows | Trimmed and normalised |
| Missing region | 28 | Filled from state-to-region lookup |
| Invalid order date | 20 | Row dropped |
| Missing / invalid ship date | 12 | Repaired to order date + 3 days |
| Invalid quantity | 24 | Row dropped |
| Missing unit price / unit cost | 12 / 22 | Filled with product median |
| Unit price outliers (x100) | 10 | Corrected to product median |
| Out-of-range / missing discount | 18 / 25 | Reset and imputed with category-channel median |

Cleaning removes **84 rows** in total (duplicates, invalid order dates, invalid quantities). The final dataset passes checks for missing values, duplicate line IDs, negative revenue, and invalid margins.

### Financial fields

- `gross_sales = quantity * unit_price`
- `discount_amount = gross_sales * discount_pct`
- `revenue = gross_sales - discount_amount`
- `total_cost = quantity * unit_cost`
- `profit = revenue - total_cost`
- `profit_margin = profit / revenue`

## Power BI kit

Power BI report files (`.pbix`) must be created in Power BI Desktop. This project includes everything needed to assemble the report there:

- 8 star-schema tables: `fact_sales`, `fact_targets`, `dim_date`, `dim_product`, `dim_region`, `dim_channel`, `dim_segment`, `dim_sales_rep`.
- 8 one-to-many active relationships, with `dim_date[Date]` as the date table.
- 12 DAX measures for a `_Measures` table, including revenue, profit, margin, orders, AOV, discount rate, target attainment, and year-over-year growth.
- A custom theme (`Meridian Growth` in `theme.json`).
- A four-page report blueprint: Executive Overview, Regional Deep Dive, Product and Channel, Plan vs Actual.
- An 11-step build checklist in `PowerBI_Build_Guide.md`.

To build the `.pbix`:

1. Download and unzip `reports/regional_sales_powerbi_kit.zip` (or use `data/powerbi/`).
2. Load all eight CSV tables in Power BI Desktop.
3. Create the relationships listed in the build guide and mark `dim_date` as the date table.
4. Add the measures from `measures.dax` to a blank `_Measures` table.
5. Apply `theme.json` and build the four pages from the blueprint.
6. Save as `Regional_Sales_Performance.pbix` and publish or export a PDF.

The interactive web dashboard mirrors the intended Power BI report design.

## API endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/health` | Service status, row counts, period, and figure count |
| GET | `/api/overview` | Dashboard payload: filters, facts, targets, summary, findings, quality, figures, Power BI metadata |
| GET | `/api/figures/{filename}` | Presentation-ready PNG figure |
| GET | `/api/download/cleaned` | Cleaned dataset CSV |
| GET | `/api/download/raw` | Raw dataset CSV |
| GET | `/api/download/targets` | Monthly targets CSV |
| GET | `/api/download/report` | EDA report Markdown |
| GET | `/api/download/quality` | Data quality report JSON |
| GET | `/api/download/powerbi-kit` | Complete Power BI kit ZIP |
| GET | `/api/download/powerbi-guide` | Power BI build guide Markdown |
| GET | `/api/download/measures` | DAX measures file |
| GET | `/api/download/theme` | Power BI theme JSON |
| GET | `/api/powerbi-files/{filename}` | Individual Power BI kit file |

Interactive API docs are at `http://127.0.0.1:8000/docs`.

## Project structure

```text
.
├── backend/
│   ├── main.py                 FastAPI service
│   ├── run_pipeline.py         One-command pipeline runner
│   ├── generate_data.py        Seeded synthetic data generator
│   ├── clean_data.py           Cleaning, validation, and quality log
│   ├── targets.py              Monthly regional targets
│   ├── build_powerbi.py        Star schema, DAX file, theme, guide, zip
│   ├── powerbi_content.py      Model, measure, page, and theme definitions
│   ├── analyze.py              KPIs, findings, figures, report, dashboard payload
│   ├── paths.py                Shared project paths
│   └── requirements.txt
├── frontend/
│   ├── app/                    Next.js App Router pages and global styles
│   ├── components/             Dashboard, charts, filters, EDA and Power BI views
│   ├── lib/                    Types, formatting, filtering and KPI helpers
│   └── package.json
├── data/
│   ├── raw/                    Raw sales export
│   ├── processed/              Cleaned sales dataset and targets
│   └── powerbi/                Star-schema CSVs, DAX, theme, build guide
├── reports/
│   ├── eda_report.md           Full EDA report
│   ├── data_quality_report.json
│   ├── dashboard_data.json
│   ├── regional_sales_powerbi_kit.zip
│   └── figures/                Seven PNG charts
└── README.md
```

## Limitations

- The dataset is synthetic and intended for demonstration and portfolio use; it is not real market data.
- The data has no marketing spend, customer records, or competitor prices, so the analysis shows patterns and associations rather than causal effects.
- Targets are top-down plans split by a seasonal pattern. They test attainment analysis and are not an audited finance plan.
- The Power BI kit does not contain a binary `.pbix`; build it in Power BI Desktop using the included tables, measures, theme, and guide.
