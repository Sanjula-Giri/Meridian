"""Profile the raw sales export and write reports/data_quality.md.

This script is read-only for data/raw. It reports field coverage, missing
values, duplicates, ranges, date quality, category values, and business-rule
checks. It never changes the raw file and never invents values.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CONFIG = ROOT / "config.yaml"

NUMERIC_FIELDS = ["quantity", "unit_price", "discount", "cost", "sales", "profit"]
DATE_FIELDS = ["order_date", "ship_date"]
CATEGORY_FIELDS = ["segment", "category", "sub_category", "sales_rep", "state", "city"]
ID_FIELDS = ["order_id", "customer_id", "product_id", "product_name"]
PAIR_COLUMNS = ["order_id", "product_id"]
TOLERANCE = 0.01


def load_config(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def md_escape(value: Any) -> str:
    text = "" if value is None else str(value)
    return text.replace("|", "\\|").replace("\n", " ")


def md_table(headers: list[str], rows: list[list[Any]]) -> str:
    lines = [
        "| " + " | ".join(md_escape(h) for h in headers) + " |",
        "| " + " | ".join("---" for _ in headers) + " |",
    ]
    for row in rows:
        lines.append("| " + " | ".join(md_escape(cell) for cell in row) + " |")
    return "\n".join(lines)


def fmt_int(value: Any) -> str:
    if value is None or pd.isna(value):
        return ""
    return f"{int(value):,}"


def fmt_num(value: Any, field: str | None = None) -> str:
    if value is None or pd.isna(value):
        return ""
    number = float(value)
    if field == "discount":
        return f"{number:.4f}"
    return f"{number:,.2f}"


def fmt_money(value: Any) -> str:
    if value is None or pd.isna(value):
        return ""
    return f"${float(value):,.2f}"


def fmt_date(value: Any) -> str:
    if value is None or pd.isna(value):
        return ""
    return pd.Timestamp(value).strftime("%Y-%m-%d")


def is_missing(series: pd.Series) -> pd.Series:
    """True for nulls and whitespace-only values."""
    text = series.astype("string").str.strip()
    return (series.isna() | text.eq("").fillna(False)).astype(bool)


def non_missing(series: pd.Series) -> pd.Series:
    return series[~is_missing(series)]


def norm_region(value: Any) -> str:
    return re.sub(r"[\s\-_]+", "", str(value).strip().lower())


def display_raw(value: str) -> str:
    """Make leading or trailing spaces visible in Markdown tables."""
    if value != value.strip():
        return json.dumps(value, ensure_ascii=False)
    return value


def display_path(path: Path, root: Path) -> str:
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return str(path)


def profile_raw(raw_path: Path, cfg: dict[str, Any], metadata: dict[str, Any] | None, config_root: Path) -> str:
    raw_text = pd.read_csv(raw_path, dtype=str, keep_default_na=False, na_values=[""], low_memory=False)
    inferred = pd.read_csv(raw_path, low_memory=False)

    mapping: dict[str, str] = dict(cfg["column_mapping"])
    expected_fields: list[str] = list(cfg["expected_fields"])
    optional_fields: list[str] = list(cfg.get("optional_fields", []))
    date_format: str = str(cfg.get("date_format", "%Y-%m-%d"))

    source_for: dict[str, str] = {}
    for src, canonical in mapping.items():
        if canonical in source_for:
            raise ValueError(f"Two source columns map to the same canonical field: {canonical}")
        source_for[canonical] = src

    missing_fields = [
        field for field in expected_fields if field not in source_for or source_for[field] not in raw_text.columns
    ]
    unmapped_raw = [col for col in raw_text.columns if col not in mapping]
    extra_fields = [
        field
        for field in optional_fields
        if field in source_for and source_for[field] in raw_text.columns
    ]
    present_fields = [
        field
        for field in expected_fields + optional_fields
        if field in source_for and source_for[field] in raw_text.columns
    ]

    raw_rows = len(raw_text)
    raw_cols = len(raw_text.columns)
    duplicate_mask = raw_text.duplicated(keep="first")
    duplicate_copies = int(duplicate_mask.sum())
    duplicate_group_rows = int(raw_text.duplicated(keep=False).sum())
    dedup_raw = raw_text.loc[~duplicate_mask].reset_index(drop=True)
    rename_map = {src: canonical for src, canonical in mapping.items() if src in raw_text.columns}
    data = dedup_raw.rename(columns=rename_map)
    rows_after_dedupe = len(data)
    rows_after_dedupe = int(rows_after_dedupe)
    remaining_dupes = int(data.duplicated().sum())

    data_source_values = sorted(non_missing(data["data_source"]).astype(str).unique().tolist()) if "data_source" in data else []
    meta_label = str(metadata.get("label", "")).upper() if metadata else ""
    is_synthetic = meta_label == "SYNTHETIC" or "SYNTHETIC" in data_source_values.upper()
    data_label = "SYNTHETIC" if is_synthetic else "UNLABELLED (treat as real or unknown until confirmed)"
    file_hash = hashlib.sha256(raw_path.read_bytes()).hexdigest()
    profile_time = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    currency = cfg["project"]["currency"]
    currency_symbol = cfg["project"]["currency_symbol"]
    fiscal_start = cfg["project"]["fiscal_year_start"]

    lines: list[str] = []
    lines.append("# Data Quality Profile: Regional Sales Performance\n")
    if is_synthetic:
        lines.append(
            "> **SYNTHETIC DATA.** This report profiles a synthetic export made by "
            "`src/generate_sample.py`. Every row has `data_source = SYNTHETIC`. "
            "It is not real company data.\n"
        )
    else:
        lines.append(
            "> **Data label not confirmed.** No synthetic label was found in the raw file or its metadata. "
            "Treat the data as unknown until its source is confirmed.\n"
        )

    overview_rows: list[list[Any]] = [
        ["Raw file", f"`{display_path(raw_path, config_root)}`"],
        ["Raw rows", fmt_int(raw_rows)],
        ["Raw columns", fmt_int(raw_cols)],
        ["Data label", data_label],
        ["`data_source` column values", ", ".join(data_source_values) if data_source_values else "(column not present)"],
        ["Currency", f"{currency} ({currency_symbol}) — assumed"],
        ["Fiscal year start", f"{fiscal_start} (month-day) — assumed"],
        ["Exact duplicate copies removed from profile counts", fmt_int(duplicate_copies)],
        ["Rows in duplicate groups", fmt_int(duplicate_group_rows)],
        ["Rows after exact duplicate removal", fmt_int(rows_after_dedupe)],
        ["SHA-256 of raw file", f"`{file_hash}`"],
        ["Profile generated at", profile_time],
    ]
    if metadata:
        overview_rows.append(["Synthetic metadata seed", str(metadata.get("seed", ""))])
        period = metadata.get("period", {})
        overview_rows.append(
            ["Synthetic period", f"{period.get('start_date', '?')} to {period.get('end_date', '?')}"]
        )
        overview_rows.append(["Synthetic file generated at", str(metadata.get("generated_at", ""))])
    lines.append(md_table(["Item", "Value"], overview_rows))
    lines.append("")

    # ------------------------------------------------------------------ fields
    lines.append("## 1. Field coverage and types\n")
    lines.append(
        f"Scope: the field table uses the **{fmt_int(rows_after_dedupe)}** rows after exact duplicate removal, "
        f"unless stated otherwise. The raw file has {fmt_int(raw_rows)} rows. "
        f"Expected fields come from `config.yaml`; source columns are mapped there.\n"
    )
    field_rows: list[list[Any]] = []
    field_dtype: dict[str, str] = {}
    for field in expected_fields + optional_fields:
        tag = "" if field in expected_fields else " (optional)"
        if field in missing_fields:
            field_rows.append([f"`{field}`{tag}", "(missing)", "-", "-", "-", "-", "-", "-"])
            continue
        src = source_for[field]
        series = data[field]
        miss = is_missing(series)
        n_missing = int(miss.sum())
        n_non_missing = int(rows_after_dedupe - n_missing)
        unique = int(non_missing(series).nunique())
        examples = list(dict.fromkeys(non_missing(series).astype(str).str.strip().tolist()))
        example_text = ", ".join(examples[:3])
        if len(example_text) > 90:
            example_text = example_text[:87] + "..."
        dtype_text = str(inferred[src].dtype) if src in inferred.columns else "missing"
        field_dtype[field] = dtype_text
        field_rows.append(
            [
                f"`{field}`{tag}",
                f"`{src}`",
                dtype_text,
                fmt_int(n_non_missing),
                fmt_int(n_missing),
                f"{n_missing / rows_after_dedupe:.2%}" if rows_after_dedupe else "0.00%",
                fmt_int(unique),
                example_text,
            ]
        )
    lines.append(
        md_table(
            ["Field", "Source column", "Inferred raw type", "Non-null", "Null", "Null %", "Unique", "Example values"],
            field_rows,
        )
    )
    lines.append("")

    lines.append("### Missing or ambiguous fields\n")
    if missing_fields:
        for field in missing_fields:
            lines.append(
                f"- **Missing required field `{field}`.** No mapped source column was found in the raw file. "
                "Add the real column name to `column_mapping` in `config.yaml`, or supply the field. "
                "**Question for approval.**"
            )
    else:
        lines.append(
            f"- **Required fields missing: none.** All {len(expected_fields)} expected fields are present and mapped."
        )
    if extra_fields:
        lines.append(
            "- **Extra descriptive fields present:** "
            + ", ".join(f"`{f}`" for f in extra_fields)
            + ". They are not part of the 18 expected fields (Q9)."
        )
    if unmapped_raw:
        lines.append(
            "- **Unmapped raw columns:** "
            + ", ".join(f"`{c}`" for c in unmapped_raw)
            + ". They are not used until a mapping is added to `config.yaml`."
        )
    else:
        lines.append("- **Unmapped raw columns:** none. Every raw column appears in `column_mapping`.")

    # computed facts used in the ambiguous-field list
    num_cache: dict[str, pd.Series] = {}
    for field in NUMERIC_FIELDS:
        if field in data:
            num_cache[field] = pd.to_numeric(data[field], errors="coerce")
    parsed_dates: dict[str, pd.Series] = {}
    for field in DATE_FIELDS:
        if field in data:
            parsed_dates[field] = pd.to_datetime(data[field], errors="coerce", format=date_format)

    if "quantity" in num_cache:
        negative_quantity = int((num_cache["quantity"] < 0).sum())
        lines.append(
            f"- **`quantity`:** {fmt_int(negative_quantity)} negative values. Assumption: possible returns; "
            "keep and flag, do not delete without approval (Q5)."
        )
    if "cost" in data:
        missing_cost = int(is_missing(data["cost"]).sum())
        lines.append(
            f"- **`cost`:** {fmt_int(missing_cost)} missing values. Assumption: `cost` is total line cost and "
            "`profit = sales - cost`; confirm both the definition and the missing-value treatment (Q6, Q8)."
        )
    if "discount" in data:
        disc_num = num_cache.get("discount", pd.to_numeric(data["discount"], errors="coerce"))
        out_of_range = int(((disc_num < 0) | (disc_num > 1)).fillna(False).sum())
        missing_discount = int(is_missing(data["discount"]).sum())
        lines.append(
            f"- **`discount`:** {fmt_int(missing_discount)} missing, {fmt_int(out_of_range)} outside 0 to 1. "
            "Assumption: discount is a decimal fraction, not a percent (Q7, Q8)."
        )
    if "order_date" in parsed_dates:
        miss = is_missing(data["order_date"])
        invalid = (~miss) & parsed_dates["order_date"].isna()
        lines.append(
            f"- **`order_date`:** {fmt_int(int(miss.sum()))} missing and {fmt_int(int(invalid.sum()))} invalid "
            "using format `YYYY-MM-DD`. Missing or invalid order dates are quarantine candidates under the plan."
        )
    if "ship_date" in data:
        miss = is_missing(data["ship_date"])
        invalid = (~miss) & parsed_dates["ship_date"].isna()
        lines.append(
            f"- **`ship_date`:** {fmt_int(int(miss.sum()))} missing and {fmt_int(int(invalid.sum()))} invalid. "
            "The plan has no explicit rule for these; propose flagging or imputing in Phase 2 (Q8)."
        )
    if "region" in data:
        alias_keys = {
            norm_region(v) for variants in cfg["region_variants"].values() for v in variants
        }
        region_raw = data["region"]
        region_missing = is_missing(region_raw)
        region_non_missing = region_raw[~region_missing].astype(str)
        region_unmapped = int(region_non_missing.map(lambda v: norm_region(v) not in alias_keys).sum())
        lines.append(
            f"- **`region`:** {fmt_int(int(region_missing.sum()))} missing, {fmt_int(region_unmapped)} unmapped "
            "spellings after variant lookup. Missing regions are quarantine candidates; variants map through "
            "`region_variants` in `config.yaml` (Q3)."
        )
    if "sales" in data:
        q = num_cache.get("quantity", pd.to_numeric(data.get("quantity"), errors="coerce"))
        price = num_cache.get("unit_price", pd.to_numeric(data.get("unit_price"), errors="coerce"))
        disc = num_cache.get("discount", pd.to_numeric(data.get("discount"), errors="coerce"))
        sales_num = num_cache.get("sales", pd.to_numeric(data["sales"], errors="coerce"))
        checkable = q.notna() & price.notna() & disc.notna() & sales_num.notna()
        expected_sales = (q * price * (1.0 - disc)).round(2)
        diff = (sales_num - expected_sales).abs()
        mismatches = int((checkable & (diff > TOLERANCE + 1e-9)).sum())
        lines.append(
            f"- **`sales`:** {fmt_int(mismatches)} rows have a recorded value that differs from "
            "`quantity * unit_price * (1 - discount)` by more than $0.01. Phase 2 must correct, flag, or "
            "quarantine them; ask before changing values (Q12)."
        )
    lines.append("")

    # ------------------------------------------------------------- missing values
    lines.append("## 2. Missing values summary\n")
    missing_rows: list[list[Any]] = []
    any_missing = pd.Series(False, index=data.index)
    total_missing_cells = 0
    missing_counts: dict[str, int] = {}
    for field in present_fields:
        miss = is_missing(data[field])
        count = int(miss.sum())
        missing_counts[field] = count
        total_missing_cells += count
        any_missing = any_missing | miss
        if count:
            missing_rows.append([f"`{field}`", fmt_int(count), f"{count / rows_after_dedupe:.2%}"])
    rows_with_missing = int(any_missing.sum())
    if missing_rows:
        lines.append(md_table(["Field", "Missing rows", "Share of rows"], missing_rows))
        lines.append("")
    else:
        lines.append("No missing values were found in the profiled fields.\n")
    lines.append(
        f"- Total missing cells: **{fmt_int(total_missing_cells)}** across **{fmt_int(rows_with_missing)}** rows "
        f"({rows_with_missing / rows_after_dedupe:.2%} of the {fmt_int(rows_after_dedupe)} deduplicated rows)."
    )
    lines.append(
        "- Quarantine fields named in the plan: `order_date`, `region`, and `sales`. "
        f"Complete rows missing at least one of these: **{fmt_int(missing_counts.get('order_date', 0) + missing_counts.get('region', 0) + missing_counts.get('sales', 0))}** "
        "(missing-value rows only; invalid order dates are counted in section 5)."
    )
    lines.append("")

    # ------------------------------------------------------------------ duplicates
    lines.append("## 3. Duplicates and repeated keys\n")
    lines.append(
        md_table(
            ["Check", "Rows", "Note"],
            [
                ["Raw file", fmt_int(raw_rows), "Before any removal"],
                ["Exact duplicate copies", fmt_int(duplicate_copies), "Exact copies of an earlier row, all columns equal"],
                ["Rows in exact duplicate groups", fmt_int(duplicate_group_rows), "First copy plus all copies"],
                ["Rows after exact duplicate removal", fmt_int(rows_after_dedupe), "Basis for sections 1, 2, 4, 5, 6 and 7"],
                ["Exact duplicates remaining after removal", fmt_int(remaining_dupes), "Must be zero"],
            ],
        )
    )
    lines.append("")
    distinct_orders = int(non_missing(data["order_id"]).nunique()) if "order_id" in data else 0
    avg_lines = rows_after_dedupe / distinct_orders if distinct_orders else 0.0
    lines.append(
        f"- Distinct `order_id` values after dedupe: **{fmt_int(distinct_orders)}** "
        f"(average {avg_lines:.2f} lines per order). Repeated `order_id` alone is normal for multi-line orders."
    )
    if all(c in data for c in PAIR_COLUMNS):
        grouped_pairs = data.groupby(PAIR_COLUMNS, dropna=False).size()
        repeated_pairs = grouped_pairs[grouped_pairs > 1]
        differing_versions = data.drop_duplicates().groupby(PAIR_COLUMNS, dropna=False).size()
        differing_pairs = int((differing_versions > 1).sum())
        repeated_pair_count = int(len(repeated_pairs))
        repeated_pair_lines = int(repeated_pairs.sum())
        lines.append(
            f"- Repeated `order_id` + `product_id` pairs (after exact dedupe): **{fmt_int(repeated_pair_count)}** pairs "
            f"covering **{fmt_int(repeated_pair_lines)}** lines; **{fmt_int(differing_pairs)}** pairs have line values that differ."
        )
        lines.append(
            "- The plan says to **flag these pairs, not delete them**. They stay in the clean data unless you decide otherwise."
        )
        if repeated_pair_count:
            pair_table = repeated_pairs.reset_index(name="line_count").sort_values(PAIR_COLUMNS)
            example_keys = pair_table[PAIR_COLUMNS].head(5)
            examples = data.merge(example_keys, on=PAIR_COLUMNS, how="inner")
            examples = examples.sort_values(PAIR_COLUMNS + ["quantity", "sales"], kind="stable")
            example_rows: list[list[Any]] = []
            for _, row in examples.head(10).iterrows():
                pair_key = (row["order_id"], row["product_id"])
                example_rows.append(
                    [
                        row["order_id"],
                        row["product_id"],
                        fmt_int(grouped_pairs.get(pair_key, "")),
                        fmt_int(row["quantity"]),
                        fmt_num(row["discount"], "discount"),
                        fmt_money(row["sales"]),
                    ]
                )
            lines.append("")
            lines.append(md_table(
                ["order_id", "product_id", "Lines in pair", "quantity", "discount", "sales"],
                example_rows,
            ))
            lines.append("")
            lines.append("First five repeated pairs, with each line shown. All differences are visible in the line values.")
    else:
        lines.append("- Repeated `order_id` + `product_id` pairs: not checked because one of the fields is missing or unmapped.")
    lines.append("")

    # --------------------------------------------------------------- numeric ranges
    lines.append("## 4. Numeric ranges\n")
    lines.append(
        f"Values are parsed from the raw text with coercion. Invalid text counts non-blank values that are not numeric. "
        f"All counts use the {fmt_int(rows_after_dedupe)} deduplicated rows.\n"
    )
    range_rows: list[list[Any]] = []
    numeric_negative_counts: dict[str, int] = {}
    numeric_invalid_counts: dict[str, int] = {}
    numeric_missing_counts: dict[str, int] = {}
    for field in NUMERIC_FIELDS:
        if field not in data:
            continue
        raw_series = data[field]
        miss = is_missing(raw_series)
        num = pd.to_numeric(raw_series, errors="coerce")
        num_cache[field] = num
        invalid = (~miss) & num.isna()
        valid = num[~miss & num.notna()]
        negative = int((valid < 0).sum())
        numeric_negative_counts[field] = negative
        numeric_invalid_counts[field] = int(invalid.sum())
        numeric_missing_counts[field] = int(miss.sum())
        if len(valid):
            min_value = fmt_num(valid.min(), field)
            median_value = fmt_num(valid.median(), field)
            mean_value = fmt_num(valid.mean(), field)
            max_value = fmt_num(valid.max(), field)
        else:
            min_value = median_value = mean_value = max_value = ""
        range_rows.append(
            [
                f"`{field}`",
                fmt_int(len(valid)),
                fmt_int(int(invalid.sum())),
                fmt_int(int(miss.sum())),
                min_value,
                median_value,
                mean_value,
                max_value,
                fmt_int(negative),
            ]
        )
    lines.append(
        md_table(
            ["Field", "Valid", "Invalid text", "Missing", "Min", "Median", "Mean", "Max", "Negative"],
            range_rows,
        )
    )
    lines.append("")
    if "quantity" in numeric_negative_counts:
        lines.append(
            f"- **Negative values:** quantity {fmt_int(numeric_negative_counts.get('quantity', 0))}, "
            f"unit_price {fmt_int(numeric_negative_counts.get('unit_price', 0))}, "
            f"discount {fmt_int(numeric_negative_counts.get('discount', 0))}, "
            f"cost {fmt_int(numeric_negative_counts.get('cost', 0))}, "
            f"sales {fmt_int(numeric_negative_counts.get('sales', 0))}, "
            f"profit {fmt_int(numeric_negative_counts.get('profit', 0))}."
        )
        lines.append(
            "- Negative quantity lines are **possible returns**. The plan says to ask before removing them (Q5). "
            "They also make sales, cost, and usually profit negative for those rows."
        )
    if "discount" in data:
        disc = num_cache["discount"]
        outside = int(((disc < 0) | (disc > 1)).fillna(False).sum())
        lines.append(
            f"- Discount values outside 0 to 1: **{fmt_int(outside)}**. "
            f"Discount range: {fmt_num(disc.min(), 'discount')} to {fmt_num(disc.max(), 'discount')} (assumed fraction; Q7)."
        )
    lines.append(
        "- Invalid numeric text: "
        + ", ".join(f"{k} {v}" for k, v in numeric_invalid_counts.items() if v)
        + ("." if any(numeric_invalid_counts.values()) else "none in any numeric field.")
    )
    lines.append("")

    # ------------------------------------------------------------------ dates
    lines.append("## 5. Date quality\n")
    date_rows: list[list[Any]] = []
    invalid_examples: dict[str, list[str]] = {}
    for field in DATE_FIELDS:
        if field not in data:
            continue
        raw_series = data[field]
        miss = is_missing(raw_series)
        parsed = pd.to_datetime(raw_series, errors="coerce", format=date_format)
        parsed_dates[field] = parsed
        invalid = (~miss) & parsed.isna()
        valid = parsed.dropna()
        invalid_examples[field] = sorted(set(raw_series[invalid].astype(str).tolist()))
        date_rows.append(
            [
                f"`{field}`",
                fmt_int(len(valid)),
                fmt_int(int(miss.sum())),
                fmt_int(int(invalid.sum())),
                fmt_date(valid.min()) if len(valid) else "",
                fmt_date(valid.max()) if len(valid) else "",
            ]
        )
    lines.append(md_table(["Field", "Valid", "Missing", "Invalid", "Earliest", "Latest"], date_rows))
    lines.append("")
    lines.append(f"- Date format used for validation: `{date_format}` (ISO year-month-day).")
    for field, examples in invalid_examples.items():
        if examples:
            lines.append(f"- Invalid `{field}` examples: " + ", ".join(f"`{e}`" for e in examples) + ".")
    if "order_date" in parsed_dates and "ship_date" in parsed_dates:
        both_valid = parsed_dates["order_date"].notna() & parsed_dates["ship_date"].notna()
        ships_before = int((parsed_dates["ship_date"][both_valid] < parsed_dates["order_date"][both_valid]).sum())
        lead = (parsed_dates["ship_date"][both_valid] - parsed_dates["order_date"][both_valid]).dt.days
        lines.append(
            f"- Rows where `ship_date` is before `order_date`: **{fmt_int(ships_before)}**. "
            f"Lead time range on valid pairs: {fmt_int(lead.min())} to {fmt_int(lead.max())} days."
        )
    latest_order = parsed_dates.get("order_date", pd.Series(dtype="datetime64[ns]")).max()
    lines.append(
        f"- Order dates span {fmt_date(parsed_dates.get('order_date', pd.Series(dtype='datetime64[ns]')).min())} "
        f"to {fmt_date(latest_order)}. Ship dates can fall after the last order date; the date dimension must cover both ranges."
    )
    lines.append("")

    # ------------------------------------------------------------------ category values
    lines.append("## 6. Category values\n")
    lines.append("### Region spellings and mapping\n")
    if "region" in data:
        canonical_order = list(cfg["region_variants"].keys())
        alias_lookup: dict[str, str] = {}
        for canonical, variants in cfg["region_variants"].items():
            for variant in variants:
                alias_lookup[norm_region(variant)] = canonical
        region_series = data["region"]
        region_missing = is_missing(region_series)
        region_values = region_series[~region_missing].astype(str)
        region_counts = region_values.value_counts()
        region_rows: list[list[Any]] = []
        variant_rows = 0
        unmapped_rows = 0
        canonical_rows = 0
        for raw_val, count in region_counts.items():
            normalized = norm_region(raw_val)
            mapped = alias_lookup.get(normalized)
            if mapped is None:
                status = "unmapped"
                unmapped_rows += int(count)
                order_key = len(canonical_order) + 1
                status_key = 2
            elif raw_val == mapped:
                status = "canonical"
                canonical_rows += int(count)
                order_key = canonical_order.index(mapped)
                status_key = 0
            else:
                status = "variant"
                variant_rows += int(count)
                order_key = canonical_order.index(mapped)
                status_key = 1
            region_rows.append(
                (
                    order_key,
                    status_key,
                    -int(count),
                    [
                        display_raw(raw_val),
                        f"`{normalized}`",
                        mapped if mapped else "(no rule)",
                        status,
                        fmt_int(count),
                    ],
                )
            )
        region_rows.sort(key=lambda item: (item[0], item[1], item[2]))
        lines.append(md_table(
            ["Raw region value", "Normalised key", "Maps to", "Status", "Rows"],
            [item[3] for item in region_rows],
        ))
        lines.append("")
        lines.append(
            f"- Blank region values: **{fmt_int(int(region_missing.sum()))}** (not shown in the table)."
        )
        lines.append(
            f"- Region rows by status: canonical **{fmt_int(canonical_rows)}**, variant **{fmt_int(variant_rows)}**, "
            f"unmapped **{fmt_int(unmapped_rows)}**."
        )
        if unmapped_rows:
            lines.append("- Unmapped region spellings need a rule in `region_variants` (Q3).")
    else:
        lines.append("`region` is missing from the raw file, so region values cannot be profiled.")

    lines.append("\n### Value counts for category fields\n")
    for field in CATEGORY_FIELDS:
        if field not in data:
            lines.append(f"- `{field}`: missing from the raw file.")
            continue
        values = non_missing(data[field]).astype(str)
        total = len(values)
        counts = values.value_counts()
        top_n = 12 if field in {"state", "city"} else None
        shown = counts if top_n is None else counts.head(top_n)
        rows: list[list[Any]] = []
        for value, count in shown.items():
            rows.append([display_raw(value), fmt_int(count), f"{count / total:.1%}" if total else "0.0%"])
        if top_n is not None and len(counts) > top_n:
            other = int(counts.iloc[top_n:].sum())
            rows.append(["(other values)", fmt_int(other), f"{other / total:.1%}" if total else "0.0%"])
        lines.append(f"#### `{field}` ({fmt_int(counts.size)} distinct values)\n")
        lines.append(md_table(["Value", "Rows", "Share"], rows))
        lines.append("")

    lines.append("### Identifier fields (cardinality only)\n")
    id_rows: list[list[Any]] = []
    for field in ID_FIELDS:
        if field not in data:
            id_rows.append([f"`{field}`", "(missing)", "", "", ""])
            continue
        values = non_missing(data[field]).astype(str)
        counts = values.value_counts()
        if len(counts):
            top_value = counts.index[0]
            top_count = int(counts.iloc[0])
            id_rows.append(
                [
                    f"`{field}`",
                    fmt_int(values.nunique()),
                    fmt_int(int(is_missing(data[field]).sum())),
                    display_raw(top_value),
                    fmt_int(top_count),
                ]
            )
        else:
            id_rows.append([f"`{field}`", "0", fmt_int(int(is_missing(data[field]).sum())), "", ""])
    lines.append(md_table(["Field", "Distinct", "Missing", "Most common value", "Rows for most common"], id_rows))
    lines.append("")

    # ------------------------------------------------------------------ business checks
    lines.append("## 7. Business-rule checks\n")
    lines.append(
        f"Checks use the {fmt_int(rows_after_dedupe)} deduplicated rows, before any quarantine or correction. "
        f"All arithmetic uses the saved values and a tolerance of ${TOLERANCE:.2f}.\n"
    )

    if "sales" in data:
        q = num_cache.get("quantity", pd.to_numeric(data.get("quantity"), errors="coerce"))
        price = num_cache.get("unit_price", pd.to_numeric(data.get("unit_price"), errors="coerce"))
        disc = num_cache.get("discount", pd.to_numeric(data.get("discount"), errors="coerce"))
        sales = num_cache["sales"]
        checkable = q.notna() & price.notna() & disc.notna() & sales.notna()
        expected_sales = (q * price * (1.0 - disc)).round(2)
        diff = (sales - expected_sales).abs()
        mismatch = checkable & (diff > TOLERANCE + 1e-9)
        not_checkable = int((~checkable).sum())
        not_checkable_parts = []
        for name, series in [("quantity", q), ("unit_price", price), ("discount", disc), ("sales", sales)]:
            missing_count = int(series.isna().sum())
            if missing_count:
                not_checkable_parts.append(f"{name} missing: {fmt_int(missing_count)}")
        max_diff = float(diff[mismatch].max()) if int(mismatch.sum()) else 0.0
        lines.append("### Sales verification\n")
        lines.append(
            "Rule checked: `sales = quantity × unit_price × (1 - discount)`, rounded to 2 decimals.\n"
        )
        lines.append(md_table(
            ["Measure", "Value"],
            [
                ["Rows checked", fmt_int(int(checkable.sum()))],
                ["Matching rows (within tolerance)", fmt_int(int((checkable & ~mismatch).sum()))],
                ["Mismatching rows", fmt_int(int(mismatch.sum()))],
                ["Mismatch share of checked rows", f"{mismatch.sum() / checkable.sum():.2%}" if checkable.sum() else "0.00%"],
                ["Largest absolute difference", fmt_money(max_diff)],
                ["Rows not checkable", fmt_int(not_checkable)],
                ["Why not checkable", "; ".join(not_checkable_parts) if not_checkable_parts else "none"],
            ],
        ))
        lines.append("")
        if int(mismatch.sum()):
            example_cols = ["order_id", "product_id", "quantity", "unit_price", "discount", "sales", "profit"]
            examples = data.loc[mismatch, [c for c in example_cols if c in data]].copy()
            examples["expected_sales"] = expected_sales[mismatch].to_numpy()
            examples["abs_difference"] = diff[mismatch].to_numpy()
            examples = examples.sort_values("abs_difference", ascending=False).head(5)
            example_rows: list[list[Any]] = []
            for _, row in examples.iterrows():
                example_rows.append(
                    [
                        row.get("order_id", ""),
                        row.get("product_id", ""),
                        fmt_int(row["quantity"]) if not pd.isna(row["quantity"]) else "",
                        fmt_num(row["unit_price"]),
                        fmt_num(row["discount"], "discount"),
                        fmt_money(row["sales"]),
                        fmt_money(row["expected_sales"]),
                        fmt_money(row["abs_difference"]),
                    ]
                )
            lines.append("Example mismatches (largest differences first):\n")
            lines.append(md_table(
                ["order_id", "product_id", "quantity", "unit_price", "discount", "Recorded sales", "Expected sales", "Absolute difference"],
                example_rows,
            ))
            lines.append("")
            lines.append(
                "These mismatches are reported, not corrected. Phase 2 needs your decision: correct to the formula, "
                "flag, or quarantine (Q12)."
            )
        else:
            lines.append("No sales mismatches were found within the tolerance.")
        lines.append("")

    if "profit" in data:
        sales = num_cache.get("sales", pd.to_numeric(data.get("sales"), errors="coerce"))
        cost = num_cache.get("cost", pd.to_numeric(data.get("cost"), errors="coerce"))
        profit = num_cache.get("profit", pd.to_numeric(data.get("profit"), errors="coerce"))
        checkable_profit = sales.notna() & cost.notna() & profit.notna()
        expected_profit = (sales - cost).round(2)
        diff_profit = (profit - expected_profit).abs()
        mismatch_profit = checkable_profit & (diff_profit > TOLERANCE + 1e-9)
        not_checkable_profit = int((~checkable_profit).sum())
        profit_parts = []
        for name, series in [("sales", sales), ("cost", cost), ("profit", profit)]:
            missing_count = int(series.isna().sum())
            if missing_count:
                profit_parts.append(f"{name} missing: {fmt_int(missing_count)}")
        lines.append("### Profit verification\n")
        lines.append("Rule checked: `profit = sales - cost`, rounded to 2 decimals. `cost` is assumed to be total line cost (Q6).\n")
        lines.append(md_table(
            ["Measure", "Value"],
            [
                ["Rows checked", fmt_int(int(checkable_profit.sum()))],
                ["Mismatching rows", fmt_int(int(mismatch_profit.sum()))],
                ["Rows not checkable", fmt_int(not_checkable_profit)],
                ["Why not checkable", "; ".join(profit_parts) if profit_parts else "none"],
            ],
        ))
        lines.append("")
        if int(mismatch_profit.sum()):
            lines.append(
                f"{fmt_int(int(mismatch_profit.sum()))} rows do not satisfy profit = sales - cost within tolerance. "
                "They are flagged for Phase 2 (Q6, Q8, Q12)."
            )
        else:
            lines.append("No profit mismatches were found within the tolerance on checkable rows.")
        lines.append("")

    lines.append("### Recorded totals before cleaning corrections\n")
    if "sales" in data:
        sales_num = num_cache["sales"]
        profit_num = num_cache.get("profit", pd.to_numeric(data.get("profit"), errors="coerce"))
        quantity_num = num_cache.get("quantity", pd.to_numeric(data.get("quantity"), errors="coerce"))
        total_rows = [
            ["Total recorded sales", fmt_money(sales_num.sum()), f"{fmt_int(int(sales_num.notna().sum()))} rows have a sales value; includes negative return lines"],
            ["Total recorded profit", fmt_money(profit_num.sum()), f"{fmt_int(int(profit_num.notna().sum()))} rows have a profit value; includes negative return lines"],
            ["Total units (sum of quantity)", fmt_int(quantity_num.sum()), "Includes negative return quantities"],
            ["Rows with a missing sales value", fmt_int(int(sales_num.isna().sum())), "Excluded from the sales total"],
        ]
        lines.append(md_table(["Metric", "Value", "Basis"], total_rows))
        lines.append("")
        lines.append("Totals are shown as recorded in the raw data. They are not yet cleaned or reconciled and must not be used as final KPIs.")
        lines.append("")

    # ------------------------------------------------------------------ synthetic provenance
    lines.append("## 8. Synthetic provenance and injected issues\n")
    if metadata:
        counts = metadata.get("counts", {})
        provenance_rows = [
            ["Label", metadata.get("label", "")],
            ["Warning", metadata.get("warning", "")],
            ["Generator", f"`{metadata.get('generated_by', '')}`"],
            ["Seed", metadata.get("seed", "")],
            ["Period", f"{metadata.get('period', {}).get('start_date', '')} to {metadata.get('period', {}).get('end_date', '')}"],
            ["Raw rows", fmt_int(metadata.get("raw_rows", ""))],
            ["Base order lines generated", fmt_int(counts.get("base_order_lines_generated", ""))],
            ["Repeat-pair lines added", fmt_int(counts.get("repeat_pair_lines_added", ""))],
            ["Clean lines before defects", fmt_int(counts.get("clean_lines_before_defects", ""))],
            ["Exact duplicate rows appended", fmt_int(counts.get("exact_duplicate_rows_appended", ""))],
            ["Expected quarantined rows", fmt_int(counts.get("expected_quarantined_rows", ""))],
            ["Expected clean fact rows", fmt_int(counts.get("expected_clean_fact_rows", ""))],
        ]
        lines.append(md_table(["Item", "Value"], provenance_rows))
        lines.append("")
        lines.append("Planned injected issues (groups are disjoint before duplicates are appended):\n")
        defect_rows = [[key, fmt_int(value)] for key, value in metadata.get("injected_defects", {}).items()]
        lines.append(md_table(["Issue key", "Rows"], defect_rows))
        lines.append("")
        entities = metadata.get("entities", {})
        if entities:
            lines.append(
                "Synthetic entities: "
                + ", ".join(f"{key} = {fmt_int(value)}" for key, value in entities.items())
                + "."
            )
            lines.append("")
        lines.append("The numbers in sections 1 to 7 are measured from the file. Section 8 records what the generator planned to inject.")
    else:
        lines.append(
            "No synthetic metadata file was found next to the raw file. This profile does not claim that the data is synthetic."
        )
    lines.append("")

    # ------------------------------------------------------------------ questions
    lines.append("## 9. Questions for approval\n")
    lines.append(
        "These questions are tracked in `docs/assumptions.md`. The current handling is an assumption, not an approved rule.\n"
    )
    questions = cfg.get("open_questions", [])
    if questions:
        lines.append(md_table(
            ["ID", "Topic", "Question"],
            [[q.get("id", ""), q.get("topic", ""), q.get("question", "")] for q in questions],
        ))
    else:
        lines.append("No open questions are configured.")
    lines.append("")
    lines.append("## 10. Reproduce this profile\n")
    lines.append("```bash")
    lines.append("python src/generate_sample.py    # only if the synthetic raw file is missing")
    lines.append("python src/profile.py            # reads data/raw and writes reports/data_quality.md")
    lines.append("```")
    lines.append("")
    lines.append("`src/profile.py` never writes to `data/raw`.")
    lines.append("")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Profile the raw sales data into reports/data_quality.md.")
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG, help="Path to config.yaml")
    parser.add_argument("--output", type=Path, default=None, help="Override report output path")
    args = parser.parse_args(argv)

    config_path = args.config.resolve()
    config_root = config_path.parent
    cfg = load_config(config_path)

    raw_path = config_root / cfg["paths"]["raw_file"]
    if not raw_path.exists():
        raise SystemExit(
            f"Raw file not found: {raw_path}\n"
            "Run `python src/generate_sample.py` or place real data at the configured raw path."
        )
    meta_path = config_root / cfg["paths"]["raw_metadata"]
    metadata: dict[str, Any] | None = None
    if meta_path.exists():
        with meta_path.open("r", encoding="utf-8") as fh:
            metadata = json.load(fh)

    report_text = profile_raw(raw_path, cfg, metadata, config_root)

    output_path = args.output.resolve() if args.output else config_root / cfg["paths"]["data_quality_report"]
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(report_text, encoding="utf-8", newline="\n")

    print(f"Profile written: {output_path}")
    print(f"Raw file read only: {raw_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
