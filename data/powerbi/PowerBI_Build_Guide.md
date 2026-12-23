# Power BI Build Guide - Meridian Growth

This kit turns the cleaned regional sales dataset into an interactive Power BI report. It contains a star schema in CSV format, a continuous date table, monthly regional targets, DAX measures, a report theme, and a page-by-page blueprint.

## 1. Files in this kit

| File | Rows | Grain | Purpose |
|---|---:|---|---|
| `fact_sales.csv` | 8,298 | One row per order line | Cleaned sales transactions with foreign keys and additive measures. |
| `fact_targets.csv` | 240 | One row per region per month | Monthly revenue targets used for attainment measures. |
| `dim_date.csv` | 1,461 | One row per calendar day | Continuous date table for FY2023-FY2026; mark as the model date table. |
| `dim_product.csv` | 20 | One row per product | Product hierarchy with category and subcategory. |
| `dim_region.csv` | 5 | One row per region | Five US sales regions. |
| `dim_channel.csv` | 4 | One row per sales channel | Online, Retail Store, Partner, and Direct Sales. |
| `dim_segment.csv` | 4 | One row per customer segment | Consumer, Corporate, Small Business, and Government. |
| `dim_sales_rep.csv` | 10 | One row per sales representative | Sales representatives and their home region. |
| `measures.dax` | - | 12 measures | DAX measures for a `_Measures` table |
| `theme.json` | - | - | Power BI report theme |

## 2. Model relationships

Create these relationships in Model view. Dimensions sit on the one side and facts on the many side.

| From (one) | To (many) | Cardinality |
|---|---|---|
| `dim_date[Date]` | `fact_sales[order_date]` | One-to-many |
| `dim_date[Date]` | `fact_targets[month_start]` | One-to-many |
| `dim_product[product_id]` | `fact_sales[product_id]` | One-to-many |
| `dim_region[region_id]` | `fact_sales[region_id]` | One-to-many |
| `dim_region[region_id]` | `fact_targets[region_id]` | One-to-many |
| `dim_channel[channel_id]` | `fact_sales[channel_id]` | One-to-many |
| `dim_segment[segment_id]` | `fact_sales[segment_id]` | One-to-many |
| `dim_sales_rep[rep_id]` | `fact_sales[rep_id]` | One-to-many |

- Mark `dim_date` as the date table using `dim_date[Date]`.
- Hide technical keys (`*_id`, `month_start`, `period`, `year`, `month`) from Report view.
- Format `fact_sales[order_date]`, `fact_sales[ship_date]`, `fact_targets[month_start]`, and `dim_date[Date]` as Date.
- Format `profit_margin` and `discount_pct` as Percentage with one decimal place.

## 3. DAX measures

Create a blank table named `_Measures` and add each measure below. Set the listed format string.

| Measure | Format | Description |
|---|---|---|
| `Total Revenue` | `$#,##0` | Net revenue after discounts. |
| `Total Profit` | `$#,##0` | Gross profit after cost of goods. |
| `Profit Margin %` | `0.0%` | Gross profit divided by net revenue. |
| `Total Orders` | `#,##0` | Distinct order count. |
| `Units Sold` | `#,##0` | Total units across all order lines. |
| `Average Order Value` | `$#,##0` | Net revenue per distinct order. |
| `Discount Rate %` | `0.0%` | Discount amount as a share of gross sales. |
| `Target Revenue` | `$#,##0` | Sum of the monthly regional targets in context. |
| `Target Attainment %` | `0.0%` | Net revenue divided by target revenue. |
| `Revenue YoY %` | `0.0%;-0.0%;0.0%` | Year-over-year revenue growth using the date table. |
| `Profit YoY %` | `0.0%;-0.0%;0.0%` | Year-over-year gross profit growth using the date table. |
| `Gross Profit per Unit` | `$#,##0.00` | Average gross profit earned per unit sold. |

Full DAX is in `measures.dax`.

## 4. Report pages

### 1. Executive Overview

Audience: Leadership and regional directors.

- KPI cards: Total Revenue, Total Profit, Profit Margin %, Total Orders, Average Order Value, Target Attainment %
- Line chart: Total Revenue and Target Revenue by dim_date[MonthStart]
- Clustered bar chart: Total Revenue and Target Revenue by dim_region[region]
- Donut chart: Total Revenue by dim_product[category]
- Slicers: Year, Region, Category, Channel, Segment

### 2. Regional Deep Dive

Audience: Regional sales managers.

- Matrix: regions on rows, Year and Quarter on columns, Total Revenue and Target Attainment % as values
- Bar chart: Revenue YoY % by region
- Line chart: monthly revenue vs target for the selected region
- Table: region, revenue, target, attainment, margin, and discount rate

### 3. Product and Channel

Audience: Category and channel owners.

- Bar chart: Top 10 products by Total Revenue, colored by category
- Scatter chart: Discount Rate % vs Profit Margin % by category or channel
- Clustered bar chart: Total Revenue and Profit Margin % by channel or segment
- Matrix: category, subcategory, revenue, units, margin

### 4. Plan vs Actual

Audience: Finance and sales operations.

- KPI cards: Target Revenue, Target Attainment %, Revenue YoY %
- Conditional-format table: region by year with Target Attainment % (green at or above 100%, red below 95%)
- Bar chart: revenue vs target by region and month
- Text box: actions for regions below 95% attainment

## 5. Step-by-step build checklist

1. Run the project pipeline (python backend/run_pipeline.py) and open the data/powerbi folder. The cleaned CSV is also in data/processed.
2. Open Power BI Desktop. Use Get data > Text/CSV to load all eight CSV tables: fact_sales, fact_targets, dim_date, dim_product, dim_region, dim_channel, dim_segment, and dim_sales_rep.
3. In Power Query, confirm data types: dates as Date, keys as Text, and quantity as Whole Number. Rename the queries to match the file names, then Close & Apply.
4. Create a blank table named _Measures (Home > Enter data, load a blank row, then delete the row) and add each DAX measure from measures.dax to it.
5. Open Model view. Create the eight relationships listed in the build guide, with dimension tables on the one side and fact tables on the many side. Confirm dim_date is marked as date table.
6. Hide key columns and technical fields from Report view so slicers show friendly names such as region, category, and channel.
7. Apply the report theme: View > Themes > Browse for themes and select theme.json.
8. Create four report pages using the blueprint: Executive Overview, Regional Deep Dive, Product and Channel, and Plan vs Actual. Set page size to 16:9.
9. Add slicers for Year, Region, Category, Channel, and Segment on the Executive Overview page, then use Format > Edit interactions so each slicer filters the visuals you want.
10. Format cards and charts with the theme colors, add clear titles and units, and use conditional formatting for Target Attainment % (green at or above 100%, amber from 95% to 100%, red below 95%).
11. Save the report as Regional_Sales_Performance.pbix. Export a PDF for stakeholders or publish it to the Power BI Service from Home > Publish.

## 6. Target note

`fact_targets` is stored at region-month grain. When a report page filters by category, channel, or segment, Power BI repeats the region-month target across the matching rows instead of scaling it. For a fair filtered comparison, create a measure that allocates target revenue by revenue share, or keep product and channel filters on pages that do not show target attainment. The web dashboard allocates targets by revenue share when those filters are active.

## 7. Publishing

Save the report as `Regional_Sales_Performance.pbix`. Export a PDF for stakeholders from File > Export > Export to PDF, or publish to the Power BI Service from Home > Publish. If the CSV files move, update the data source path in Data source settings and refresh.
