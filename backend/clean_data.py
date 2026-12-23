"""Clean the raw regional sales export and write the analysis-ready dataset.

Cleaning steps
    1. Remove exact duplicate records.
    2. Trim and standardise text fields.
    3. Recover missing regions from the state lookup.
    4. Parse dates; drop rows with invalid order dates and repair ship dates.
    5. Drop rows with missing, zero, or negative quantities.
    6. Impute missing prices and costs with product medians.
    7. Correct unit price outliers against each product's median price.
    8. Normalise discounts and impute missing values by category and channel.
    9. Recalculate financial fields and add calendar features.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any

import numpy as np
import pandas as pd

from generate_data import REGIONS, STATE_TO_REGION
from paths import CLEANED_SALES, QUALITY_FILE, RAW_SALES, ensure_dirs

ALLOWED_REGIONS = set(REGIONS.keys())
ALLOWED_CATEGORIES = {"Electronics", "Furniture", "Office Supplies", "Apparel", "Accessories"}
ALLOWED_CHANNELS = {"Online", "Retail Store", "Partner", "Direct Sales"}
ALLOWED_SEGMENTS = {"Consumer", "Corporate", "Small Business", "Government"}

TEXT_COLUMNS = [
    "line_id",
    "order_id",
    "region",
    "state",
    "city",
    "product_id",
    "product_name",
    "category",
    "subcategory",
    "channel",
    "customer_segment",
    "sales_rep",
]

FINAL_COLUMNS = [
    "line_id",
    "order_id",
    "order_date",
    "ship_date",
    "year",
    "quarter",
    "month",
    "month_name",
    "order_month",
    "region",
    "state",
    "city",
    "product_id",
    "product_name",
    "category",
    "subcategory",
    "channel",
    "customer_segment",
    "sales_rep",
    "quantity",
    "unit_price",
    "unit_cost",
    "discount_pct",
    "gross_sales",
    "discount_amount",
    "revenue",
    "total_cost",
    "profit",
    "profit_margin",
    "ship_days",
]


def _mode_or_median(series: pd.Series) -> float:
    clean = pd.to_numeric(series, errors="coerce").dropna()
    if clean.empty:
        return 0.0
    return float(clean.median())


def clean_sales() -> tuple[pd.DataFrame, dict[str, Any]]:
    ensure_dirs()
    raw = pd.read_csv(RAW_SALES, dtype=str, keep_default_na=False)
    raw_rows = len(raw)
    steps: list[dict[str, Any]] = []

    # 1. Exact duplicates -----------------------------------------------------
    dup_mask = raw.duplicated(keep="first")
    duplicates_removed = int(dup_mask.sum())
    df = raw.loc[~dup_mask].copy().reset_index(drop=True)
    steps.append(
        {
            "step": "Remove duplicate records",
            "action": f"Removed {duplicates_removed:,} exact duplicate rows from the export.",
            "rows_affected": duplicates_removed,
        }
    )

    # 2. Standardise text ------------------------------------------------------
    before_text = df[TEXT_COLUMNS].copy()
    for column in TEXT_COLUMNS:
        df[column] = df[column].fillna("").astype(str).str.strip()

    for column in ("region", "category", "channel", "customer_segment", "product_name"):
        df[column] = df[column].str.replace(r"\s+", " ", regex=True).str.title()
    text_rows_changed = int((df[TEXT_COLUMNS] != before_text).any(axis=1).sum())

    # 3. Recover missing regions from state -----------------------------------
    missing_region_mask = df["region"].eq("") & df["state"].isin(STATE_TO_REGION)
    region_imputed = int(missing_region_mask.sum())
    df.loc[missing_region_mask, "region"] = df.loc[missing_region_mask, "state"].map(STATE_TO_REGION)
    steps.append(
        {
            "step": "Standardise text and recover regions",
            "action": (
                f"Trimmed whitespace and normalised casing on {text_rows_changed} rows, then filled "
                f"{region_imputed} missing regions from the state-to-region lookup."
            ),
            "rows_affected": text_rows_changed + region_imputed,
        }
    )

    # 4. Dates -----------------------------------------------------------------
    df["order_date_parsed"] = pd.to_datetime(df["order_date"], errors="coerce", format="mixed")
    invalid_order_dates = int(df["order_date_parsed"].isna().sum())
    df = df.loc[df["order_date_parsed"].notna()].copy()

    df["ship_date_parsed"] = pd.to_datetime(df["ship_date"], errors="coerce", format="mixed")
    invalid_ship = (
        df["ship_date_parsed"].isna() | (df["ship_date_parsed"] < df["order_date_parsed"])
    )
    ship_repaired = int(invalid_ship.sum())
    df.loc[invalid_ship, "ship_date_parsed"] = df.loc[invalid_ship, "order_date_parsed"] + pd.Timedelta(days=3)
    steps.append(
        {
            "step": "Validate and repair dates",
            "action": (
                f"Dropped {invalid_order_dates} rows with invalid order dates and repaired "
                f"{ship_repaired} missing or impossible ship dates."
            ),
            "rows_affected": invalid_order_dates + ship_repaired,
        }
    )

    # 5. Quantity --------------------------------------------------------------
    df["quantity_num"] = pd.to_numeric(df["quantity"], errors="coerce")
    invalid_qty = df["quantity_num"].isna() | (df["quantity_num"] <= 0) | (df["quantity_num"] % 1 != 0)
    invalid_qty_count = int(invalid_qty.sum())
    df = df.loc[~invalid_qty].copy()
    df["quantity_num"] = df["quantity_num"].astype(int)
    steps.append(
        {
            "step": "Validate quantities",
            "action": f"Dropped {invalid_qty_count} rows with zero, negative, fractional, or missing quantity.",
            "rows_affected": invalid_qty_count,
        }
    )

    # 6-7. Prices and costs ----------------------------------------------------
    df["unit_price_num"] = pd.to_numeric(df["unit_price"], errors="coerce")
    df["unit_cost_num"] = pd.to_numeric(df["unit_cost"], errors="coerce")

    missing_prices = int((df["unit_price_num"].isna() | (df["unit_price_num"] <= 0)).sum())
    missing_costs = int((df["unit_cost_num"].isna() | (df["unit_cost_num"] <= 0)).sum())

    product_price_median = df.loc[df["unit_price_num"] > 0].groupby("product_id")["unit_price_num"].median()
    product_cost_median = df.loc[df["unit_cost_num"] > 0].groupby("product_id")["unit_cost_num"].median()

    bad_price = df["unit_price_num"].isna() | (df["unit_price_num"] <= 0)
    df.loc[bad_price, "unit_price_num"] = df.loc[bad_price, "product_id"].map(product_price_median)
    bad_cost = df["unit_cost_num"].isna() | (df["unit_cost_num"] <= 0)
    df.loc[bad_cost, "unit_cost_num"] = df.loc[bad_cost, "product_id"].map(product_cost_median)

    steps.append(
        {
            "step": "Impute missing prices and costs",
            "action": (
                f"Filled {missing_prices} missing unit prices and {missing_costs} missing unit costs "
                "with the median for each product."
            ),
            "rows_affected": missing_prices + missing_costs,
        }
    )

    price_median_by_product = df.groupby("product_id")["unit_price_num"].transform("median")
    price_outlier = (df["unit_price_num"] > price_median_by_product * 2.5) | (
        df["unit_price_num"] < price_median_by_product * 0.4
    )
    price_outliers = int(price_outlier.sum())
    df.loc[price_outlier, "unit_price_num"] = price_median_by_product[price_outlier]
    steps.append(
        {
            "step": "Correct price outliers",
            "action": (
                f"Replaced {price_outliers} unit prices that were more than 2.5x, or less than 0.4x, "
                "the median price for the same product."
            ),
            "rows_affected": price_outliers,
        }
    )

    # 8. Discounts -------------------------------------------------------------
    df["discount_num"] = pd.to_numeric(df["discount_pct"], errors="coerce")
    out_of_range = df["discount_num"].notna() & ((df["discount_num"] < 0) | (df["discount_num"] > 0.5))
    out_of_range_count = int(out_of_range.sum())
    df.loc[out_of_range, "discount_num"] = np.nan

    missing_discounts = int(df["discount_num"].isna().sum())
    group_median = df.loc[df["discount_num"].notna()].groupby(["category", "channel"])["discount_num"].median()
    category_median = df.loc[df["discount_num"].notna()].groupby("category")["discount_num"].median()
    overall_median = _mode_or_median(df["discount_num"])

    def fill_discount(row: pd.Series) -> float:
        key = (row["category"], row["channel"])
        if key in group_median.index:
            return float(group_median.loc[key])
        if row["category"] in category_median.index:
            return float(category_median.loc[row["category"]])
        return overall_median

    missing_mask = df["discount_num"].isna()
    if missing_mask.any():
        df.loc[missing_mask, "discount_num"] = df.loc[missing_mask].apply(fill_discount, axis=1)
    df["discount_num"] = df["discount_num"].clip(lower=0.0, upper=0.5)

    steps.append(
        {
            "step": "Normalise and impute discounts",
            "action": (
                f"Reset {out_of_range_count} discounts outside 0-50% to missing, then filled "
                f"{missing_discounts} missing discounts with the category-channel median."
            ),
            "rows_affected": out_of_range_count + missing_discounts,
        }
    )

    # Drop unresolved categories / channels if any exist ----------------------
    unknown_mask = (
        ~df["region"].isin(ALLOWED_REGIONS)
        | ~df["category"].isin(ALLOWED_CATEGORIES)
        | ~df["channel"].isin(ALLOWED_CHANNELS)
        | ~df["customer_segment"].isin(ALLOWED_SEGMENTS)
    )
    unknown_removed = int(unknown_mask.sum())
    if unknown_removed:
        df = df.loc[~unknown_mask].copy()
        steps.append(
            {
                "step": "Remove unknown categories",
                "action": f"Dropped {unknown_removed} rows with unknown region, category, channel, or segment.",
                "rows_affected": unknown_removed,
            }
        )

    # 9. Recalculate financial fields and add calendar features ---------------
    df["order_date"] = df["order_date_parsed"].dt.strftime("%Y-%m-%d")
    df["ship_date"] = df["ship_date_parsed"].dt.strftime("%Y-%m-%d")
    df["quantity"] = df["quantity_num"].astype(int)
    df["unit_price"] = df["unit_price_num"].round(2)
    df["unit_cost"] = df["unit_cost_num"].round(2)
    df["discount_pct"] = df["discount_num"].round(4)

    df["gross_sales"] = (df["quantity"] * df["unit_price"]).round(2)
    df["discount_amount"] = (df["gross_sales"] * df["discount_pct"]).round(2)
    df["revenue"] = (df["gross_sales"] - df["discount_amount"]).round(2)
    df["total_cost"] = (df["quantity"] * df["unit_cost"]).round(2)
    df["profit"] = (df["revenue"] - df["total_cost"]).round(2)
    df["profit_margin"] = np.where(df["revenue"] > 0, df["profit"] / df["revenue"], 0.0)
    df["profit_margin"] = df["profit_margin"].round(4)
    df["ship_days"] = (df["ship_date_parsed"] - df["order_date_parsed"]).dt.days.astype(int)

    df["year"] = df["order_date_parsed"].dt.year.astype(int)
    df["quarter"] = df["order_date_parsed"].dt.quarter.astype(int)
    df["month"] = df["order_date_parsed"].dt.month.astype(int)
    df["month_name"] = df["order_date_parsed"].dt.strftime("%B")
    df["order_month"] = df["order_date_parsed"].dt.strftime("%Y-%m")

    steps.append(
        {
            "step": "Recalculate financial and calendar fields",
            "action": (
                "Recomputed gross sales, discount amount, net revenue, total cost, profit, and "
                "profit margin from cleaned inputs; added year, quarter, month, and shipping days."
            ),
            "rows_affected": len(df),
        }
    )

    clean = df[FINAL_COLUMNS].copy().sort_values(["order_date", "line_id"]).reset_index(drop=True)

    checks: dict[str, Any] = {
        "missing_values": int(clean.isna().sum().sum()),
        "duplicate_line_ids": int(clean["line_id"].duplicated().sum()),
        "negative_revenue_rows": int((clean["revenue"] < 0).sum()),
        "invalid_margin_rows": int(((clean["profit_margin"] < -1) | (clean["profit_margin"] > 1)).sum()),
        "date_range": f"{clean['order_date'].min()} to {clean['order_date'].max()}",
        "unique_orders": int(clean["order_id"].nunique()),
        "unique_products": int(clean["product_id"].nunique()),
        "regions": sorted(clean["region"].unique().tolist()),
    }

    report: dict[str, Any] = {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "source_file": "data/raw/regional_sales_raw.csv",
        "output_file": "data/processed/regional_sales_cleaned.csv",
        "raw_rows": int(raw_rows),
        "raw_columns": int(len(raw.columns)),
        "removed_rows": int(raw_rows - len(clean)),
        "final_rows": int(len(clean)),
        "final_columns": int(len(clean.columns)),
        "steps": steps,
        "checks": checks,
    }
    return clean, report


def main() -> None:
    clean, report = clean_sales()
    clean.to_csv(CLEANED_SALES, index=False)
    QUALITY_FILE.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"Cleaned dataset written: {CLEANED_SALES}")
    print(f"  raw rows    : {report['raw_rows']:,}")
    print(f"  removed     : {report['removed_rows']:,}")
    print(f"  final rows  : {report['final_rows']:,}")
    print(f"  final cols  : {report['final_columns']}")
    for step in report["steps"]:
        print(f"  - {step['step']}: {step['rows_affected']:,} rows")
    print(f"  checks      : {report['checks']}")


if __name__ == "__main__":
    main()
