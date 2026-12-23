"use client";

import { ALL, isFiltered, type Filters } from "@/lib/analytics";
import type { OverviewOptions } from "@/lib/types";

type FilterBarProps = {
  filters: Filters;
  options: OverviewOptions;
  matchedRows: number;
  totalRows: number;
  targetsAllocated: boolean;
  onChange: (filters: Filters) => void;
  onReset: () => void;
};

export function FilterBar({
  filters,
  options,
  matchedRows,
  totalRows,
  targetsAllocated,
  onChange,
  onReset,
}: FilterBarProps) {
  const dirty = isFiltered(filters);
  const firstYear = options.years[0];
  const lastYear = options.years[options.years.length - 1];

  const set = <K extends keyof Filters>(key: K, value: Filters[K]) => {
    onChange({ ...filters, [key]: value });
  };

  return (
    <div className="filter-bar" role="search" aria-label="Dashboard filters">
      <div className="filter-grid">
        <label className="field">
          <span>Fiscal year</span>
          <select
            value={String(filters.year)}
            onChange={(event) => {
              const value = event.target.value;
              set("year", value === ALL ? ALL : Number(value));
            }}
          >
            <option value={ALL}>All years ({firstYear}–{lastYear})</option>
            {options.years.map((year) => (
              <option key={year} value={String(year)}>
                FY{year}
              </option>
            ))}
          </select>
        </label>

        <label className="field">
          <span>Region</span>
          <select value={filters.region} onChange={(event) => set("region", event.target.value)}>
            <option value={ALL}>All regions</option>
            {options.regions.map((region) => (
              <option key={region} value={region}>
                {region}
              </option>
            ))}
          </select>
        </label>

        <label className="field">
          <span>Category</span>
          <select
            value={filters.category}
            onChange={(event) => set("category", event.target.value)}
          >
            <option value={ALL}>All categories</option>
            {options.categories.map((category) => (
              <option key={category} value={category}>
                {category}
              </option>
            ))}
          </select>
        </label>

        <label className="field">
          <span>Channel</span>
          <select value={filters.channel} onChange={(event) => set("channel", event.target.value)}>
            <option value={ALL}>All channels</option>
            {options.channels.map((channel) => (
              <option key={channel} value={channel}>
                {channel}
              </option>
            ))}
          </select>
        </label>

        <label className="field">
          <span>Customer segment</span>
          <select value={filters.segment} onChange={(event) => set("segment", event.target.value)}>
            <option value={ALL}>All segments</option>
            {options.segments.map((segment) => (
              <option key={segment} value={segment}>
                {segment}
              </option>
            ))}
          </select>
        </label>
      </div>

      <div className="filter-actions">
        <span className="filter-count">
          {matchedRows.toLocaleString("en-US")} of {totalRows.toLocaleString("en-US")} order lines
        </span>
        {targetsAllocated ? (
          <span className="filter-flag">Targets allocated by revenue share</span>
        ) : null}
        <button
          type="button"
          className="btn btn-sm filter-reset"
          onClick={onReset}
          disabled={!dirty}
        >
          Reset filters
        </button>
      </div>
    </div>
  );
}
