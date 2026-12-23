"use client";

import { useMemo, type CSSProperties } from "react";

import { DonutChart, type DonutDatum } from "./DonutChart";
import { FilterBar } from "./FilterBar";
import { TrendChart } from "./TrendChart";
import {
  ALL,
  buildTargetModel,
  change,
  computeKpis,
  computeMonthly,
  filterFacts,
  growthByGroup,
  groupStats,
  productStats,
  type Filters,
} from "@/lib/analytics";
import {
  intFmt,
  moneyCompact,
  moneyFull,
  pct,
  shortCategory,
  signedPct,
  signedPp,
  yearShort,
} from "@/lib/format";
import type { Overview } from "@/lib/types";

const REGION_COLORS: Record<string, string> = {
  West: "#1F7A5C",
  Southeast: "#E09A3E",
  Northeast: "#3C6FA8",
  Midwest: "#7A5EA6",
  Southwest: "#C85447",
};

const CATEGORY_COLORS: Record<string, string> = {
  Electronics: "#3C6FA8",
  Furniture: "#E09A3E",
  "Office Supplies": "#3D8B6D",
  Apparel: "#7A5EA6",
  Accessories: "#C85447",
};

const CHANNEL_COLORS: Record<string, string> = {
  Online: "#1F7A5C",
  "Retail Store": "#3C6FA8",
  Partner: "#E09A3E",
  "Direct Sales": "#7A5EA6",
};

const FALLBACK_COLORS = ["#1F7A5C", "#E09A3E", "#3C6FA8", "#7A5EA6", "#C85447", "#3D8B6D"];

function colorFor(map: Record<string, string>, name: string, index: number): string {
  return map[name] ?? FALLBACK_COLORS[index % FALLBACK_COLORS.length];
}

function attainmentTone(attainment: number, target: number): "good" | "watch" | "bad" | "neutral" {
  if (target <= 0) return "neutral";
  if (attainment >= 0.999) return "good";
  if (attainment >= 0.95) return "watch";
  return "bad";
}

function heatCellStyle(value: number, max: number): CSSProperties {
  const intensity = max > 0 ? Math.pow(Math.min(value / max, 1), 0.62) : 0;
  const low = [237, 245, 241];
  const high = [18, 76, 58];
  const rgb = low.map((channel, index) => Math.round(channel + (high[index] - channel) * intensity));
  return {
    backgroundColor: `rgb(${rgb.join(",")})`,
    color: intensity > 0.58 ? "#ffffff" : "#17332a",
  };
}

type KpiCardProps = {
  label: string;
  value: string;
  delta: number | null;
  deltaKind: "pct" | "pp";
  note: string;
  accent: "green" | "amber" | "blue" | "purple" | "coral" | "ink";
};

function KpiCard({ label, value, delta, deltaKind, note, accent }: KpiCardProps) {
  const hasDelta = delta !== null && Number.isFinite(delta);
  const tone = !hasDelta ? "flat" : delta > 0.0005 ? "up" : delta < -0.0005 ? "down" : "flat";
  const arrow = !hasDelta ? "" : delta > 0.0005 ? "▲" : delta < -0.0005 ? "▼" : "•";
  const deltaText = deltaKind === "pp" ? signedPp(delta) : signedPct(delta);

  return (
    <article className={`kpi-card accent-${accent}`}>
      <span className="kpi-label">{label}</span>
      <strong className="kpi-value">{value}</strong>
      <div className="kpi-foot">
        {hasDelta ? (
          <span className={`delta ${tone}`}>
            {arrow} {deltaText}
          </span>
        ) : null}
        <span className="kpi-note">{note}</span>
      </div>
    </article>
  );
}

type DashboardViewProps = {
  data: Overview;
  filters: Filters;
  onFiltersChange: (filters: Filters) => void;
  onResetFilters: () => void;
};

export function DashboardView({
  data,
  filters,
  onFiltersChange,
  onResetFilters,
}: DashboardViewProps) {
  const model = useMemo(() => buildTargetModel(data.facts, data.targets), [data]);
  const baseRows = useMemo(() => filterFacts(data.facts, filters, true), [data.facts, filters]);
  const scopedRows = useMemo(() => filterFacts(data.facts, filters), [data.facts, filters]);

  const kpis = useMemo(() => computeKpis(scopedRows, model), [scopedRows, model]);
  const trend = useMemo(() => computeMonthly(scopedRows, model), [scopedRows, model]);
  const regionStats = useMemo(
    () => groupStats(scopedRows, model, (fact) => fact.r),
    [scopedRows, model],
  );
  const categoryStats = useMemo(
    () => groupStats(scopedRows, model, (fact) => fact.c),
    [scopedRows, model],
  );
  const channelStats = useMemo(
    () => groupStats(scopedRows, model, (fact) => fact.ch),
    [scopedRows, model],
  );
  const products = useMemo(() => productStats(scopedRows), [scopedRows]);

  const years = data.options.years;
  const latestYear = years[years.length - 1];
  const isAllYears = filters.year === ALL;
  const compareYear = filters.year === ALL ? latestYear : filters.year;
  const previousYear = compareYear - 1;
  const hasCompare = years.includes(previousYear);
  const targetsAllocated =
    filters.category !== ALL || filters.channel !== ALL || filters.segment !== ALL;

  const compareCurrentRows = useMemo(
    () => (hasCompare ? baseRows.filter((fact) => fact.y === compareYear) : []),
    [baseRows, compareYear, hasCompare],
  );
  const comparePreviousRows = useMemo(
    () => (hasCompare ? baseRows.filter((fact) => fact.y === previousYear) : []),
    [baseRows, previousYear, hasCompare],
  );
  const currentKpis = useMemo(
    () => computeKpis(compareCurrentRows, model),
    [compareCurrentRows, model],
  );
  const previousKpis = useMemo(
    () => computeKpis(comparePreviousRows, model),
    [comparePreviousRows, model],
  );

  const regionGrowth = useMemo(
    () =>
      hasCompare
        ? growthByGroup(compareCurrentRows, comparePreviousRows, model, (fact) => fact.r)
        : new Map<string, number | null>(),
    [hasCompare, compareCurrentRows, comparePreviousRows, model],
  );
  const channelGrowth = useMemo(
    () =>
      hasCompare
        ? growthByGroup(compareCurrentRows, comparePreviousRows, model, (fact) => fact.ch)
        : new Map<string, number | null>(),
    [hasCompare, compareCurrentRows, comparePreviousRows, model],
  );

  const deltas = hasCompare
    ? {
        revenue: change(currentKpis.revenue, previousKpis.revenue),
        profit: change(currentKpis.profit, previousKpis.profit),
        margin:
          currentKpis.revenue > 0 && previousKpis.revenue > 0
            ? currentKpis.margin - previousKpis.margin
            : null,
        orders: change(currentKpis.orders, previousKpis.orders),
        aov: change(currentKpis.aov, previousKpis.aov),
        attainment:
          currentKpis.target > 0 && previousKpis.target > 0
            ? currentKpis.attainment - previousKpis.attainment
            : null,
      }
    : { revenue: null, profit: null, margin: null, orders: null, aov: null, attainment: null };

  const compareNote = hasCompare
    ? isAllYears
      ? `${yearShort(latestYear)} vs ${yearShort(previousYear)}`
      : `vs ${yearShort(previousYear)}`
    : `No ${yearShort(previousYear)} baseline`;
  const periodNote = isAllYears ? compareNote : compareNote;
  const growthPeriod = hasCompare
    ? isAllYears
      ? `${yearShort(latestYear)} vs ${yearShort(previousYear)}`
      : `${yearShort(compareYear)} vs ${yearShort(previousYear)}`
    : "no prior year in dataset";

  const regionScale = Math.max(
    ...regionStats.map((row) => Math.max(row.revenue, row.target)),
    1,
  ) * 1.08;

  const categoryDonut: DonutDatum[] = categoryStats.map((row, index) => ({
    label: row.name,
    value: row.revenue,
    color: colorFor(CATEGORY_COLORS, row.name, index),
    meta: `${pct(row.margin)} margin · ${moneyCompact(row.profit)} profit`,
  }));

  const heatCategories = categoryStats.map((row) => row.name);
  const heatRegions = regionStats.map((row) => row.name);
  const heatCells = new Map<string, number>();
  for (const fact of scopedRows) {
    const key = `${fact.r}|${fact.c}`;
    heatCells.set(key, (heatCells.get(key) ?? 0) + fact.rev);
  }
  const heatMax = Math.max(...heatCells.values(), 1);

  const channelScale = Math.max(...channelStats.map((row) => row.revenue), 1);

  const insights = useMemo(() => {
    if (regionStats.length === 0) return [];
    const leader = regionStats[0];
    const items: { label: string; text: string }[] = [
      {
        label: "Revenue leader",
        text: `${leader.name} leads this selection with ${moneyCompact(leader.revenue)} — ${pct(
          kpis.revenue > 0 ? leader.revenue / kpis.revenue : 0,
        )} of filtered revenue.`,
      },
    ];

    const momentum = regionStats
      .map((row) => ({ name: row.name, growth: regionGrowth.get(row.name) ?? null }))
      .filter((row): row is { name: string; growth: number } => row.growth !== null)
      .sort((a, b) => b.growth - a.growth);

    if (hasCompare && momentum.length > 0) {
      const best = momentum[0];
      const worst = momentum[momentum.length - 1];
      let text = `${best.name} ${
        best.growth >= 0
          ? `grew ${signedPct(best.growth)}`
          : `held up best at ${signedPct(best.growth)}`
      } in ${yearShort(compareYear)}.`;
      if (momentum.length > 1 && worst.growth < 0) {
        text += ` ${worst.name} declined ${signedPct(worst.growth)}.`;
      }
      items.push({ label: "Momentum", text });
    } else {
      items.push({
        label: "Momentum",
        text: `Year-over-year growth is unavailable for ${yearShort(compareYear)} because the dataset starts in ${yearShort(years[0])}.`,
      });
    }

    const targetRegions = regionStats.filter((row) => row.target > 0);
    const met = targetRegions.filter((row) => row.attainment >= 0.999).length;
    if (targetRegions.length > 0 && kpis.target > 0) {
      items.push({
        label: "Target",
        text:
          targetRegions.length === 1
            ? `${targetRegions[0].name} is at ${pct(targetRegions[0].attainment)} of ${
                targetsAllocated ? "its allocated target" : "target"
              }.`
            : targetsAllocated
              ? `${met} of ${targetRegions.length} regions are at or above their allocated target; attainment is ${pct(kpis.attainment)}.`
              : `${met} of ${targetRegions.length} regions met or exceeded target; overall attainment is ${pct(kpis.attainment)}.`,
      });
    } else {
      items.push({ label: "Target", text: "No regional target is available for this selection." });
    }
    return items;
  }, [
    regionStats,
    regionGrowth,
    kpis.revenue,
    kpis.target,
    kpis.attainment,
    hasCompare,
    compareYear,
    years,
    targetsAllocated,
  ]);

  const filterBar = (
    <FilterBar
      filters={filters}
      options={data.options}
      matchedRows={scopedRows.length}
      totalRows={data.facts.length}
      targetsAllocated={targetsAllocated}
      onChange={onFiltersChange}
      onReset={onResetFilters}
    />
  );

  if (scopedRows.length === 0) {
    return (
      <div className="dashboard">
        {filterBar}
        <section className="panel">
          <div className="empty-state">
            <strong>No order lines match these filters.</strong>
            <span>Try a different year, region, or product mix.</span>
            <button type="button" className="btn btn-primary btn-sm" onClick={onResetFilters}>
              Reset filters
            </button>
          </div>
        </section>
      </div>
    );
  }

  return (
    <div className="dashboard">
      {filterBar}

      <section className="kpi-grid" aria-label="Key performance indicators">
        <KpiCard
          label="Net revenue"
          value={moneyCompact(kpis.revenue)}
          delta={deltas.revenue}
          deltaKind="pct"
          note={periodNote}
          accent="green"
        />
        <KpiCard
          label="Gross profit"
          value={moneyCompact(kpis.profit)}
          delta={deltas.profit}
          deltaKind="pct"
          note={periodNote}
          accent="amber"
        />
        <KpiCard
          label="Profit margin"
          value={pct(kpis.margin)}
          delta={deltas.margin}
          deltaKind="pp"
          note={periodNote}
          accent="blue"
        />
        <KpiCard
          label="Orders"
          value={intFmt(kpis.orders)}
          delta={deltas.orders}
          deltaKind="pct"
          note={periodNote}
          accent="purple"
        />
        <KpiCard
          label="Avg order value"
          value={moneyCompact(kpis.aov)}
          delta={deltas.aov}
          deltaKind="pct"
          note={periodNote}
          accent="coral"
        />
        <KpiCard
          label="Target attainment"
          value={kpis.target > 0 ? pct(kpis.attainment) : "—"}
          delta={deltas.attainment}
          deltaKind="pp"
          note={targetsAllocated ? "Revenue ÷ allocated target" : `Revenue ÷ target · ${periodNote}`}
          accent="ink"
        />
      </section>

      <section className="insight-strip" aria-label="Key signals">
        {insights.map((insight, index) => (
          <div className="insight" key={insight.label}>
            <span className="insight-index">{String(index + 1).padStart(2, "0")}</span>
            <div>
              <span className="insight-label">{insight.label}</span>
              <p>{insight.text}</p>
            </div>
          </div>
        ))}
      </section>

      <div className="grid-12">
        <section className="panel col-8">
          <header className="panel-head">
            <div>
              <h3>Revenue momentum</h3>
              <p>Monthly net revenue against target, with gross profit below.</p>
            </div>
            <span className="panel-tag">{trend.length} months</span>
          </header>
          <TrendChart points={trend} />
          <div className="panel-foot">
            {isAllYears ? "Full period" : yearShort(compareYear)} · {intFmt(kpis.units)} units sold at a{" "}
            {pct(kpis.discount_rate)} weighted discount rate.
            {targetsAllocated
              ? " Targets are allocated by revenue share for the active category, channel, or segment."
              : ""}
          </div>
        </section>

        <section className="panel col-4">
          <header className="panel-head">
            <div>
              <h3>Regional performance</h3>
              <p>Click a row to filter. Bars show revenue; the marker shows target.</p>
            </div>
            <span className="panel-tag">{targetsAllocated ? "allocated" : "vs target"}</span>
          </header>

          <div className="region-list">
            {regionStats.map((row, index) => {
              const selected = filters.region === row.name;
              const growth = regionGrowth.get(row.name) ?? null;
              const tone = attainmentTone(row.attainment, row.target);
              return (
                <button
                  key={row.name}
                  type="button"
                  className={`region-row ${selected ? "is-selected" : ""}`}
                  onClick={() =>
                    onFiltersChange({ ...filters, region: selected ? ALL : row.name })
                  }
                  aria-pressed={selected}
                  title={selected ? `Remove ${row.name} filter` : `Filter by ${row.name}`}
                >
                  <span className="region-rank">{String(index + 1).padStart(2, "0")}</span>
                  <span className="region-main">
                    <span className="region-line">
                      <span className="region-name">{row.name}</span>
                      <span className="region-rev">{moneyCompact(row.revenue)}</span>
                    </span>
                    <span className="region-bar" aria-hidden="true">
                      <span
                        className="region-fill"
                        style={{
                          width: `${Math.min(100, (row.revenue / regionScale) * 100)}%`,
                          backgroundColor: colorFor(REGION_COLORS, row.name, index),
                        }}
                      />
                      {row.target > 0 ? (
                        <span
                          className="region-target"
                          style={{ left: `${Math.min(100, (row.target / regionScale) * 100)}%` }}
                        />
                      ) : null}
                    </span>
                    <span className="region-sub">
                      <span>Target {moneyCompact(row.target)}</span>
                      <span className={`att-badge ${tone}`}>
                        {row.target > 0 ? `${pct(row.attainment, 0)} of target` : "No target"}
                      </span>
                      <span className={growth === null ? "flat" : growth >= 0 ? "up" : "down"}>
                        {growth === null ? "—" : `${signedPct(growth)} ${yearShort(compareYear)}`}
                      </span>
                    </span>
                  </span>
                </button>
              );
            })}
          </div>

          <div className="panel-foot">
            Growth shown: {growthPeriod}. {selectedRegionHint(filters.region)}
          </div>
        </section>

        <section className="panel col-5">
          <header className="panel-head">
            <div>
              <h3>Category mix</h3>
              <p>Net revenue share with gross margin for each category.</p>
            </div>
            <span className="panel-tag">
              {categoryStats.length === 1 ? "1 category" : `${categoryStats.length} categories`}
            </span>
          </header>
          <DonutChart
            data={categoryDonut}
            centerValue={moneyCompact(kpis.revenue)}
            centerLabel="net revenue"
          />
          <div className="panel-foot">
            {categoryStats[0]?.name ?? "The top category"} is the largest category in this selection at{" "}
            {pct(kpis.revenue > 0 ? categoryStats[0].revenue / kpis.revenue : 0)} of revenue. The highest
            margin belongs to{" "}
            {categoryStats.reduce((best, row) => (row.margin > best.margin ? row : best), categoryStats[0]).name} at{" "}
            {pct(
              categoryStats.reduce((best, row) => (row.margin > best.margin ? row : best), categoryStats[0])
                .margin,
            )}
            .
          </div>
        </section>

        <section className="panel col-7">
          <header className="panel-head">
            <div>
              <h3>Channel performance</h3>
              <p>Revenue scale and margin by route to market.</p>
            </div>
            <span className="panel-tag">
              {channelStats.length === 1 ? "1 channel" : `${channelStats.length} channels`}
            </span>
          </header>

          <div className="channel-grid">
            {channelStats.map((row, index) => {
              const growth = channelGrowth.get(row.name) ?? null;
              const color = colorFor(CHANNEL_COLORS, row.name, index);
              return (
                <article className="channel-card" key={row.name}>
                  <div className="channel-head">
                    <span className="channel-name">
                      <i className="channel-dot" style={{ backgroundColor: color }} />
                      {row.name}
                    </span>
                    <span className="share-pill">
                      {pct(kpis.revenue > 0 ? row.revenue / kpis.revenue : 0)}
                    </span>
                  </div>
                  <div className="channel-revenue">
                    {moneyCompact(row.revenue)}
                    <span>revenue</span>
                  </div>
                  <div className="bar-track" aria-hidden="true">
                    <span
                      className="bar-fill"
                      style={{
                        width: `${Math.max(3, (row.revenue / channelScale) * 100)}%`,
                        backgroundColor: color,
                      }}
                    />
                  </div>
                  <div className="channel-foot">
                    <span>
                      <strong>{pct(row.margin)}</strong> margin
                    </span>
                    <span>{intFmt(row.orders)} orders</span>
                    <span className={growth === null ? "flat" : growth >= 0 ? "up" : "down"}>
                      {growth === null ? "—" : `${signedPct(growth)} ${yearShort(compareYear)}`}
                    </span>
                  </div>
                </article>
              );
            })}
          </div>

          <div className="panel-foot">
            {intFmt(kpis.orders)} orders at a {pct(kpis.discount_rate)} weighted discount rate. Channel
            growth compares {growthPeriod}.
          </div>
        </section>

        <section className="panel col-7">
          <header className="panel-head">
            <div>
              <h3>Region × category</h3>
              <p>Net revenue heatmap. Darker cells show more revenue.</p>
            </div>
            <span className="panel-tag">net revenue</span>
          </header>

          <div className="heatmap-scroll">
            <table className="heatmap-table">
              <thead>
                <tr>
                  <th>Region</th>
                  {heatCategories.map((category) => (
                    <th key={category} title={category}>
                      {shortCategory(category)}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {heatRegions.map((region) => (
                  <tr key={region}>
                    <th scope="row">{region}</th>
                    {heatCategories.map((category) => {
                      const value = heatCells.get(`${region}|${category}`) ?? 0;
                      return (
                        <td
                          key={category}
                          style={value > 0 ? heatCellStyle(value, heatMax) : undefined}
                          title={`${region} · ${category}: ${moneyFull(value)}`}
                        >
                          {value > 0 ? moneyCompact(value) : "—"}
                        </td>
                      );
                    })}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="heatmap-legend">
            <span>Lower</span>
            <span className="heatmap-scale" aria-hidden="true" />
            <span>Higher</span>
          </div>

          <div className="panel-foot">
            The largest cell is{" "}
            {(() => {
              let bestRegion = heatRegions[0] ?? "";
              let bestCategory = heatCategories[0] ?? "";
              let bestValue = 0;
              for (const region of heatRegions) {
                for (const category of heatCategories) {
                  const value = heatCells.get(`${region}|${category}`) ?? 0;
                  if (value > bestValue) {
                    bestValue = value;
                    bestRegion = region;
                    bestCategory = category;
                  }
                }
              }
              return bestValue > 0
                ? `${bestRegion} / ${bestCategory} at ${moneyCompact(bestValue)}.`
                : "not available for this selection.";
            })()}
          </div>
        </section>

        <section className="panel col-5">
          <header className="panel-head">
            <div>
              <h3>Top products</h3>
              <p>Ranked by net revenue in the current selection.</p>
            </div>
            <span className="panel-tag">top {Math.min(7, products.length)}</span>
          </header>

          <div className="table-scroll">
            <table className="data-table products-table">
              <thead>
                <tr>
                  <th>#</th>
                  <th>Product</th>
                  <th className="num">Units</th>
                  <th className="num">Revenue</th>
                  <th className="num">Margin</th>
                </tr>
              </thead>
              <tbody>
                {products.slice(0, 7).map((product, index) => (
                  <tr key={product.name}>
                    <td className="rank-num">{String(index + 1).padStart(2, "0")}</td>
                    <td>
                      <div className="product-name">{product.name}</div>
                      <div className="product-cat">{product.category}</div>
                    </td>
                    <td className="num">{intFmt(product.units)}</td>
                    <td className="num">
                      <strong>{moneyCompact(product.revenue)}</strong>
                    </td>
                    <td className="num">{pct(product.margin)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="panel-foot">
            {products[0] ? (
              <>
                <strong>{products[0].name}</strong> leads at {moneyCompact(products[0].revenue)} with a{" "}
                {pct(products[0].margin)} margin.
              </>
            ) : (
              "No products match this selection."
            )}
          </div>
        </section>
      </div>

      <p className="dashboard-note">
        Synthetic dataset · seed 42 · {intFmt(data.meta.rows)} clean order lines from{" "}
        {intFmt(data.meta.orders)} orders. Targets are set by region and month.{" "}
        {data.meta.target_note}
      </p>
    </div>
  );
}

function selectedRegionHint(region: string): string {
  if (region === ALL) return "All regions are included.";
  return `${region} is filtered in; click the row again to include all regions.`;
}
