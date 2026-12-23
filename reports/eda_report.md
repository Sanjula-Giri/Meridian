# Regional Sales Performance - EDA Report

**Meridian Retail Group (synthetic dataset)**  
**Period:** FY2023 to FY2026  
**Prepared:** 23 December 2026  
**Source:** `data/raw/regional_sales_raw.csv` (synthetic, seed 42)

---

## 1. Executive summary

The cleaned dataset contains **8,298 order lines** from **4,626 orders** across **5 regions**, **5 product categories**, and **4 sales channels** over four years. Net revenue is **$4.51M**, gross profit is **$1.27M**, and gross margin is **28.2%**. Revenue reached **100.4%** of the **$4.49M** target.

- **Revenue compounds steadily across four years (5.5% CAGR).** Net revenue rose from $1.04M in FY2023 to $1.22M in FY2026, a 5.5% compound annual growth rate. FY2025 was the strongest growth year at +11.4%. Overall target attainment is 100.4%.
- **West leads scale; Southeast adds momentum (+14.0% Southeast).** West is the largest region at $1.13M, 25.2% of total revenue. In FY2026, Southeast posts the fastest regional growth at +14.0% year over year. Northeast declines the most at -7.1%.
- **Southwest misses plan in every year (90% FY26 attainment).** Southwest is the smallest region at $675K. It met target in 0 of 4 years and reached 90.0% of its $201K target in FY2026. Across all regions, 12 of 20 region-year plans met target.
- **Furniture drives revenue; Accessories drives margin (59% top margin).** Furniture contributes 42.2% of revenue at a 20.0% margin. Accessories earns the highest margin at 59.1% on 4.2% of revenue.
- **Online wins revenue; Direct Sales wins margin (30.9% best channel margin).** Online contributes 36.5% of revenue at a 26.9% margin and a 13.5% discount rate. Direct Sales earns the highest channel margin at 30.9% on 16.9% of revenue.
- **Q4 carries the year (19.9% Nov-Dec revenue).** November and December together contribute 19.9% of total revenue, and December is the single strongest month. Q4 accounts for 28.7% of annual revenue.

## 2. Dataset and method

The pipeline runs four stages: (1) generate a realistic raw sales export with intentional quality issues, (2) clean and standardise it, (3) create monthly regional targets and analysis tables, and (4) compute KPIs, figures, and the Power BI star schema. The web dashboard and the Power BI kit read from the same cleaned data.

| Stage | Rows | Notes |
| --- | ---: | --- |
| Raw export | 8,382 | 18 source fields before cleaning; includes duplicates and defects |
| Removed in cleaning | 84 | Duplicates, invalid order dates, and invalid quantities |
| Cleaned analysis table | 8,298 | 30 columns; zero missing values |
| Monthly targets | 240 | Region-month plan values used for attainment |

## 3. Data quality and cleaning

The raw export contained 8,382 rows. Cleaning removed 84 rows and produced 8,298 analysis-ready records with 30 columns. Every step is logged in `reports/data_quality_report.json`.

| Step | Action | Rows affected |
| --- | --- | ---: |
| Remove duplicate records | Removed 40 exact duplicate rows from the export. | 40 |
| Standardise text and recover regions | Trimmed whitespace and normalised casing on 48 rows, then filled 28 missing regions from the state-to-region lookup. | 76 |
| Validate and repair dates | Dropped 20 rows with invalid order dates and repaired 12 missing or impossible ship dates. | 32 |
| Validate quantities | Dropped 24 rows with zero, negative, fractional, or missing quantity. | 24 |
| Impute missing prices and costs | Filled 12 missing unit prices and 22 missing unit costs with the median for each product. | 34 |
| Correct price outliers | Replaced 10 unit prices that were more than 2.5x, or less than 0.4x, the median price for the same product. | 10 |
| Normalise and impute discounts | Reset 18 discounts outside 0-50% to missing, then filled 43 missing discounts with the category-channel median. | 61 |
| Recalculate financial and calendar fields | Recomputed gross sales, discount amount, net revenue, total cost, profit, and profit margin from cleaned inputs; added year, quarter, month, and shipping days. | 8,298 |

Validation checks after cleaning:

- Missing values: **0**
- Duplicate line ids: **0**
- Negative revenue rows: **0**
- Invalid margin rows: **0**
- Date range: **2023-01-02 to 2026-12-31**
- Unique orders: **4626**
- Unique products: **20**
- Regions: **['Midwest', 'Northeast', 'Southeast', 'Southwest', 'West']**

## 4. KPI snapshot

| KPI | Value | Definition |
| --- | ---: | --- |
| Net revenue | $4,508,208 | Gross sales minus discounts |
| Gross profit | $1,273,151 | Net revenue minus total product cost |
| Gross margin | 28.2% | Gross profit / net revenue |
| Orders | 4,626 | Distinct order IDs |
| Units sold | 17,671 | Sum of quantity |
| Average order value | $975 | Net revenue / orders |
| Discount rate | 11.8% | Discount amount / gross sales |
| Target revenue | $4,489,541 | Sum of region-month targets |
| Target attainment | 100.4% | Net revenue / target revenue |

### Performance by year

| Year | Net revenue | Gross profit | Margin | Orders | AOV | Target | Attainment | Growth |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| FY2023 | $1,044,369 | $274,800 | 26.3% | 1,120 | $932 | $1.04M | 100.1% | - |
| FY2024 | $1,059,229 | $290,873 | 27.5% | 1,124 | $942 | $1.05M | 100.6% | +1.4% |
| FY2025 | $1,179,658 | $338,892 | 28.7% | 1,173 | $1,006 | $1.17M | 101.0% | +11.4% |
| FY2026 | $1,224,953 | $368,586 | 30.1% | 1,209 | $1,013 | $1.23M | 100.0% | +3.8% |

## 5. Regional performance

| Region | Net revenue | Share | Gross profit | Margin | Orders | Target | Attainment | FY2026 growth |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| West | $1,134,838 | 25.2% | $321,558 | 28.3% | 1,172 | $1.10M | 103.0% | -2.2% |
| Northeast | $987,824 | 21.9% | $280,071 | 28.3% | 1,022 | $992K | 99.6% | -7.1% |
| Southeast | $877,833 | 19.5% | $247,235 | 28.2% | 902 | $831K | 105.6% | +14.0% |
| Midwest | $833,062 | 18.5% | $235,003 | 28.2% | 831 | $842K | 98.9% | +12.4% |
| Southwest | $674,650 | 15.0% | $189,283 | 28.1% | 699 | $723K | 93.4% | +10.8% |

## 6. Category and product performance

| Category | Net revenue | Share | Gross profit | Margin | Units |
| --- | ---: | ---: | ---: | ---: | ---: |
| Furniture | $1,901,029 | 42.2% | $380,030 | 20.0% | 2,674 |
| Electronics | $1,109,858 | 24.6% | $325,605 | 29.3% | 3,949 |
| Office Supplies | $909,997 | 20.2% | $288,562 | 31.7% | 3,631 |
| Apparel | $398,327 | 8.8% | $167,290 | 42.0% | 3,528 |
| Accessories | $188,998 | 4.2% | $111,665 | 59.1% | 3,889 |

Top products by net revenue:

| Product | Category | Units | Net revenue | Gross margin |
| --- | --- | ---: | ---: | ---: |
| Harbor Modular Sofa | Furniture | 557 | $715,395 | 17.5% |
| Terra Dining Set | Furniture | 612 | $644,838 | 19.3% |
| Aurora 4K Monitor | Electronics | 1,203 | $465,849 | 28.4% |
| Everline Standing Desk | Office Supplies | 833 | $435,894 | 27.1% |
| Arc Ergonomic Chair | Office Supplies | 1,031 | $375,725 | 31.7% |
| Nimbus Smart Projector | Electronics | 595 | $371,838 | 23.8% |
| Cove Coffee Table | Furniture | 667 | $309,490 | 22.7% |
| Loft Bookshelf | Furniture | 838 | $231,305 | 25.8% |

## 7. Channel performance

| Channel | Net revenue | Share | Gross profit | Margin | Orders | Discount rate |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Online | $1,644,000 | 36.5% | $441,400 | 26.9% | 1,711 | 13.5% |
| Retail Store | $1,205,303 | 26.7% | $345,472 | 28.7% | 1,262 | 10.9% |
| Partner | $895,167 | 19.9% | $250,052 | 27.9% | 929 | 12.3% |
| Direct Sales | $763,739 | 16.9% | $236,227 | 30.9% | 724 | 8.8% |

## 8. Visual analysis

### Figure 1. Monthly revenue, profit, and target

![Monthly revenue, profit, and target](figures/01_monthly_revenue_trend.png)

Net revenue rose from $1.04M in FY2023 to $1.22M in FY2026. The single strongest month was Dec 2026 at $130K.

### Figure 2. Regional revenue against target

![Regional revenue against target](figures/02_regional_performance.png)

West is the largest region at $1.13M (25.2% share, 103.0% of target). Southeast posts the fastest FY2026 growth at +14.0%.

### Figure 3. Category revenue mix and margin

![Category revenue mix and margin](figures/03_category_mix.png)

Furniture contributes 42.2% of revenue at a 20.0% margin. Accessories earns the highest margin at 59.1%.

### Figure 4. Channel revenue and margin

![Channel revenue and margin](figures/04_channel_performance.png)

Online delivers 36.5% of revenue at a 26.9% margin, while Direct Sales earns 30.9% margin on 16.9% of revenue.

### Figure 5. Revenue by region and category

![Revenue by region and category](figures/05_region_category_heatmap.png)

The largest region-category cell is West / Furniture at $497K. Darker cells show higher net revenue.

### Figure 6. Target attainment by region and year

![Target attainment by region and year](figures/06_target_attainment.png)

12 of 20 region-year plans met or exceeded target. Southwest met target in 0 of 4 years; green marks attainment above 100% and red marks shortfalls.

### Figure 7. Top products by revenue

![Top products by revenue](figures/07_top_products.png)

Harbor Modular Sofa leads at $715K (15.9% of total revenue) with a 17.5% margin.

## 9. Recommendations

1. **Defend the West and Northeast base.** West (25.2% of revenue) and Northeast (21.9%) are the two largest regions. Add quarterly account reviews for top customers and a win-back plan where FY2026 orders softened, so the core book protects total revenue.
2. **Build a Southwest recovery plan.** Southwest delivered $675K and reached 93.4% of its four-year target. Review pricing and sales coverage, set monthly recovery milestones, and shift partner investment toward categories that respond in that region.
3. **Grow margin through category attach.** Accessories earns a 59.1% margin and Apparel earns 42.0%, well above Furniture and Electronics. Bundle these products with large-ticket orders and set category margin goals next to revenue goals.
4. **Make channel incentives margin-aware.** Online generates 36.5% of revenue at a 26.9% margin, while Direct Sales earns 30.9%. Cap broad promotions, measure profit after discount, and route high-margin corporate and government opportunities to Direct Sales.
5. **Prepare Q4 capacity earlier.** November and December contribute 19.9% of annual revenue. Lock inventory, staffing, and campaign calendars by early October, and use January retention offers to smooth the post-holiday drop.
6. **Add validation at the data source.** The raw export had 8,382 rows and needed 84 rows removed plus several imputations. Add order-entry rules for required region, positive quantity, discount bounds (0-50%), and price checks against the product catalog.

## 10. Limitations

- The dataset is synthetic and built for demonstration, so the absolute values are not market data.
- Targets are top-down annual plans split by a seasonal pattern. They are designed to test target attainment analysis, not to reproduce an audited finance plan.
- The data has no marketing spend, customer records, or competitor prices, so the analysis shows patterns and associations rather than causal effects.
- Category, channel, or segment filters need target allocation by revenue share for a fair comparison. The web dashboard does this automatically; the Power BI build guide explains the equivalent measure.

## 11. Reproduce the analysis

```bash
cd backend
python run_pipeline.py
python -m uvicorn main:app --port 8000
```

Then start the frontend from `frontend` with `npm run dev` and open `http://localhost:3000`.
