"""Run exploratory data analysis and export dashboard data, figures, and report."""

from __future__ import annotations

import calendar
import json
from datetime import datetime, timezone
from typing import Any

import matplotlib

matplotlib.use("Agg")

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from matplotlib.ticker import FuncFormatter

from paths import (
    CLEANED_SALES,
    FIGURES_DIR,
    OVERVIEW_FILE,
    QUALITY_FILE,
    REPORT_FILE,
    TARGETS_FILE,
    ensure_dirs,
)
# Brand palette -------------------------------------------------------------
INK = "#16241F"
INK_SOFT = "#40534B"
MUTED = "#667A72"
GRID = "#E3EAE5"
PAPER = "#FCFDFC"
WHITE = "#FFFFFF"
GREEN = "#1F7A5C"
GREEN_DARK = "#124C3A"
GREEN_LIGHT = "#DCEDE4"
AMBER = "#E09A3E"
CORAL = "#C85447"
BLUE = "#3C6FA8"
PURPLE = "#7A5EA6"

REGION_COLORS = {
    "West": "#1F7A5C",
    "Southeast": "#E09A3E",
    "Northeast": "#3C6FA8",
    "Midwest": "#7A5EA6",
    "Southwest": "#C85447",
}
CATEGORY_ORDER = ["Electronics", "Furniture", "Office Supplies", "Apparel", "Accessories"]
CATEGORY_COLORS = {
    "Electronics": "#3C6FA8",
    "Furniture": "#E09A3E",
    "Office Supplies": "#3D8B6D",
    "Apparel": "#7A5EA6",
    "Accessories": "#C85447",
}
CHANNEL_ORDER = ["Online", "Retail Store", "Partner", "Direct Sales"]
CHANNEL_COLORS = {
    "Online": "#1F7A5C",
    "Retail Store": "#3C6FA8",
    "Partner": "#E09A3E",
    "Direct Sales": "#7A5EA6",
}


# ---------------------------------------------------------------------------
# Formatting helpers
# ---------------------------------------------------------------------------


def money_short(value: float) -> str:
    value = float(value)
    sign = "-" if value < 0 else ""
    value = abs(value)
    if value >= 1_000_000:
        return f"{sign}${value / 1_000_000:.2f}M"
    if value >= 1_000:
        return f"{sign}${value / 1_000:.0f}K"
    return f"{sign}${value:,.0f}"


def money_full(value: float) -> str:
    return f"${float(value):,.0f}"


def pct(value: float | None, digits: int = 1) -> str:
    if value is None:
        return "-"
    return f"{float(value) * 100:.{digits}f}%"


def signed_pct(value: float | None, digits: int = 1) -> str:
    if value is None:
        return "-"
    return f"{float(value) * 100:+.{digits}f}%"


def _num(value: float, digits: int = 2) -> float:
    return round(float(value), digits)


# ---------------------------------------------------------------------------
# Summary calculations
# ---------------------------------------------------------------------------


def _core_metrics(frame: pd.DataFrame) -> dict[str, Any]:
    revenue = float(frame["revenue"].sum())
    profit = float(frame["profit"].sum())
    gross = float(frame["gross_sales"].sum())
    orders = int(frame["order_id"].nunique())
    units = int(frame["quantity"].sum())
    return {
        "revenue": _num(revenue),
        "profit": _num(profit),
        "margin": _num(profit / revenue if revenue else 0.0, 4),
        "orders": orders,
        "units": units,
        "aov": _num(revenue / orders if orders else 0.0),
        "discount_rate": _num(
            float(frame["discount_amount"].sum()) / gross if gross else 0.0, 4
        ),
    }


def _build_summary(clean: pd.DataFrame, targets: pd.DataFrame) -> dict[str, Any]:
    overall_core = _core_metrics(clean)
    total_target = float(targets["target_revenue"].sum())
    overall = {
        **overall_core,
        "target": _num(total_target),
        "attainment": _num(overall_core["revenue"] / total_target if total_target else 0.0, 4),
    }

    # By year ---------------------------------------------------------------
    year_rows = []
    year_groups = {int(year): frame for year, frame in clean.groupby("year")}
    target_by_year = targets.groupby("year")["target_revenue"].sum()
    previous_revenue: float | None = None
    for year in sorted(year_groups):
        metrics = _core_metrics(year_groups[year])
        target = float(target_by_year.get(year, 0.0))
        growth = (
            metrics["revenue"] / previous_revenue - 1
            if previous_revenue not in (None, 0)
            else None
        )
        year_rows.append(
            {
                "year": int(year),
                **metrics,
                "target": _num(target),
                "attainment": _num(metrics["revenue"] / target if target else 0.0, 4),
                "growth": _num(growth, 4) if growth is not None else None,
            }
        )
        previous_revenue = metrics["revenue"]

    latest_year = int(max(year_groups))
    previous_year = latest_year - 1
    year_pivot = clean.pivot_table(index="region", columns="year", values="revenue", aggfunc="sum").fillna(0.0)
    target_by_region = targets.groupby("region")["target_revenue"].sum()
    total_revenue = overall["revenue"]

    # By region -------------------------------------------------------------
    region_rows = []
    for region, frame in clean.groupby("region"):
        metrics = _core_metrics(frame)
        target = float(target_by_region.get(region, 0.0))
        growth_latest = None
        if previous_year in year_pivot.columns and latest_year in year_pivot.columns:
            prev_val = float(year_pivot.loc[region, previous_year])
            if prev_val:
                growth_latest = _num(float(year_pivot.loc[region, latest_year]) / prev_val - 1, 4)
        region_rows.append(
            {
                "region": str(region),
                **metrics,
                "share": _num(metrics["revenue"] / total_revenue if total_revenue else 0.0, 4),
                "target": _num(target),
                "attainment": _num(metrics["revenue"] / target if target else 0.0, 4),
                "growth_latest": growth_latest,
            }
        )
    region_rows.sort(key=lambda row: row["revenue"], reverse=True)

    # By category -----------------------------------------------------------
    category_rows = []
    for category, frame in clean.groupby("category"):
        metrics = _core_metrics(frame)
        category_rows.append(
            {
                "category": str(category),
                **metrics,
                "share": _num(metrics["revenue"] / total_revenue if total_revenue else 0.0, 4),
            }
        )
    category_rows.sort(key=lambda row: row["revenue"], reverse=True)

    # By channel ------------------------------------------------------------
    channel_rows = []
    for channel, frame in clean.groupby("channel"):
        metrics = _core_metrics(frame)
        channel_rows.append(
            {
                "channel": str(channel),
                **metrics,
                "share": _num(metrics["revenue"] / total_revenue if total_revenue else 0.0, 4),
            }
        )
    channel_rows.sort(key=lambda row: row["revenue"], reverse=True)

    # Monthly series --------------------------------------------------------
    monthly_actual = (
        clean.groupby("order_month")
        .agg(
            revenue=("revenue", "sum"),
            profit=("profit", "sum"),
            orders=("order_id", "nunique"),
        )
        .reset_index()
    )
    monthly_targets = (
        targets.groupby("period")["target_revenue"].sum().rename("target").reset_index()
    )
    monthly_merged = monthly_actual.merge(
        monthly_targets, left_on="order_month", right_on="period", how="left"
    ).fillna({"target": 0.0})
    monthly_rows = []
    for row in monthly_merged.sort_values("order_month").itertuples():
        revenue = float(row.revenue)
        target = float(row.target)
        monthly_rows.append(
            {
                "ym": str(row.order_month),
                "revenue": _num(revenue),
                "profit": _num(float(row.profit)),
                "orders": int(row.orders),
                "target": _num(target),
                "attainment": _num(revenue / target if target else 0.0, 4),
            }
        )

    # Region-year target attainment ----------------------------------------
    actual_region_year = (
        clean.groupby(["region", "year"])["revenue"].sum().rename("revenue").reset_index()
    )
    target_region_year = (
        targets.groupby(["region", "year"])["target_revenue"].sum().rename("target").reset_index()
    )
    attainment_rows = []
    for row in actual_region_year.merge(target_region_year, on=["region", "year"]).sort_values(
        ["region", "year"]
    ).itertuples():
        revenue = float(row.revenue)
        target = float(row.target)
        attainment_rows.append(
            {
                "region": str(row.region),
                "year": int(row.year),
                "revenue": _num(revenue),
                "target": _num(target),
                "attainment": _num(revenue / target if target else 0.0, 4),
            }
        )

    return {
        "overall": overall,
        "by_year": year_rows,
        "by_region": region_rows,
        "by_category": category_rows,
        "by_channel": channel_rows,
        "monthly": monthly_rows,
        "target_region_year": attainment_rows,
    }


# ---------------------------------------------------------------------------
# Narrative: findings, recommendations, captions
# ---------------------------------------------------------------------------


def _build_findings(
    clean: pd.DataFrame, summary: dict[str, Any], quality: dict[str, Any]
) -> list[dict[str, str]]:
    overall = summary["overall"]
    years = summary["by_year"]
    regions = summary["by_region"]
    categories = summary["by_category"]
    channels = summary["by_channel"]
    region_year = summary["target_region_year"]

    first, last = years[0], years[-1]
    periods = max(1, len(years) - 1)
    cagr = (last["revenue"] / first["revenue"]) ** (1 / periods) - 1 if first["revenue"] else 0.0
    growth_years = [row for row in years[1:] if row["growth"] is not None]
    best_growth_year = max(growth_years, key=lambda row: row["growth"]) if growth_years else last

    top_region = regions[0]
    growth_regions = [row for row in regions if row["growth_latest"] is not None]
    fastest_region = max(growth_regions, key=lambda row: row["growth_latest"]) if growth_regions else None
    slowest_region = min(growth_regions, key=lambda row: row["growth_latest"]) if growth_regions else None

    southwest = next((row for row in regions if row["region"] == "Southwest"), regions[-1])
    southwest_years = [row for row in region_year if row["region"] == southwest["region"]]
    southwest_met = sum(1 for row in southwest_years if row["attainment"] >= 0.999)
    southwest_latest = next(
        (row for row in southwest_years if row["year"] == last["year"]),
        southwest_years[-1] if southwest_years else None,
    )
    met_plans = sum(1 for row in region_year if row["attainment"] >= 0.999)

    top_category = categories[0]
    best_margin_category = max(categories, key=lambda row: row["margin"])
    top_channel = channels[0]
    best_margin_channel = max(channels, key=lambda row: row["margin"])

    month_revenue = clean.groupby("month")["revenue"].sum()
    month_share = month_revenue / month_revenue.sum()
    november_december = float(month_share.loc[11] + month_share.loc[12])
    q4_share = float(month_share.loc[10] + month_share.loc[11] + month_share.loc[12])
    peak_month = calendar.month_name[int(month_revenue.idxmax())]

    findings: list[dict[str, str]] = []

    findings.append(
        {
            "title": "Revenue compounds steadily across four years",
            "metric": f"{cagr * 100:.1f}% CAGR",
            "body": (
                f"Net revenue rose from {money_short(first['revenue'])} in FY{first['year']} to "
                f"{money_short(last['revenue'])} in FY{last['year']}, a {pct(cagr)} compound annual "
                f"growth rate. FY{best_growth_year['year']} was the strongest growth year at "
                f"{signed_pct(best_growth_year['growth'])}. Overall target attainment is "
                f"{pct(overall['attainment'])}."
            ),
            "tone": "positive" if cagr >= 0 else "warning",
        }
    )

    if fastest_region is not None:
        if fastest_region["growth_latest"] >= 0:
            momentum_title = f"{top_region['region']} leads scale; {fastest_region['region']} adds momentum"
            momentum_body = (
                f"{top_region['region']} is the largest region at {money_short(top_region['revenue'])}, "
                f"{pct(top_region['share'])} of total revenue. In FY{last['year']}, "
                f"{fastest_region['region']} posts the fastest regional growth at "
                f"{signed_pct(fastest_region['growth_latest'])} year over year."
            )
        else:
            momentum_title = f"{top_region['region']} leads scale; regional growth is uneven"
            momentum_body = (
                f"{top_region['region']} is the largest region at {money_short(top_region['revenue'])}, "
                f"{pct(top_region['share'])} of total revenue. In FY{last['year']}, the best regional "
                f"trend is {fastest_region['region']} at {signed_pct(fastest_region['growth_latest'])}."
            )
        if slowest_region is not None and slowest_region["growth_latest"] < 0:
            momentum_body += (
                f" {slowest_region['region']} declines the most at "
                f"{signed_pct(slowest_region['growth_latest'])}."
            )
        findings.append(
            {
                "title": momentum_title,
                "metric": f"{signed_pct(fastest_region['growth_latest'])} {fastest_region['region']}",
                "body": momentum_body,
                "tone": "positive" if fastest_region["growth_latest"] >= 0 else "warning",
            }
        )

    if southwest_latest is not None:
        if southwest_met == 0:
            sw_title = f"{southwest['region']} misses plan in every year"
        elif southwest_met < len(southwest_years):
            sw_title = f"{southwest['region']} trails its plan"
        else:
            sw_title = f"{southwest['region']} meets plan consistently"
        findings.append(
            {
                "title": sw_title,
                "metric": f"{pct(southwest_latest['attainment'], 0)} FY{str(southwest_latest['year'])[-2:]} attainment",
                "body": (
                    f"{southwest['region']} is the smallest region at {money_short(southwest['revenue'])}. "
                    f"It met target in {southwest_met} of {len(southwest_years)} years and reached "
                    f"{pct(southwest_latest['attainment'])} of its {money_short(southwest_latest['target'])} "
                    f"target in FY{southwest_latest['year']}. Across all regions, {met_plans} of "
                    f"{len(region_year)} region-year plans met target."
                ),
                "tone": "warning" if southwest_met < len(southwest_years) else "positive",
            }
        )

    findings.append(
        {
            "title": f"{top_category['category']} drives revenue; {best_margin_category['category']} drives margin",
            "metric": f"{pct(best_margin_category['margin'], 0)} top margin",
            "body": (
                f"{top_category['category']} contributes {pct(top_category['share'])} of revenue at a "
                f"{pct(top_category['margin'])} margin. {best_margin_category['category']} earns the "
                f"highest margin at {pct(best_margin_category['margin'])} on "
                f"{pct(best_margin_category['share'])} of revenue."
            ),
            "tone": "neutral",
        }
    )

    findings.append(
        {
            "title": f"{top_channel['channel']} wins revenue; {best_margin_channel['channel']} wins margin",
            "metric": f"{pct(best_margin_channel['margin'])} best channel margin",
            "body": (
                f"{top_channel['channel']} contributes {pct(top_channel['share'])} of revenue at a "
                f"{pct(top_channel['margin'])} margin and a {pct(top_channel['discount_rate'])} discount "
                f"rate. {best_margin_channel['channel']} earns the highest channel margin at "
                f"{pct(best_margin_channel['margin'])} on {pct(best_margin_channel['share'])} of revenue."
            ),
            "tone": "neutral",
        }
    )

    findings.append(
        {
            "title": "Q4 carries the year",
            "metric": f"{november_december * 100:.1f}% Nov-Dec revenue",
            "body": (
                f"November and December together contribute {pct(november_december)} of total revenue, "
                f"and {peak_month} is the single strongest month. Q4 accounts for {pct(q4_share)} of "
                f"annual revenue."
            ),
            "tone": "positive",
        }
    )

    return findings


def _build_recommendations(
    clean: pd.DataFrame,
    summary: dict[str, Any],
    quality: dict[str, Any],
) -> list[dict[str, str]]:
    by_region = {row["region"]: row for row in summary["by_region"]}
    by_category = {row["category"]: row for row in summary["by_category"]}
    by_channel = {row["channel"]: row for row in summary["by_channel"]}
    last_year = summary["by_year"][-1]["year"]
    west = by_region.get("West", summary["by_region"][0])
    northeast = by_region.get("Northeast", summary["by_region"][0])
    southwest = by_region.get("Southwest", summary["by_region"][-1])
    accessories = by_category.get("Accessories", summary["by_category"][-1])
    apparel = by_category.get("Apparel", summary["by_category"][-1])
    online = by_channel.get("Online", summary["by_channel"][0])
    direct = by_channel.get("Direct Sales", summary["by_channel"][-1])
    month_revenue = clean.groupby("month")["revenue"].sum()
    shares = month_revenue / month_revenue.sum()
    nov_dec = float(shares.loc[11] + shares.loc[12])

    return [
        {
            "title": "Defend the West and Northeast base",
            "body": (
                f"West ({pct(west['share'])} of revenue) and Northeast ({pct(northeast['share'])}) are "
                f"the two largest regions. Add quarterly account reviews for top customers and a win-back "
                f"plan where FY{last_year} orders softened, so the core book protects total revenue."
            ),
        },
        {
            "title": "Build a Southwest recovery plan",
            "body": (
                f"Southwest delivered {money_short(southwest['revenue'])} and reached "
                f"{pct(southwest['attainment'])} of its four-year target. Review pricing and sales "
                "coverage, set monthly recovery milestones, and shift partner investment toward "
                "categories that respond in that region."
            ),
        },
        {
            "title": "Grow margin through category attach",
            "body": (
                f"Accessories earns a {pct(accessories['margin'])} margin and Apparel earns "
                f"{pct(apparel['margin'])}, well above Furniture and Electronics. Bundle these products "
                "with large-ticket orders and set category margin goals next to revenue goals."
            ),
        },
        {
            "title": "Make channel incentives margin-aware",
            "body": (
                f"Online generates {pct(online['share'])} of revenue at a {pct(online['margin'])} margin, "
                f"while Direct Sales earns {pct(direct['margin'])}. Cap broad promotions, measure profit "
                "after discount, and route high-margin corporate and government opportunities to Direct Sales."
            ),
        },
        {
            "title": "Prepare Q4 capacity earlier",
            "body": (
                f"November and December contribute {pct(nov_dec)} of annual revenue. Lock inventory, "
                "staffing, and campaign calendars by early October, and use January retention offers to "
                "smooth the post-holiday drop."
            ),
        },
        {
            "title": "Add validation at the data source",
            "body": (
                f"The raw export had {quality['raw_rows']:,} rows and needed {quality['removed_rows']:,} "
                "rows removed plus several imputations. Add order-entry rules for required region, "
                "positive quantity, discount bounds (0-50%), and price checks against the product catalog."
            ),
        },
    ]


# ---------------------------------------------------------------------------
# Figures
# ---------------------------------------------------------------------------


def _mpl_style() -> None:
    plt.rcParams.update(
        {
            "figure.facecolor": PAPER,
            "axes.facecolor": PAPER,
            "savefig.facecolor": PAPER,
            "font.family": "DejaVu Sans",
            "font.size": 10,
            "text.color": INK,
            "axes.labelcolor": MUTED,
            "xtick.color": MUTED,
            "ytick.color": MUTED,
            "axes.edgecolor": GRID,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.spines.left": False,
            "axes.grid": True,
            "grid.color": GRID,
            "grid.linewidth": 0.8,
            "axes.axisbelow": True,
            "legend.frameon": False,
        }
    )


def _new_figure(title: str, subtitle: str) -> plt.Figure:
    fig = plt.figure(figsize=(11.2, 5.6))
    fig.text(0.045, 0.965, title, fontsize=15, fontweight="bold", color=INK, va="top")
    fig.text(0.045, 0.918, subtitle, fontsize=9, color=MUTED, va="top")
    fig.text(
        0.955,
        0.028,
        "Meridian Retail Group  |  Synthetic dataset  |  FY2023-FY2026",
        fontsize=7.2,
        color=MUTED,
        ha="right",
        va="bottom",
    )
    return fig


def _style_axis(ax: plt.Axes, grid_axis: str = "y") -> None:
    ax.grid(axis=grid_axis, color=GRID, linewidth=0.8)
    if grid_axis == "y":
        ax.grid(axis="x", visible=False)
    else:
        ax.grid(axis="y", visible=False)
    for spine in ("top", "right", "left"):
        ax.spines[spine].set_visible(False)
    ax.tick_params(axis="both", colors=MUTED, labelsize=8.5, length=0, pad=6)


def _save_figure(fig: plt.Figure, filename: str) -> None:
    fig.savefig(FIGURES_DIR / filename, dpi=150, bbox_inches="tight", pad_inches=0.22)
    plt.close(fig)


def _short_month(ym: str) -> str:
    date = pd.Timestamp(ym + "-01")
    return date.strftime("%b %Y")


def build_figures(
    clean: pd.DataFrame, targets: pd.DataFrame, summary: dict[str, Any]
) -> list[dict[str, str]]:
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    _mpl_style()
    figures: list[dict[str, str]] = []

    overall = summary["overall"]
    monthly = summary["monthly"]
    last_year_row = summary["by_year"][-1]
    latest_year = last_year_row["year"]

    # 1. Monthly trend ------------------------------------------------------
    frame = pd.DataFrame(monthly)
    dates = pd.to_datetime(frame["ym"] + "-01")
    peak_idx = int(frame["revenue"].idxmax())
    peak_label = _short_month(frame.loc[peak_idx, "ym"])
    fig = _new_figure(
        "Monthly revenue keeps pace with target",
        f"Net revenue, gross profit, and target by month. Peak month: {peak_label} at "
        f"{money_short(frame.loc[peak_idx, 'revenue'])}.",
    )
    ax = fig.add_axes([0.075, 0.17, 0.885, 0.59])
    ax.fill_between(dates, frame["revenue"], color=GREEN, alpha=0.10)
    ax.plot(dates, frame["revenue"], color=GREEN, linewidth=2.4, label="Net revenue")
    ax.plot(dates, frame["profit"], color=BLUE, linewidth=1.8, label="Gross profit")
    ax.plot(dates, frame["target"], color=AMBER, linewidth=1.8, linestyle=(0, (5, 4)), label="Target")
    ax.set_xlim(dates.iloc[0], dates.iloc[-1])
    ax.set_ylim(0, float(max(frame["revenue"].max(), frame["target"].max())) * 1.16)
    ax.xaxis.set_major_locator(mdates.MonthLocator(bymonth=[1, 7]))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b '%y"))
    ax.yaxis.set_major_formatter(
        FuncFormatter(lambda value, _: f"${value / 1_000_000:.1f}M" if value >= 1_000_000 else f"${value / 1_000:.0f}K")
    )
    _style_axis(ax, "y")
    ax.legend(loc="upper left", ncol=3, bbox_to_anchor=(0.0, 1.12), fontsize=8.5)
    fig.text(
        0.955,
        0.842,
        f"Peak month: {peak_label}  |  {money_short(frame.loc[peak_idx, 'revenue'])}",
        ha="right",
        fontsize=8.5,
        color=INK,
        fontweight="bold",
    )
    _save_figure(fig, "01_monthly_revenue_trend.png")
    figures.append(
        {
            "file": "01_monthly_revenue_trend.png",
            "title": "Monthly revenue, profit, and target",
            "caption": (
                f"Net revenue rose from {money_short(summary['by_year'][0]['revenue'])} in FY"
                f"{summary['by_year'][0]['year']} to {money_short(last_year_row['revenue'])} in "
                f"FY{latest_year}. The single strongest month was {peak_label} at "
                f"{money_short(frame.loc[peak_idx, 'revenue'])}."
            ),
        }
    )

    # 2. Regional performance ----------------------------------------------
    regions = summary["by_region"]
    region_names = [row["region"] for row in regions]
    y = np.arange(len(regions))[::-1]
    revenue_values = [row["revenue"] for row in regions]
    target_values = [row["target"] for row in regions]
    growth_values = [row["growth_latest"] if row["growth_latest"] is not None else 0.0 for row in regions]
    fastest = max(
        (row for row in regions if row["growth_latest"] is not None),
        key=lambda row: row["growth_latest"],
        default=regions[0],
    )
    top_region = regions[0]

    fig = _new_figure(
        f"{top_region['region']} leads revenue; {fastest['region']} sets the FY{latest_year} pace",
        f"Bars show net revenue, markers show target. {top_region['region']} contributes "
        f"{pct(top_region['share'])} of total revenue. Right panel: FY{latest_year} vs "
        f"FY{latest_year - 1} revenue growth.",
    )
    ax1 = fig.add_axes([0.145, 0.17, 0.47, 0.60])
    colors = [REGION_COLORS.get(name, GREEN) for name in region_names]
    ax1.barh(y, revenue_values, height=0.56, color=colors, alpha=0.92, zorder=2)
    ax1.scatter(target_values, y, marker="|", s=260, color=INK, linewidths=2.0, zorder=4)
    max_value = max(max(revenue_values), max(target_values)) * 1.38
    ax1.set_xlim(0, max_value)
    for yi, row in zip(y, regions):
        ax1.text(
            max(row["revenue"], row["target"]) + max_value * 0.02,
            yi,
            f"{money_short(row['revenue'])}  |  {pct(row['attainment'], 0)} of target",
            va="center",
            ha="left",
            fontsize=8.2,
            color=INK,
        )
    ax1.set_yticks(y, region_names)
    ax1.tick_params(axis="y", colors=INK, labelsize=9.5)
    ax1.xaxis.set_major_formatter(FuncFormatter(lambda value, _: f"${value / 1_000_000:.1f}M"))
    _style_axis(ax1, "x")
    ax1.legend(
        handles=[
            Patch(facecolor=GREEN, label="Net revenue"),
            Line2D([0], [0], marker="|", color=INK, linestyle="None", markersize=14, markeredgewidth=2, label="Target"),
        ],
        loc="upper left",
        ncol=2,
        bbox_to_anchor=(0.0, 1.10),
        fontsize=8.2,
    )

    ax2 = fig.add_axes([0.715, 0.17, 0.235, 0.60])
    bar_colors = [GREEN if value >= 0 else CORAL for value in growth_values]
    ax2.barh(y, growth_values, height=0.52, color=bar_colors, alpha=0.92, zorder=2)
    ax2.axvline(0, color=INK_SOFT, linewidth=0.8, zorder=3)
    span = max(abs(value) for value in growth_values) if growth_values else 0.1
    span = max(span, 0.06) * 1.75
    ax2.set_xlim(-span, span)
    ax2.set_yticks(y, [""] * len(regions))
    ax2.xaxis.set_major_formatter(FuncFormatter(lambda value, _: f"{value * 100:.0f}%"))
    _style_axis(ax2, "x")
    ax2.set_title(f"FY{latest_year} growth", loc="left", fontsize=9, color=INK, fontweight="bold", pad=14)
    for yi, value in zip(y, growth_values):
        ax2.text(
            value + (span * 0.04 if value >= 0 else -span * 0.04),
            yi,
            f"{value * 100:+.1f}%",
            va="center",
            ha="left" if value >= 0 else "right",
            fontsize=8.2,
            color=INK,
            fontweight="bold",
        )
    _save_figure(fig, "02_regional_performance.png")
    figures.append(
        {
            "file": "02_regional_performance.png",
            "title": "Regional revenue against target",
            "caption": (
                f"{top_region['region']} is the largest region at {money_short(top_region['revenue'])} "
                f"({pct(top_region['share'])} share, {pct(top_region['attainment'])} of target). "
                f"{fastest['region']} posts the fastest FY{latest_year} growth at "
                f"{signed_pct(fastest['growth_latest'])}."
            ),
        }
    )

    # 3. Category mix -------------------------------------------------------
    categories = summary["by_category"]
    margin_sorted = sorted(categories, key=lambda row: row["margin"])
    top_category = categories[0]
    best_margin_category = max(categories, key=lambda row: row["margin"])

    fig = _new_figure(
        f"{top_category['category']} drives revenue; {best_margin_category['category']} drives margin",
        f"Left: share of net revenue by category. Right: gross margin by category "
        f"(profit divided by revenue).",
    )
    ax1 = fig.add_axes([0.045, 0.15, 0.30, 0.68])
    wedges, _ = ax1.pie(
        [row["revenue"] for row in categories],
        colors=[CATEGORY_COLORS.get(row["category"], GREEN) for row in categories],
        startangle=90,
        counterclock=False,
        wedgeprops={"width": 0.36, "edgecolor": PAPER, "linewidth": 2.5},
    )
    ax1.text(0, 0.08, money_short(overall["revenue"]), ha="center", va="center", fontsize=16, fontweight="bold", color=INK)
    ax1.text(0, -0.13, "net revenue", ha="center", va="center", fontsize=8.5, color=MUTED)
    ax1.legend(
        wedges,
        [f"{row['category']}  {pct(row['share'])}" for row in categories],
        loc="center left",
        bbox_to_anchor=(1.02, 0.5),
        fontsize=8.5,
        labelcolor=INK,
        handlelength=1.1,
        handletextpad=0.5,
    )

    ax2 = fig.add_axes([0.685, 0.17, 0.265, 0.60])
    y2 = np.arange(len(margin_sorted))
    ax2.barh(
        y2,
        [row["margin"] for row in margin_sorted],
        height=0.55,
        color=[CATEGORY_COLORS.get(row["category"], GREEN) for row in margin_sorted],
        alpha=0.92,
        zorder=2,
    )
    ax2.set_yticks(y2, [row["category"] for row in margin_sorted])
    ax2.tick_params(axis="y", colors=INK, labelsize=9)
    max_margin = max(row["margin"] for row in margin_sorted)
    ax2.set_xlim(0, max(max_margin * 1.38, 0.2))
    ax2.xaxis.set_major_formatter(FuncFormatter(lambda value, _: f"{value * 100:.0f}%"))
    _style_axis(ax2, "x")
    ax2.set_title("Gross margin", loc="left", fontsize=9, color=INK, fontweight="bold", pad=14)
    for yi, row in zip(y2, margin_sorted):
        ax2.text(
            row["margin"] + max_margin * 0.045,
            yi,
            f"{row['margin'] * 100:.1f}%",
            va="center",
            ha="left",
            fontsize=8.5,
            color=INK,
            fontweight="bold",
        )
    _save_figure(fig, "03_category_mix.png")
    figures.append(
        {
            "file": "03_category_mix.png",
            "title": "Category revenue mix and margin",
            "caption": (
                f"{top_category['category']} contributes {pct(top_category['share'])} of revenue at a "
                f"{pct(top_category['margin'])} margin. {best_margin_category['category']} earns the "
                f"highest margin at {pct(best_margin_category['margin'])}."
            ),
        }
    )

    # 4. Channel performance ------------------------------------------------
    channels = summary["by_channel"]
    top_channel = channels[0]
    best_margin_channel = max(channels, key=lambda row: row["margin"])
    y4 = np.arange(len(channels))[::-1]

    fig = _new_figure(
        f"{top_channel['channel']} wins revenue; {best_margin_channel['channel']} wins margin",
        f"Left: net revenue and share by channel. Right: gross margin with the overall margin "
        f"line at {pct(overall['margin'])}.",
    )
    ax1 = fig.add_axes([0.12, 0.17, 0.40, 0.60])
    ax1.barh(
        y4,
        [row["revenue"] for row in channels],
        height=0.56,
        color=[CHANNEL_COLORS.get(row["channel"], GREEN) for row in channels],
        alpha=0.92,
        zorder=2,
    )
    ax1.set_yticks(y4, [row["channel"] for row in channels])
    ax1.tick_params(axis="y", colors=INK, labelsize=9.5)
    channel_max = max(row["revenue"] for row in channels) * 1.33
    ax1.set_xlim(0, channel_max)
    ax1.set_xticks([0, 400_000, 800_000, 1_200_000, 1_600_000, 2_000_000])
    ax1.xaxis.set_major_formatter(FuncFormatter(lambda value, _: f"${value / 1_000_000:.1f}M"))
    _style_axis(ax1, "x")
    for yi, row in zip(y4, channels):
        ax1.text(
            row["revenue"] + channel_max * 0.015,
            yi,
            f"{money_short(row['revenue'])}  |  {pct(row['share'])}",
            va="center",
            ha="left",
            fontsize=8.2,
            color=INK,
        )

    ax2 = fig.add_axes([0.64, 0.17, 0.31, 0.60])
    margin_values = [row["margin"] for row in channels]
    margin_min = min(margin_values)
    ax2.set_xlim(max(0.0, margin_min - 0.06), max(margin_values) + 0.055)
    ax2.axvline(overall["margin"], color=AMBER, linewidth=1.4, linestyle=(0, (4, 3)), zorder=1)
    for yi, row in zip(y4, channels):
        color = CHANNEL_COLORS.get(row["channel"], GREEN)
        ax2.plot([ax2.get_xlim()[0], row["margin"]], [yi, yi], color=color, alpha=0.35, linewidth=3.0, zorder=2)
        ax2.scatter([row["margin"]], [yi], s=76, color=color, zorder=4)
        ax2.text(
            row["margin"] + 0.004,
            yi,
            f"{row['margin'] * 100:.1f}%",
            va="center",
            ha="left",
            fontsize=8.6,
            color=INK,
            fontweight="bold",
            bbox={"facecolor": PAPER, "edgecolor": "none", "pad": 1.4},
            zorder=5,
        )
    ax2.set_yticks(y4, [""] * len(channels))
    ax2.xaxis.set_major_formatter(FuncFormatter(lambda value, _: f"{value * 100:.0f}%"))
    _style_axis(ax2, "x")
    ax2.set_title("Gross margin", loc="left", fontsize=9, color=INK, fontweight="bold", pad=14)
    ax2.text(
        overall["margin"],
        len(channels) - 0.35,
        f"Overall {pct(overall['margin'])}",
        color=AMBER,
        fontsize=7.8,
        ha="center",
        va="bottom",
        fontweight="bold",
    )
    _save_figure(fig, "04_channel_performance.png")
    figures.append(
        {
            "file": "04_channel_performance.png",
            "title": "Channel revenue and margin",
            "caption": (
                f"{top_channel['channel']} delivers {pct(top_channel['share'])} of revenue at a "
                f"{pct(top_channel['margin'])} margin, while {best_margin_channel['channel']} earns "
                f"{pct(best_margin_channel['margin'])} margin on {pct(best_margin_channel['share'])} of revenue."
            ),
        }
    )

    # 5. Region x category heatmap -----------------------------------------
    row_order = [row["region"] for row in summary["by_region"]]
    col_order = [row["category"] for row in summary["by_category"]]
    heat = clean.pivot_table(index="region", columns="category", values="revenue", aggfunc="sum")
    heat = heat.reindex(index=row_order, columns=col_order).fillna(0.0)
    cell_max = float(heat.values.max())
    max_region, max_category = np.unravel_index(int(heat.values.argmax()), heat.shape)

    fig = _new_figure(
        f"{col_order[0]} dominates the revenue mix across regions",
        f"Net revenue by region and category. The largest cell is {row_order[max_region]} / "
        f"{col_order[max_category]} at {money_short(cell_max)}.",
    )
    ax = fig.add_axes([0.12, 0.15, 0.81, 0.64])
    cmap = LinearSegmentedColormap.from_list(
        "meridian_green", ["#F1F7F3", "#C4E1D3", "#75B59B", "#2F8266", "#0F4434"]
    )
    ax.imshow(heat.values, cmap=cmap, aspect="auto")
    ax.set_xticks(np.arange(len(col_order)), col_order)
    ax.set_yticks(np.arange(len(row_order)), row_order)
    ax.tick_params(axis="both", length=0, labelsize=9.2, colors=INK, pad=8)
    ax.grid(False)
    ax.set_xticks(np.arange(-0.5, len(col_order), 1), minor=True)
    ax.set_yticks(np.arange(-0.5, len(row_order), 1), minor=True)
    ax.grid(which="minor", color=PAPER, linewidth=2.5, linestyle="-")
    ax.tick_params(which="minor", length=0)
    for spine in ax.spines.values():
        spine.set_visible(False)
    threshold = cell_max * 0.56
    for i in range(heat.shape[0]):
        for j in range(heat.shape[1]):
            value = float(heat.values[i, j])
            ax.text(
                j,
                i,
                money_short(value),
                ha="center",
                va="center",
                fontsize=9.4,
                color=WHITE if value > threshold else INK,
                fontweight="bold" if value > threshold else "normal",
            )
    fig.text(0.93, 0.86, "Darker = more revenue", ha="right", fontsize=8, color=MUTED)
    _save_figure(fig, "05_region_category_heatmap.png")
    figures.append(
        {
            "file": "05_region_category_heatmap.png",
            "title": "Revenue by region and category",
            "caption": (
                f"The largest region-category cell is {row_order[max_region]} / {col_order[max_category]} "
                f"at {money_short(cell_max)}. Darker cells show higher net revenue."
            ),
        }
    )

    # 6. Target attainment heatmap -----------------------------------------
    ty = pd.DataFrame(summary["target_region_year"])
    attr = ty.pivot_table(index="region", columns="year", values="attainment", aggfunc="first")
    attr = attr.reindex(index=row_order, columns=sorted(ty["year"].unique()))
    met_plans = int((ty["attainment"] >= 0.999).sum())
    southwest_rows = ty[ty["region"] == "Southwest"]
    southwest_met = int((southwest_rows["attainment"] >= 0.999).sum())
    vmin = min(0.88, float(attr.values.min()))
    vmax = max(1.12, float(attr.values.max()))

    fig = _new_figure(
        "Target attainment is uneven across regions and years",
        f"Net revenue divided by target for each region-year. Overall attainment is "
        f"{pct(overall['attainment'])}; {met_plans} of {len(ty)} plans met target. Southwest hit "
        f"plan in {southwest_met} of {len(southwest_rows)} years.",
    )
    ax = fig.add_axes([0.12, 0.15, 0.72, 0.64])
    cmap = LinearSegmentedColormap.from_list(
        "meridian_attain", ["#B94A3E", "#EAB2A6", "#F7F1E4", "#A8D5C0", "#1F7A5C"]
    )
    norm = TwoSlopeNorm(vmin=vmin, vcenter=1.0, vmax=vmax)
    image = ax.imshow(attr.values, cmap=cmap, norm=norm, aspect="auto")
    ax.set_xticks(np.arange(len(attr.columns)), [f"FY{year}" for year in attr.columns])
    ax.set_yticks(np.arange(len(attr.index)), list(attr.index))
    ax.tick_params(axis="both", length=0, labelsize=9.4, colors=INK, pad=8)
    ax.grid(False)
    ax.set_xticks(np.arange(-0.5, len(attr.columns), 1), minor=True)
    ax.set_yticks(np.arange(-0.5, len(attr.index), 1), minor=True)
    ax.grid(which="minor", color=PAPER, linewidth=2.5, linestyle="-")
    ax.tick_params(which="minor", length=0)
    for spine in ax.spines.values():
        spine.set_visible(False)
    for i in range(attr.shape[0]):
        for j in range(attr.shape[1]):
            value = float(attr.values[i, j])
            color = WHITE if value < vmin + (1 - vmin) * 0.45 or value > 1.095 else INK
            ax.text(j, i, f"{value * 100:.0f}%", ha="center", va="center", fontsize=10, color=color, fontweight="bold")
    cax = fig.add_axes([0.865, 0.19, 0.022, 0.56])
    colorbar = fig.colorbar(image, cax=cax, ticks=[vmin, 0.95, 1.0, 1.05, vmax])
    colorbar.outline.set_visible(False)
    colorbar.ax.tick_params(length=0, labelsize=8, colors=MUTED)
    colorbar.ax.yaxis.set_major_formatter(FuncFormatter(lambda value, _: f"{value * 100:.0f}%"))
    _save_figure(fig, "06_target_attainment.png")
    figures.append(
        {
            "file": "06_target_attainment.png",
            "title": "Target attainment by region and year",
            "caption": (
                f"{met_plans} of {len(ty)} region-year plans met or exceeded target. Southwest met "
                f"target in {southwest_met} of {len(southwest_rows)} years; green marks attainment "
                "above 100% and red marks shortfalls."
            ),
        }
    )

    # 7. Top products -------------------------------------------------------
    product_rows = []
    for (product, category), frame_group in clean.groupby(["product_name", "category"]):
        revenue = float(frame_group["revenue"].sum())
        profit = float(frame_group["profit"].sum())
        product_rows.append(
            {
                "product": str(product),
                "category": str(category),
                "revenue": revenue,
                "profit": profit,
                "units": int(frame_group["quantity"].sum()),
                "margin": profit / revenue if revenue else 0.0,
            }
        )
    product_rows.sort(key=lambda row: row["revenue"], reverse=True)
    top_products = product_rows[:10]
    y7 = np.arange(len(top_products))[::-1]
    top_product = top_products[0]

    fig = _new_figure(
        f"{top_product['product']} is the top revenue product",
        f"Top 10 products by net revenue, colored by category. Labels show net revenue and gross "
        f"margin. The top product contributes {pct(top_product['revenue'] / overall['revenue'])} of total revenue.",
    )
    ax = fig.add_axes([0.245, 0.13, 0.70, 0.67])
    ax.barh(
        y7,
        [row["revenue"] for row in top_products],
        height=0.62,
        color=[CATEGORY_COLORS.get(row["category"], GREEN) for row in top_products],
        alpha=0.92,
        zorder=2,
    )
    ax.set_yticks(y7, [row["product"] for row in top_products])
    ax.tick_params(axis="y", colors=INK, labelsize=9)
    product_max = max(row["revenue"] for row in top_products) * 1.35
    ax.set_xlim(0, product_max)
    ax.xaxis.set_major_formatter(FuncFormatter(lambda value, _: f"${value / 1_000_000:.1f}M"))
    _style_axis(ax, "x")
    for yi, row in zip(y7, top_products):
        ax.text(
            row["revenue"] + product_max * 0.015,
            yi,
            f"{money_short(row['revenue'])}  |  {row['margin'] * 100:.1f}% margin",
            va="center",
            ha="left",
            fontsize=8.2,
            color=INK,
        )
    _save_figure(fig, "07_top_products.png")
    figures.append(
        {
            "file": "07_top_products.png",
            "title": "Top products by revenue",
            "caption": (
                f"{top_product['product']} leads at {money_short(top_product['revenue'])} "
                f"({pct(top_product['revenue'] / overall['revenue'])} of total revenue) with a "
                f"{pct(top_product['margin'])} margin."
            ),
        }
    )

    return figures


def _build_products_table(clean: pd.DataFrame, top_n: int = 8) -> list[dict[str, Any]]:
    rows = []
    for (product, category), frame in clean.groupby(["product_name", "category"]):
        revenue = float(frame["revenue"].sum())
        profit = float(frame["profit"].sum())
        rows.append(
            {
                "product": str(product),
                "category": str(category),
                "revenue": _num(revenue),
                "profit": _num(profit),
                "units": int(frame["quantity"].sum()),
                "margin": _num(profit / revenue if revenue else 0.0, 4),
            }
        )
    rows.sort(key=lambda row: row["revenue"], reverse=True)
    return rows[:top_n]


# ---------------------------------------------------------------------------
# EDA report
# ---------------------------------------------------------------------------


def _table(headers: list[str], rows: list[list[str]], align: list[str] | None = None) -> str:
    align = align or ["---"] * len(headers)
    lines = ["| " + " | ".join(headers) + " |", "| " + " | ".join(align) + " |"]
    for row in rows:
        lines.append("| " + " | ".join(row) + " |")
    return "\n".join(lines)


def _build_report(
    clean: pd.DataFrame,
    targets: pd.DataFrame,
    summary: dict[str, Any],
    findings: list[dict[str, str]],
    recommendations: list[dict[str, str]],
    quality: dict[str, Any],
    figures: list[dict[str, str]],
    products: list[dict[str, Any]],
) -> str:
    overall = summary["overall"]
    years = summary["by_year"]
    latest_year = years[-1]["year"]

    lines: list[str] = []
    lines.append("# Regional Sales Performance - EDA Report")
    lines.append("")
    lines.append("**Meridian Retail Group (synthetic dataset)**  ")
    lines.append(f"**Period:** FY{years[0]['year']} to FY{latest_year}  ")
    lines.append(f"**Prepared:** {datetime.now(timezone.utc).strftime('%d %B %Y')}  ")
    lines.append("**Source:** `data/raw/regional_sales_raw.csv` (synthetic, seed 42)")
    lines.append("")
    lines.append("---")
    lines.append("")

    lines.append("## 1. Executive summary")
    lines.append("")
    lines.append(
        f"The cleaned dataset contains **{len(clean):,} order lines** from **{overall['orders']:,} orders** "
        f"across **{len(summary['by_region'])} regions**, **{len(summary['by_category'])} product categories**, "
        f"and **{len(summary['by_channel'])} sales channels** over four years. Net revenue is "
        f"**{money_short(overall['revenue'])}**, gross profit is **{money_short(overall['profit'])}**, and "
        f"gross margin is **{pct(overall['margin'])}**. Revenue reached **{pct(overall['attainment'])}** of the "
        f"**{money_short(overall['target'])}** target."
    )
    lines.append("")
    for finding in findings:
        lines.append(f"- **{finding['title']} ({finding['metric']}).** {finding['body']}")
    lines.append("")

    lines.append("## 2. Dataset and method")
    lines.append("")
    lines.append(
        "The pipeline runs four stages: (1) generate a realistic raw sales export with intentional quality "
        "issues, (2) clean and standardise it, (3) create monthly regional targets and analysis tables, and "
        "(4) compute KPIs, figures, and the Power BI star schema. The web dashboard and the Power BI kit read "
        "from the same cleaned data."
    )
    lines.append("")
    lines.append(_table(
        ["Stage", "Rows", "Notes"],
        [
            ["Raw export", f"{quality['raw_rows']:,}", f"{len(clean.columns) - 12} source fields before cleaning; includes duplicates and defects"],
            ["Removed in cleaning", f"{quality['removed_rows']:,}", "Duplicates, invalid order dates, and invalid quantities"],
            ["Cleaned analysis table", f"{quality['final_rows']:,}", f"{quality['final_columns']} columns; zero missing values"],
            ["Monthly targets", f"{len(targets):,}", "Region-month plan values used for attainment"],
        ],
        ["---", "---:", "---"],
    ))
    lines.append("")

    lines.append("## 3. Data quality and cleaning")
    lines.append("")
    lines.append(
        f"The raw export contained {quality['raw_rows']:,} rows. Cleaning removed {quality['removed_rows']:,} "
        f"rows and produced {quality['final_rows']:,} analysis-ready records with "
        f"{quality['final_columns']} columns. Every step is logged in `reports/data_quality_report.json`."
    )
    lines.append("")
    lines.append(_table(
        ["Step", "Action", "Rows affected"],
        [[step["step"], step["action"], f"{step['rows_affected']:,}"] for step in quality["steps"]],
        ["---", "---", "---:"],
    ))
    lines.append("")
    lines.append("Validation checks after cleaning:")
    lines.append("")
    for key, value in quality["checks"].items():
        label = key.replace("_", " ").capitalize()
        lines.append(f"- {label}: **{value}**")
    lines.append("")

    lines.append("## 4. KPI snapshot")
    lines.append("")
    lines.append(_table(
        ["KPI", "Value", "Definition"],
        [
            ["Net revenue", money_full(overall["revenue"]), "Gross sales minus discounts"],
            ["Gross profit", money_full(overall["profit"]), "Net revenue minus total product cost"],
            ["Gross margin", pct(overall["margin"]), "Gross profit / net revenue"],
            ["Orders", f"{overall['orders']:,}", "Distinct order IDs"],
            ["Units sold", f"{overall['units']:,}", "Sum of quantity"],
            ["Average order value", money_full(overall["aov"]), "Net revenue / orders"],
            ["Discount rate", pct(overall["discount_rate"]), "Discount amount / gross sales"],
            ["Target revenue", money_full(overall["target"]), "Sum of region-month targets"],
            ["Target attainment", pct(overall["attainment"]), "Net revenue / target revenue"],
        ],
        ["---", "---:", "---"],
    ))
    lines.append("")

    lines.append("### Performance by year")
    lines.append("")
    lines.append(_table(
        ["Year", "Net revenue", "Gross profit", "Margin", "Orders", "AOV", "Target", "Attainment", "Growth"],
        [
            [
                f"FY{row['year']}",
                money_full(row["revenue"]),
                money_full(row["profit"]),
                pct(row["margin"]),
                f"{row['orders']:,}",
                money_full(row["aov"]),
                money_short(row["target"]),
                pct(row["attainment"]),
                signed_pct(row["growth"]),
            ]
            for row in years
        ],
        ["---", "---:", "---:", "---:", "---:", "---:", "---:", "---:", "---:"],
    ))
    lines.append("")

    lines.append("## 5. Regional performance")
    lines.append("")
    lines.append(_table(
        ["Region", "Net revenue", "Share", "Gross profit", "Margin", "Orders", "Target", "Attainment", f"FY{latest_year} growth"],
        [
            [
                row["region"],
                money_full(row["revenue"]),
                pct(row["share"]),
                money_full(row["profit"]),
                pct(row["margin"]),
                f"{row['orders']:,}",
                money_short(row["target"]),
                pct(row["attainment"]),
                signed_pct(row["growth_latest"]),
            ]
            for row in summary["by_region"]
        ],
        ["---", "---:", "---:", "---:", "---:", "---:", "---:", "---:", "---:"],
    ))
    lines.append("")

    lines.append("## 6. Category and product performance")
    lines.append("")
    lines.append(_table(
        ["Category", "Net revenue", "Share", "Gross profit", "Margin", "Units"],
        [
            [
                row["category"],
                money_full(row["revenue"]),
                pct(row["share"]),
                money_full(row["profit"]),
                pct(row["margin"]),
                f"{row['units']:,}",
            ]
            for row in summary["by_category"]
        ],
        ["---", "---:", "---:", "---:", "---:", "---:"],
    ))
    lines.append("")
    lines.append("Top products by net revenue:")
    lines.append("")
    lines.append(_table(
        ["Product", "Category", "Units", "Net revenue", "Gross margin"],
        [
            [row["product"], row["category"], f"{row['units']:,}", money_full(row["revenue"]), pct(row["margin"])]
            for row in products
        ],
        ["---", "---", "---:", "---:", "---:"],
    ))
    lines.append("")

    lines.append("## 7. Channel performance")
    lines.append("")
    lines.append(_table(
        ["Channel", "Net revenue", "Share", "Gross profit", "Margin", "Orders", "Discount rate"],
        [
            [
                row["channel"],
                money_full(row["revenue"]),
                pct(row["share"]),
                money_full(row["profit"]),
                pct(row["margin"]),
                f"{row['orders']:,}",
                pct(row["discount_rate"]),
            ]
            for row in summary["by_channel"]
        ],
        ["---", "---:", "---:", "---:", "---:", "---:", "---:"],
    ))
    lines.append("")

    lines.append("## 8. Visual analysis")
    lines.append("")
    for index, figure in enumerate(figures, start=1):
        lines.append(f"### Figure {index}. {figure['title']}")
        lines.append("")
        lines.append(f"![{figure['title']}](figures/{figure['file']})")
        lines.append("")
        lines.append(figure["caption"])
        lines.append("")

    lines.append("## 9. Recommendations")
    lines.append("")
    for index, rec in enumerate(recommendations, start=1):
        lines.append(f"{index}. **{rec['title']}.** {rec['body']}")
    lines.append("")

    lines.append("## 10. Limitations")
    lines.append("")
    lines.append("- The dataset is synthetic and built for demonstration, so the absolute values are not market data.")
    lines.append(
        "- Targets are top-down annual plans split by a seasonal pattern. They are designed to test target "
        "attainment analysis, not to reproduce an audited finance plan."
    )
    lines.append(
        "- The data has no marketing spend, customer records, or competitor prices, so the analysis shows "
        "patterns and associations rather than causal effects."
    )
    lines.append(
        "- Category, channel, or segment filters need target allocation by revenue share for a fair comparison. "
        "The web dashboard does this automatically; the Power BI build guide explains the equivalent measure."
    )
    lines.append("")
    lines.append("## 11. Reproduce the analysis")
    lines.append("")
    lines.append("```bash")
    lines.append("cd backend")
    lines.append("python run_pipeline.py")
    lines.append("python -m uvicorn main:app --port 8000")
    lines.append("```")
    lines.append("")
    lines.append("Then start the frontend from `frontend` with `npm run dev` and open `http://localhost:3000`.")
    lines.append("")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Dashboard payload
# ---------------------------------------------------------------------------


def _build_overview_payload(
    clean: pd.DataFrame,
    targets: pd.DataFrame,
    summary: dict[str, Any],
    findings: list[dict[str, str]],
    recommendations: list[dict[str, str]],
    quality: dict[str, Any],
    figures: list[dict[str, str]],
    powerbi_metadata: dict[str, Any],
) -> dict[str, Any]:
    order_ids = {order_id: index + 1 for index, order_id in enumerate(sorted(clean["order_id"].unique()))}

    facts = []
    for row in clean.itertuples(index=False):
        facts.append(
            {
                "d": pd.Timestamp(row.order_date).strftime("%Y-%m-%d"),
                "o": int(order_ids[row.order_id]),
                "y": int(row.year),
                "m": int(row.month),
                "r": str(row.region),
                "c": str(row.category),
                "ch": str(row.channel),
                "s": str(row.customer_segment),
                "p": str(row.product_name),
                "q": int(row.quantity),
                "gross": _num(row.gross_sales),
                "rev": _num(row.revenue),
                "profit": _num(row.profit),
                "disc": _num(row.discount_pct, 4),
            }
        )

    target_rows = [
        {"ym": str(row.period), "r": str(row.region), "t": _num(row.target_revenue)}
        for row in targets.itertuples(index=False)
    ]
    years = sorted(int(year) for year in clean["year"].unique())

    return {
        "meta": {
            "title": "Regional Sales Performance",
            "company": "Meridian Retail Group",
            "currency": "USD",
            "source": "Synthetic dataset (seed 42)",
            "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "period": {
                "start": clean["order_date"].min().strftime("%Y-%m-%d"),
                "end": clean["order_date"].max().strftime("%Y-%m-%d"),
                "years": years,
            },
            "rows": int(len(clean)),
            "orders": int(clean["order_id"].nunique()),
            "raw_rows": int(quality["raw_rows"]),
            "removed_rows": int(quality["removed_rows"]),
            "target_note": (
                "Targets are set by region and month. When category, channel, or segment filters are active, "
                "targets are allocated by revenue share so the filtered attainment stays meaningful."
            ),
        },
        "options": {
            "years": years,
            "regions": sorted(clean["region"].unique().tolist()),
            "categories": [name for name in CATEGORY_ORDER if name in set(clean["category"])],
            "channels": [name for name in CHANNEL_ORDER if name in set(clean["channel"])],
            "segments": sorted(clean["customer_segment"].unique().tolist()),
        },
        "facts": facts,
        "targets": target_rows,
        "summary": summary,
        "findings": findings,
        "recommendations": recommendations,
        "quality": quality,
        "figures": figures,
        "powerbi": powerbi_metadata,
    }


def main() -> None:
    ensure_dirs()
    clean = pd.read_csv(CLEANED_SALES, parse_dates=["order_date", "ship_date"])
    targets = pd.read_csv(TARGETS_FILE)
    quality = json.loads(QUALITY_FILE.read_text(encoding="utf-8"))
    powerbi_metadata = json.loads((QUALITY_FILE.parent / "powerbi_metadata.json").read_text(encoding="utf-8"))

    summary = _build_summary(clean, targets)
    findings = _build_findings(clean, summary, quality)
    recommendations = _build_recommendations(clean, summary, quality)
    figures = build_figures(clean, targets, summary)
    products = _build_products_table(clean)

    report = _build_report(clean, targets, summary, findings, recommendations, quality, figures, products)
    REPORT_FILE.write_text(report, encoding="utf-8")

    payload = _build_overview_payload(
        clean, targets, summary, findings, recommendations, quality, figures, powerbi_metadata
    )
    OVERVIEW_FILE.write_text(json.dumps(payload, separators=(",", ":")), encoding="utf-8")

    print(f"Figures written : {len(figures)} -> {FIGURES_DIR}")
    print(f"EDA report      : {REPORT_FILE}")
    print(f"Dashboard data  : {OVERVIEW_FILE} ({OVERVIEW_FILE.stat().st_size / 1024:.0f} KB)")
    print(
        f"Overview        : revenue {money_short(summary['overall']['revenue'])}, "
        f"profit {money_short(summary['overall']['profit'])}, "
        f"attainment {pct(summary['overall']['attainment'])}"
    )


if __name__ == "__main__":
    main()
