"use client";

import { pct } from "@/lib/format";

export type DonutDatum = {
  label: string;
  value: number;
  color: string;
  meta?: string;
};

type DonutChartProps = {
  data: DonutDatum[];
  centerValue: string;
  centerLabel: string;
};

const RADIUS = 64;
const STROKE = 22;
const CIRCUMFERENCE = 2 * Math.PI * RADIUS;

export function DonutChart({ data, centerValue, centerLabel }: DonutChartProps) {
  const rows = data.filter((item) => item.value > 0);
  const total = rows.reduce((sum, item) => sum + item.value, 0);

  if (rows.length === 0 || total <= 0) {
    return <div className="empty-state">No category records match this selection.</div>;
  }

  let offset = 0;
  const segments = rows.map((item) => {
    const share = item.value / total;
    const length = share * CIRCUMFERENCE;
    const gap = Math.min(2.5, length * 0.18);
    const dash = Math.max(length - gap, 0.8);
    const segment = { ...item, share, dash, offset };
    offset += length;
    return segment;
  });

  return (
    <div className="category-layout">
      <div
        className="donut-wrap"
        role="img"
        aria-label={`Category revenue share donut. Total ${centerValue}. ${segments
          .map((segment) => `${segment.label} ${pct(segment.share)}`)
          .join(", ")}.`}
      >
        <svg className="donut-svg" viewBox="0 0 180 180" aria-hidden="true">
          <circle className="donut-track" cx="90" cy="90" r={RADIUS} />
          <g transform="rotate(-90 90 90)">
            {segments.map((segment) => (
              <circle
                key={segment.label}
                cx="90"
                cy="90"
                r={RADIUS}
                fill="none"
                stroke={segment.color}
                strokeWidth={STROKE}
                strokeDasharray={`${segment.dash} ${CIRCUMFERENCE - segment.dash}`}
                strokeDashoffset={-segment.offset}
              />
            ))}
          </g>
        </svg>
        <div className="donut-center">
          <strong>{centerValue}</strong>
          <span>{centerLabel}</span>
        </div>
      </div>

      <div className="donut-legend">
        {segments.map((segment) => (
          <div className="donut-row" key={segment.label}>
            <span className="donut-swatch" style={{ backgroundColor: segment.color }} />
            <span className="donut-name" title={segment.label}>
              {segment.label}
            </span>
            <span className="donut-value">{pct(segment.share)}</span>
            {segment.meta ? <span className="donut-meta">{segment.meta}</span> : null}
          </div>
        ))}
      </div>
    </div>
  );
}
