"""Power BI model definitions shared by the build script and the web API."""

from __future__ import annotations

THEME_NAME = "Meridian Growth"

TABLE_DEFS: list[dict[str, object]] = [
    {
        "name": "fact_sales",
        "grain": "One row per order line",
        "description": "Cleaned sales transactions with foreign keys and additive measures.",
        "columns": [
            "line_id", "order_id", "order_date", "ship_date", "ship_days",
            "product_id", "region_id", "state", "city", "channel_id",
            "segment_id", "rep_id", "quantity", "unit_price", "unit_cost",
            "discount_pct", "gross_sales", "discount_amount", "revenue",
            "total_cost", "profit", "profit_margin",
        ],
    },
    {
        "name": "fact_targets",
        "grain": "One row per region per month",
        "description": "Monthly revenue targets used for attainment measures.",
        "columns": ["month_start", "period", "year", "month", "region_id", "target_revenue"],
    },
    {
        "name": "dim_date",
        "grain": "One row per calendar day",
        "description": "Continuous date table for FY2023-FY2026; mark as the model date table.",
        "columns": [
            "Date", "Year", "Quarter", "QuarterName", "Month", "MonthName",
            "MonthShort", "MonthStart", "YearMonth", "YearMonthShort", "DayOfWeek",
        ],
    },
    {
        "name": "dim_product",
        "grain": "One row per product",
        "description": "Product hierarchy with category and subcategory.",
        "columns": ["product_id", "product_name", "category", "subcategory"],
    },
    {
        "name": "dim_region",
        "grain": "One row per region",
        "description": "Five US sales regions.",
        "columns": ["region_id", "region"],
    },
    {
        "name": "dim_channel",
        "grain": "One row per sales channel",
        "description": "Online, Retail Store, Partner, and Direct Sales.",
        "columns": ["channel_id", "channel"],
    },
    {
        "name": "dim_segment",
        "grain": "One row per customer segment",
        "description": "Consumer, Corporate, Small Business, and Government.",
        "columns": ["segment_id", "segment"],
    },
    {
        "name": "dim_sales_rep",
        "grain": "One row per sales representative",
        "description": "Sales representatives and their home region.",
        "columns": ["rep_id", "sales_rep", "home_region"],
    },
]

RELATIONSHIPS: list[dict[str, str]] = [
    {"from": "dim_date[Date]", "to": "fact_sales[order_date]", "cardinality": "One-to-many", "status": "Active"},
    {"from": "dim_date[Date]", "to": "fact_targets[month_start]", "cardinality": "One-to-many", "status": "Active"},
    {"from": "dim_product[product_id]", "to": "fact_sales[product_id]", "cardinality": "One-to-many", "status": "Active"},
    {"from": "dim_region[region_id]", "to": "fact_sales[region_id]", "cardinality": "One-to-many", "status": "Active"},
    {"from": "dim_region[region_id]", "to": "fact_targets[region_id]", "cardinality": "One-to-many", "status": "Active"},
    {"from": "dim_channel[channel_id]", "to": "fact_sales[channel_id]", "cardinality": "One-to-many", "status": "Active"},
    {"from": "dim_segment[segment_id]", "to": "fact_sales[segment_id]", "cardinality": "One-to-many", "status": "Active"},
    {"from": "dim_sales_rep[rep_id]", "to": "fact_sales[rep_id]", "cardinality": "One-to-many", "status": "Active"},
]

MEASURES: list[dict[str, str]] = [
    {
        "name": "Total Revenue",
        "table": "_Measures",
        "format": "$#,##0",
        "description": "Net revenue after discounts.",
        "dax": "Total Revenue = SUM(fact_sales[revenue])",
    },
    {
        "name": "Total Profit",
        "table": "_Measures",
        "format": "$#,##0",
        "description": "Gross profit after cost of goods.",
        "dax": "Total Profit = SUM(fact_sales[profit])",
    },
    {
        "name": "Profit Margin %",
        "table": "_Measures",
        "format": "0.0%",
        "description": "Gross profit divided by net revenue.",
        "dax": "Profit Margin % = DIVIDE([Total Profit], [Total Revenue])",
    },
    {
        "name": "Total Orders",
        "table": "_Measures",
        "format": "#,##0",
        "description": "Distinct order count.",
        "dax": "Total Orders = DISTINCTCOUNT(fact_sales[order_id])",
    },
    {
        "name": "Units Sold",
        "table": "_Measures",
        "format": "#,##0",
        "description": "Total units across all order lines.",
        "dax": "Units Sold = SUM(fact_sales[quantity])",
    },
    {
        "name": "Average Order Value",
        "table": "_Measures",
        "format": "$#,##0",
        "description": "Net revenue per distinct order.",
        "dax": "Average Order Value = DIVIDE([Total Revenue], [Total Orders])",
    },
    {
        "name": "Discount Rate %",
        "table": "_Measures",
        "format": "0.0%",
        "description": "Discount amount as a share of gross sales.",
        "dax": "Discount Rate % = DIVIDE(SUM(fact_sales[discount_amount]), SUM(fact_sales[gross_sales]))",
    },
    {
        "name": "Target Revenue",
        "table": "_Measures",
        "format": "$#,##0",
        "description": "Sum of the monthly regional targets in context.",
        "dax": "Target Revenue = SUM(fact_targets[target_revenue])",
    },
    {
        "name": "Target Attainment %",
        "table": "_Measures",
        "format": "0.0%",
        "description": "Net revenue divided by target revenue.",
        "dax": "Target Attainment % = DIVIDE([Total Revenue], [Target Revenue])",
    },
    {
        "name": "Revenue YoY %",
        "table": "_Measures",
        "format": "0.0%;-0.0%;0.0%",
        "description": "Year-over-year revenue growth using the date table.",
        "dax": (
            "Revenue YoY % =\n"
            "VAR CurrentRevenue = [Total Revenue]\n"
            "VAR PriorRevenue =\n"
            "    CALCULATE([Total Revenue], SAMEPERIODLASTYEAR(dim_date[Date]))\n"
            "RETURN\n"
            "    DIVIDE(CurrentRevenue - PriorRevenue, PriorRevenue)"
        ),
    },
    {
        "name": "Profit YoY %",
        "table": "_Measures",
        "format": "0.0%;-0.0%;0.0%",
        "description": "Year-over-year gross profit growth using the date table.",
        "dax": (
            "Profit YoY % =\n"
            "VAR CurrentProfit = [Total Profit]\n"
            "VAR PriorProfit =\n"
            "    CALCULATE([Total Profit], SAMEPERIODLASTYEAR(dim_date[Date]))\n"
            "RETURN\n"
            "    DIVIDE(CurrentProfit - PriorProfit, PriorProfit)"
        ),
    },
    {
        "name": "Gross Profit per Unit",
        "table": "_Measures",
        "format": "$#,##0.00",
        "description": "Average gross profit earned per unit sold.",
        "dax": "Gross Profit per Unit = DIVIDE([Total Profit], [Units Sold])",
    },
]

REPORT_PAGES: list[dict[str, object]] = [
    {
        "page": "1. Executive Overview",
        "audience": "Leadership and regional directors",
        "visuals": [
            "KPI cards: Total Revenue, Total Profit, Profit Margin %, Total Orders, Average Order Value, Target Attainment %",
            "Line chart: Total Revenue and Target Revenue by dim_date[MonthStart]",
            "Clustered bar chart: Total Revenue and Target Revenue by dim_region[region]",
            "Donut chart: Total Revenue by dim_product[category]",
            "Slicers: Year, Region, Category, Channel, Segment",
        ],
    },
    {
        "page": "2. Regional Deep Dive",
        "audience": "Regional sales managers",
        "visuals": [
            "Matrix: regions on rows, Year and Quarter on columns, Total Revenue and Target Attainment % as values",
            "Bar chart: Revenue YoY % by region",
            "Line chart: monthly revenue vs target for the selected region",
            "Table: region, revenue, target, attainment, margin, and discount rate",
        ],
    },
    {
        "page": "3. Product and Channel",
        "audience": "Category and channel owners",
        "visuals": [
            "Bar chart: Top 10 products by Total Revenue, colored by category",
            "Scatter chart: Discount Rate % vs Profit Margin % by category or channel",
            "Clustered bar chart: Total Revenue and Profit Margin % by channel or segment",
            "Matrix: category, subcategory, revenue, units, margin",
        ],
    },
    {
        "page": "4. Plan vs Actual",
        "audience": "Finance and sales operations",
        "visuals": [
            "KPI cards: Target Revenue, Target Attainment %, Revenue YoY %",
            "Conditional-format table: region by year with Target Attainment % (green at or above 100%, red below 95%)",
            "Bar chart: revenue vs target by region and month",
            "Text box: actions for regions below 95% attainment",
        ],
    },
]

BUILD_STEPS: list[str] = [
    "Run the project pipeline (python backend/run_pipeline.py) and open the data/powerbi folder. The cleaned CSV is also in data/processed.",
    "Open Power BI Desktop. Use Get data > Text/CSV to load all eight CSV tables: fact_sales, fact_targets, dim_date, dim_product, dim_region, dim_channel, dim_segment, and dim_sales_rep.",
    "In Power Query, confirm data types: dates as Date, keys as Text, and quantity as Whole Number. Rename the queries to match the file names, then Close & Apply.",
    "Create a blank table named _Measures (Home > Enter data, load a blank row, then delete the row) and add each DAX measure from measures.dax to it.",
    "Open Model view. Create the eight relationships listed in the build guide, with dimension tables on the one side and fact tables on the many side. Confirm dim_date is marked as date table.",
    "Hide key columns and technical fields from Report view so slicers show friendly names such as region, category, and channel.",
    "Apply the report theme: View > Themes > Browse for themes and select theme.json.",
    "Create four report pages using the blueprint: Executive Overview, Regional Deep Dive, Product and Channel, and Plan vs Actual. Set page size to 16:9.",
    "Add slicers for Year, Region, Category, Channel, and Segment on the Executive Overview page, then use Format > Edit interactions so each slicer filters the visuals you want.",
    "Format cards and charts with the theme colors, add clear titles and units, and use conditional formatting for Target Attainment % (green at or above 100%, amber from 95% to 100%, red below 95%).",
    "Save the report as Regional_Sales_Performance.pbix. Export a PDF for stakeholders or publish it to the Power BI Service from Home > Publish.",
]

THEME: dict[str, object] = {
    "name": THEME_NAME,
    "dataColors": [
        "#1F7A5C",
        "#E09A3E",
        "#3C6FA8",
        "#D2604E",
        "#7A5EA6",
        "#3D8B6D",
        "#8B9A93",
    ],
    "foreground": "#1B2B25",
    "foregroundNeutralSecondary": "#667A72",
    "background": "#FFFFFF",
    "backgroundLight": "#F3F5F1",
    "backgroundNeutral": "#E7ECE8",
    "tableAccent": "#1F7A5C",
    "good": "#1F7A5C",
    "neutral": "#E09A3E",
    "bad": "#C85447",
    "textClasses": {
        "title": {"fontFace": "Segoe UI Semibold", "fontSize": 14, "color": "#16241F"},
        "header": {"fontFace": "Segoe UI Semibold", "fontSize": 12, "color": "#16241F"},
        "label": {"fontFace": "Segoe UI", "fontSize": 10, "color": "#40534B"},
        "callout": {"fontFace": "Segoe UI Semibold", "fontSize": 24, "color": "#16241F"},
    },
    "visualStyles": {
        "*": {
            "*": {
                "background": [{"show": True, "color": {"solid": {"color": "#FFFFFF"}}, "transparency": 0}],
                "border": [{"show": True, "color": {"solid": {"color": "#DFE6E0"}}, "radius": 8}],
                "title": [
                    {
                        "show": True,
                        "fontColor": {"solid": {"color": "#16241F"}},
                        "fontSize": 12,
                        "fontFamily": "Segoe UI Semibold",
                        "alignment": "left",
                    }
                ],
            }
        }
    },
}
