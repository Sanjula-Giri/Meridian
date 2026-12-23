"""Build the Power BI star-schema CSV files, DAX file, theme, guide, and zip."""

from __future__ import annotations

import json
import zipfile
from datetime import datetime, timezone
from typing import Any

import pandas as pd

from paths import CLEANED_SALES, POWERBI_DIR, POWERBI_ZIP, REPORTS_DIR, TARGETS_FILE, ensure_dirs
from powerbi_content import (
    BUILD_STEPS,
    MEASURES,
    RELATIONSHIPS,
    REPORT_PAGES,
    TABLE_DEFS,
    THEME,
    THEME_NAME,
)

REGION_ORDER = ["West", "Southeast", "Northeast", "Midwest", "Southwest"]


def _id_map(values: list[str], prefix: str, width: int = 2) -> dict[str, str]:
    return {value: f"{prefix}{i + 1:0{width}d}" for i, value in enumerate(values)}


def build_powerbi_tables() -> dict[str, Any]:
    ensure_dirs()
    clean = pd.read_csv(CLEANED_SALES, parse_dates=["order_date", "ship_date"])
    targets = pd.read_csv(TARGETS_FILE, parse_dates=["month_start"])

    regions = sorted(clean["region"].unique().tolist())
    products = (
        clean[["product_id", "product_name", "category", "subcategory"]]
        .drop_duplicates()
        .sort_values("product_id")
        .reset_index(drop=True)
    )
    channels = sorted(clean["channel"].unique().tolist())
    segments = sorted(clean["customer_segment"].unique().tolist())
    reps = (
        clean[["sales_rep", "region"]]
        .drop_duplicates()
        .sort_values(["region", "sales_rep"])
        .reset_index(drop=True)
    )

    region_ids = _id_map(regions, "R", 1)
    channel_ids = _id_map(channels, "CH", 1)
    segment_ids = _id_map(segments, "SEG", 1)
    rep_ids = _id_map(reps["sales_rep"].tolist(), "REP", 2)

    dim_region = pd.DataFrame(
        [{"region_id": region_ids[r], "region": r} for r in regions]
    )
    dim_channel = pd.DataFrame(
        [{"channel_id": channel_ids[c], "channel": c} for c in channels]
    )
    dim_segment = pd.DataFrame(
        [{"segment_id": segment_ids[s], "segment": s} for s in segments]
    )
    dim_sales_rep = pd.DataFrame(
        [
            {"rep_id": rep_ids[row.sales_rep], "sales_rep": row.sales_rep, "home_region": row.region}
            for row in reps.itertuples()
        ]
    )

    dim_date = pd.DataFrame({"Date": pd.date_range("2023-01-01", "2026-12-31", freq="D")})
    dim_date["Year"] = dim_date["Date"].dt.year
    dim_date["Quarter"] = dim_date["Date"].dt.quarter
    dim_date["QuarterName"] = "Q" + dim_date["Quarter"].astype(str)
    dim_date["Month"] = dim_date["Date"].dt.month
    dim_date["MonthName"] = dim_date["Date"].dt.strftime("%B")
    dim_date["MonthShort"] = dim_date["Date"].dt.strftime("%b")
    dim_date["MonthStart"] = dim_date["Date"].values.astype("datetime64[M]")
    dim_date["YearMonth"] = dim_date["Date"].dt.strftime("%Y-%m")
    dim_date["YearMonthShort"] = dim_date["Date"].dt.strftime("%b %Y")
    dim_date["DayOfWeek"] = dim_date["Date"].dt.strftime("%A")

    fact_sales = clean.copy()
    fact_sales["region_id"] = fact_sales["region"].map(region_ids)
    fact_sales["channel_id"] = fact_sales["channel"].map(channel_ids)
    fact_sales["segment_id"] = fact_sales["customer_segment"].map(segment_ids)
    fact_sales["rep_id"] = fact_sales["sales_rep"].map(rep_ids)
    fact_sales["order_date"] = fact_sales["order_date"].dt.strftime("%Y-%m-%d")
    fact_sales["ship_date"] = fact_sales["ship_date"].dt.strftime("%Y-%m-%d")
    fact_sales = fact_sales[
        [
            "line_id", "order_id", "order_date", "ship_date", "ship_days",
            "product_id", "region_id", "state", "city", "channel_id",
            "segment_id", "rep_id", "quantity", "unit_price", "unit_cost",
            "discount_pct", "gross_sales", "discount_amount", "revenue",
            "total_cost", "profit", "profit_margin",
        ]
    ]

    fact_targets = targets.copy()
    fact_targets["region_id"] = fact_targets["region"].map(region_ids)
    fact_targets["month_start"] = fact_targets["month_start"].dt.strftime("%Y-%m-%d")
    fact_targets = fact_targets[["month_start", "period", "year", "month", "region_id", "target_revenue"]]

    tables: dict[str, pd.DataFrame] = {
        "fact_sales": fact_sales,
        "fact_targets": fact_targets,
        "dim_date": dim_date,
        "dim_product": products,
        "dim_region": dim_region,
        "dim_channel": dim_channel,
        "dim_segment": dim_segment,
        "dim_sales_rep": dim_sales_rep,
    }

    for name, frame in tables.items():
        frame.to_csv(POWERBI_DIR / f"{name}.csv", index=False)

    # DAX measures file --------------------------------------------------------
    dax_lines = [
        f"/* {THEME_NAME} - Power BI measures",
        "   Create a blank table named _Measures, then add each measure below.",
        "   All measures use the cleaned star schema in this folder. */",
        "",
    ]
    for measure in MEASURES:
        dax_lines.append(f"/* {measure['name']} | Format: {measure['format']} | {measure['description']} */")
        dax_lines.append(measure["dax"])
        dax_lines.append("")
    (POWERBI_DIR / "measures.dax").write_text("\n".join(dax_lines), encoding="utf-8")

    # Theme --------------------------------------------------------------------
    (POWERBI_DIR / "theme.json").write_text(json.dumps(THEME, indent=2), encoding="utf-8")

    # Guide --------------------------------------------------------------------
    guide = _build_guide(tables)
    (POWERBI_DIR / "PowerBI_Build_Guide.md").write_text(guide, encoding="utf-8")

    # Zip kit ------------------------------------------------------------------
    files_to_zip = [
        "fact_sales.csv", "fact_targets.csv", "dim_date.csv", "dim_product.csv",
        "dim_region.csv", "dim_channel.csv", "dim_segment.csv", "dim_sales_rep.csv",
        "measures.dax", "theme.json", "PowerBI_Build_Guide.md",
    ]
    with zipfile.ZipFile(POWERBI_ZIP, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for filename in files_to_zip:
            archive.write(POWERBI_DIR / filename, arcname=f"Regional_Sales_PowerBI_Kit/{filename}")
        archive.write(CLEANED_SALES, arcname="Regional_Sales_PowerBI_Kit/regional_sales_cleaned.csv")

    metadata: dict[str, Any] = {
        "theme_name": THEME_NAME,
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "tables": [
            {"name": definition["name"], "rows": int(len(tables[definition["name"]])), "grain": definition["grain"], "description": definition["description"], "columns": definition["columns"]}
            for definition in TABLE_DEFS
        ],
        "relationships": RELATIONSHIPS,
        "measures": MEASURES,
        "pages": REPORT_PAGES,
        "steps": BUILD_STEPS,
        "files": [
            {"name": "fact_sales.csv", "description": f"{len(fact_sales):,} cleaned order lines with keys and measures"},
            {"name": "fact_targets.csv", "description": f"{len(fact_targets):,} monthly targets by region"},
            {"name": "dim_date.csv", "description": f"{len(dim_date):,} calendar dates from 2023 to 2026"},
            {"name": "dim_product.csv", "description": f"{len(products)} products with category and subcategory"},
            {"name": "dim_region.csv", "description": f"{len(dim_region)} US sales regions"},
            {"name": "dim_channel.csv", "description": f"{len(dim_channel)} sales channels"},
            {"name": "dim_segment.csv", "description": f"{len(dim_segment)} customer segments"},
            {"name": "dim_sales_rep.csv", "description": f"{len(dim_sales_rep)} sales representatives"},
            {"name": "measures.dax", "description": f"{len(MEASURES)} ready-to-paste DAX measures"},
            {"name": "theme.json", "description": "Power BI report theme with the dashboard color palette"},
            {"name": "PowerBI_Build_Guide.md", "description": "Model relationships, page blueprint, and step-by-step build checklist"},
        ],
    }
    (REPORTS_DIR / "powerbi_metadata.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    return metadata


def _build_guide(tables: dict[str, pd.DataFrame]) -> str:
    lines: list[str] = []
    lines.append(f"# Power BI Build Guide - {THEME_NAME}")
    lines.append("")
    lines.append("This kit turns the cleaned regional sales dataset into an interactive Power BI report. "
                 "It contains a star schema in CSV format, a continuous date table, monthly regional targets, "
                 "DAX measures, a report theme, and a page-by-page blueprint.")
    lines.append("")
    lines.append("## 1. Files in this kit")
    lines.append("")
    lines.append("| File | Rows | Grain | Purpose |")
    lines.append("|---|---:|---|---|")
    for name, frame in tables.items():
        definition = next(d for d in TABLE_DEFS if d["name"] == name)
        lines.append(f"| `{name}.csv` | {len(frame):,} | {definition['grain']} | {definition['description']} |")
    lines.append("| `measures.dax` | - | 12 measures | DAX measures for a `_Measures` table |")
    lines.append("| `theme.json` | - | - | Power BI report theme |")
    lines.append("")
    lines.append("## 2. Model relationships")
    lines.append("")
    lines.append("Create these relationships in Model view. Dimensions sit on the one side and facts on the many side.")
    lines.append("")
    lines.append("| From (one) | To (many) | Cardinality |")
    lines.append("|---|---|---|")
    for rel in RELATIONSHIPS:
        lines.append(f"| `{rel['from']}` | `{rel['to']}` | {rel['cardinality']} |")
    lines.append("")
    lines.append("- Mark `dim_date` as the date table using `dim_date[Date]`.")
    lines.append("- Hide technical keys (`*_id`, `month_start`, `period`, `year`, `month`) from Report view.")
    lines.append("- Format `fact_sales[order_date]`, `fact_sales[ship_date]`, `fact_targets[month_start]`, and `dim_date[Date]` as Date.")
    lines.append("- Format `profit_margin` and `discount_pct` as Percentage with one decimal place.")
    lines.append("")
    lines.append("## 3. DAX measures")
    lines.append("")
    lines.append("Create a blank table named `_Measures` and add each measure below. Set the listed format string.")
    lines.append("")
    lines.append("| Measure | Format | Description |")
    lines.append("|---|---|---|")
    for measure in MEASURES:
        lines.append(f"| `{measure['name']}` | `{measure['format']}` | {measure['description']} |")
    lines.append("")
    lines.append("Full DAX is in `measures.dax`.")
    lines.append("")
    lines.append("## 4. Report pages")
    lines.append("")
    for page in REPORT_PAGES:
        lines.append(f"### {page['page']}")
        lines.append("")
        lines.append(f"Audience: {page['audience']}.")
        lines.append("")
        for visual in page["visuals"]:
            lines.append(f"- {visual}")
        lines.append("")
    lines.append("## 5. Step-by-step build checklist")
    lines.append("")
    for index, step in enumerate(BUILD_STEPS, start=1):
        lines.append(f"{index}. {step}")
    lines.append("")
    lines.append("## 6. Target note")
    lines.append("")
    lines.append("`fact_targets` is stored at region-month grain. When a report page filters by category, channel, or "
                 "segment, Power BI repeats the region-month target across the matching rows instead of scaling it. "
                 "For a fair filtered comparison, create a measure that allocates target revenue by revenue share, "
                 "or keep product and channel filters on pages that do not show target attainment. The web dashboard "
                 "allocates targets by revenue share when those filters are active.")
    lines.append("")
    lines.append("## 7. Publishing")
    lines.append("")
    lines.append("Save the report as `Regional_Sales_Performance.pbix`. Export a PDF for stakeholders from "
                 "File > Export > Export to PDF, or publish to the Power BI Service from Home > Publish. "
                 "If the CSV files move, update the data source path in Data source settings and refresh.")
    lines.append("")
    return "\n".join(lines)


def main() -> None:
    metadata = build_powerbi_tables()
    print(f"Power BI kit written to: {POWERBI_DIR}")
    for table in metadata["tables"]:
        print(f"  {table['name']:<14} {table['rows']:>6,} rows")
    print(f"  measures      {len(metadata['measures'])}")
    print(f"  zip           {POWERBI_ZIP}")


if __name__ == "__main__":
    main()
