export type Fact = {
  d: string;
  o: number;
  y: number;
  m: number;
  r: string;
  c: string;
  ch: string;
  s: string;
  p: string;
  q: number;
  gross: number;
  rev: number;
  profit: number;
  disc: number;
};

export type TargetFact = {
  ym: string;
  r: string;
  t: number;
};

export type Finding = {
  title: string;
  metric: string;
  body: string;
  tone: "positive" | "warning" | "neutral";
};

export type Recommendation = {
  title: string;
  body: string;
};

export type QualityStep = {
  step: string;
  action: string;
  rows_affected: number;
};

export type QualityReport = {
  generated_at: string;
  source_file: string;
  output_file: string;
  raw_rows: number;
  raw_columns: number;
  removed_rows: number;
  final_rows: number;
  final_columns: number;
  steps: QualityStep[];
  checks: Record<string, string | number | string[]>;
};

export type FigureMeta = {
  file: string;
  title: string;
  caption: string;
};

export type PowerBITable = {
  name: string;
  rows: number;
  grain: string;
  description: string;
  columns: string[];
};

export type PowerBIRelationship = {
  from: string;
  to: string;
  cardinality: string;
  status: string;
};

export type PowerBIMeasure = {
  name: string;
  table: string;
  dax: string;
  format: string;
  description: string;
};

export type PowerBIPage = {
  page: string;
  audience: string;
  visuals: string[];
};

export type PowerBIFile = {
  name: string;
  description: string;
};

export type PowerBIInfo = {
  theme_name: string;
  generated_at: string;
  tables: PowerBITable[];
  relationships: PowerBIRelationship[];
  measures: PowerBIMeasure[];
  pages: PowerBIPage[];
  steps: string[];
  files: PowerBIFile[];
};

export type KpiCore = {
  revenue: number;
  profit: number;
  margin: number;
  orders: number;
  units: number;
  aov: number;
  discount_rate: number;
};

export type OverallSummary = KpiCore & {
  target: number;
  attainment: number;
};

export type YearSummary = KpiCore & {
  year: number;
  target: number;
  attainment: number;
  growth: number | null;
};

export type RegionSummary = KpiCore & {
  region: string;
  share: number;
  target: number;
  attainment: number;
  growth_latest: number | null;
};

export type CategorySummary = KpiCore & {
  category: string;
  share: number;
};

export type ChannelSummary = KpiCore & {
  channel: string;
  share: number;
};

export type MonthlySummary = {
  ym: string;
  revenue: number;
  profit: number;
  orders: number;
  target: number;
  attainment: number;
};

export type RegionYearTarget = {
  region: string;
  year: number;
  revenue: number;
  target: number;
  attainment: number;
};

export type Summary = {
  overall: OverallSummary;
  by_year: YearSummary[];
  by_region: RegionSummary[];
  by_category: CategorySummary[];
  by_channel: ChannelSummary[];
  monthly: MonthlySummary[];
  target_region_year: RegionYearTarget[];
};

export type OverviewMeta = {
  title: string;
  company: string;
  currency: string;
  source: string;
  generated_at: string;
  period: {
    start: string;
    end: string;
    years: number[];
  };
  rows: number;
  orders: number;
  raw_rows: number;
  removed_rows: number;
  target_note: string;
};

export type OverviewOptions = {
  years: number[];
  regions: string[];
  categories: string[];
  channels: string[];
  segments: string[];
};

export type Overview = {
  meta: OverviewMeta;
  options: OverviewOptions;
  facts: Fact[];
  targets: TargetFact[];
  summary: Summary;
  findings: Finding[];
  recommendations: Recommendation[];
  quality: QualityReport;
  figures: FigureMeta[];
  powerbi: PowerBIInfo;
};
