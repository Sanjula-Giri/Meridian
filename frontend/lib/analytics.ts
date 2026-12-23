import type { Fact, KpiCore, TargetFact } from "./types";

export const ALL = "all" as const;

export type Filters = {
  year: number | typeof ALL;
  region: string;
  category: string;
  channel: string;
  segment: string;
};

export const DEFAULT_FILTERS: Filters = {
  year: ALL,
  region: ALL,
  category: ALL,
  channel: ALL,
  segment: ALL,
};

export type TargetModel = {
  targetByRegionMonth: Map<string, number>;
  revenueByRegionMonth: Map<string, number>;
};

export type Kpis = KpiCore & {
  target: number;
  attainment: number;
};

export type MonthlyPoint = {
  ym: string;
  revenue: number;
  profit: number;
  target: number;
  orders: number;
  attainment: number;
};

export type GroupStat = {
  name: string;
  revenue: number;
  profit: number;
  margin: number;
  gross: number;
  orders: number;
  units: number;
  discountRate: number;
  target: number;
  attainment: number;
};

export type ProductStat = {
  name: string;
  category: string;
  revenue: number;
  profit: number;
  margin: number;
  units: number;
  orders: number;
};

function regionMonthKey(ym: string, region: string): string {
  return `${ym}|${region}`;
}

export function buildTargetModel(facts: Fact[], targets: TargetFact[]): TargetModel {
  const targetByRegionMonth = new Map<string, number>();
  for (const target of targets) {
    targetByRegionMonth.set(regionMonthKey(target.ym, target.r), target.t);
  }
  const revenueByRegionMonth = new Map<string, number>();
  for (const fact of facts) {
    const key = regionMonthKey(fact.d.slice(0, 7), fact.r);
    revenueByRegionMonth.set(key, (revenueByRegionMonth.get(key) ?? 0) + fact.rev);
  }
  return { targetByRegionMonth, revenueByRegionMonth };
}

export function allocatedTarget(fact: Fact, model: TargetModel): number {
  const key = regionMonthKey(fact.d.slice(0, 7), fact.r);
  const fullTarget = model.targetByRegionMonth.get(key) ?? 0;
  const baseRevenue = model.revenueByRegionMonth.get(key) ?? 0;
  if (!fullTarget || !baseRevenue) return 0;
  return fullTarget * (fact.rev / baseRevenue);
}

export function filterFacts(
  facts: Fact[],
  filters: Filters,
  ignoreYear = false,
): Fact[] {
  return facts.filter(
    (fact) =>
      (ignoreYear || filters.year === ALL || fact.y === filters.year) &&
      (filters.region === ALL || fact.r === filters.region) &&
      (filters.category === ALL || fact.c === filters.category) &&
      (filters.channel === ALL || fact.ch === filters.channel) &&
      (filters.segment === ALL || fact.s === filters.segment),
  );
}

export function computeKpis(rows: Fact[], model: TargetModel): Kpis {
  let revenue = 0;
  let profit = 0;
  let gross = 0;
  let units = 0;
  let target = 0;
  const orders = new Set<number>();

  for (const row of rows) {
    revenue += row.rev;
    profit += row.profit;
    gross += row.gross;
    units += row.q;
    orders.add(row.o);
    target += allocatedTarget(row, model);
  }

  const orderCount = orders.size;
  return {
    revenue,
    profit,
    margin: revenue > 0 ? profit / revenue : 0,
    orders: orderCount,
    units,
    aov: orderCount > 0 ? revenue / orderCount : 0,
    discount_rate: gross > 0 ? (gross - revenue) / gross : 0,
    target,
    attainment: target > 0 ? revenue / target : 0,
  };
}

export function computeMonthly(rows: Fact[], model: TargetModel): MonthlyPoint[] {
  type Acc = {
    revenue: number;
    profit: number;
    target: number;
    orders: Set<number>;
  };
  const buckets = new Map<string, Acc>();
  for (const row of rows) {
    const ym = row.d.slice(0, 7);
    let bucket = buckets.get(ym);
    if (!bucket) {
      bucket = { revenue: 0, profit: 0, target: 0, orders: new Set<number>() };
      buckets.set(ym, bucket);
    }
    bucket.revenue += row.rev;
    bucket.profit += row.profit;
    bucket.orders.add(row.o);
    bucket.target += allocatedTarget(row, model);
  }
  return [...buckets.entries()]
    .sort(([a], [b]) => a.localeCompare(b))
    .map(([ym, bucket]) => ({
      ym,
      revenue: bucket.revenue,
      profit: bucket.profit,
      target: bucket.target,
      orders: bucket.orders.size,
      attainment: bucket.target > 0 ? bucket.revenue / bucket.target : 0,
    }));
}

export function groupStats(
  rows: Fact[],
  model: TargetModel,
  keyFn: (fact: Fact) => string,
): GroupStat[] {
  type Acc = {
    name: string;
    revenue: number;
    profit: number;
    gross: number;
    target: number;
    units: number;
    orders: Set<number>;
  };
  const groups = new Map<string, Acc>();
  for (const row of rows) {
    const name = keyFn(row);
    let group = groups.get(name);
    if (!group) {
      group = {
        name,
        revenue: 0,
        profit: 0,
        gross: 0,
        target: 0,
        units: 0,
        orders: new Set<number>(),
      };
      groups.set(name, group);
    }
    group.revenue += row.rev;
    group.profit += row.profit;
    group.gross += row.gross;
    group.units += row.q;
    group.orders.add(row.o);
    group.target += allocatedTarget(row, model);
  }
  return [...groups.values()]
    .map((group) => ({
      name: group.name,
      revenue: group.revenue,
      profit: group.profit,
      margin: group.revenue > 0 ? group.profit / group.revenue : 0,
      gross: group.gross,
      orders: group.orders.size,
      units: group.units,
      discountRate: group.gross > 0 ? (group.gross - group.revenue) / group.gross : 0,
      target: group.target,
      attainment: group.target > 0 ? group.revenue / group.target : 0,
    }))
    .sort((a, b) => b.revenue - a.revenue);
}

export function growthByGroup(
  currentRows: Fact[],
  previousRows: Fact[],
  model: TargetModel,
  keyFn: (fact: Fact) => string,
): Map<string, number | null> {
  const current = groupStats(currentRows, model, keyFn);
  const previous = new Map(
    groupStats(previousRows, model, keyFn).map((row) => [row.name, row.revenue]),
  );
  const result = new Map<string, number | null>();
  for (const row of current) {
    const prev = previous.get(row.name) ?? 0;
    result.set(row.name, prev > 0 ? row.revenue / prev - 1 : null);
  }
  return result;
}

export function productStats(rows: Fact[]): ProductStat[] {
  type Acc = {
    name: string;
    category: string;
    revenue: number;
    profit: number;
    units: number;
    orders: Set<number>;
  };
  const groups = new Map<string, Acc>();
  for (const row of rows) {
    let group = groups.get(row.p);
    if (!group) {
      group = {
        name: row.p,
        category: row.c,
        revenue: 0,
        profit: 0,
        units: 0,
        orders: new Set<number>(),
      };
      groups.set(row.p, group);
    }
    group.revenue += row.rev;
    group.profit += row.profit;
    group.units += row.q;
    group.orders.add(row.o);
  }
  return [...groups.values()]
    .map((group) => ({
      name: group.name,
      category: group.category,
      revenue: group.revenue,
      profit: group.profit,
      margin: group.revenue > 0 ? group.profit / group.revenue : 0,
      units: group.units,
      orders: group.orders.size,
    }))
    .sort((a, b) => b.revenue - a.revenue);
}

export function change(current: number, previous: number): number | null {
  if (!Number.isFinite(previous) || previous === 0) return null;
  return current / previous - 1;
}

export function isFiltered(filters: Filters): boolean {
  return (
    filters.year !== ALL ||
    filters.region !== ALL ||
    filters.category !== ALL ||
    filters.channel !== ALL ||
    filters.segment !== ALL
  );
}
