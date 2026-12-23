"use client";

import { useId, useRef, useState } from "react";

import type { MonthlyPoint } from "@/lib/analytics";
import { moneyAxis, moneyFull, monthName, monthOnly, monthShort, pct } from "@/lib/format";

const W = 880;
const H = 322;
const PAD = { top: 16, right: 18, bottom: 38, left: 58 };

function niceScale(rawMax: number, intervals = 4) {
  const value = Math.max(rawMax, 1) * 1.06;
  const rough = value / intervals;
  const magnitude = Math.pow(10, Math.floor(Math.log10(rough)));
  const residual = rough / magnitude;
  const nice = residual <= 1 ? 1 : residual <= 2 ? 2 : residual <= 2.5 ? 2.5 : residual <= 4 ? 4 : residual <= 5 ? 5 : 10;
  const step = nice * magnitude;
  return { step, max: step * intervals };
}

export function TrendChart({ points }: { points: MonthlyPoint[] }) {
  const [active, setActive] = useState<number | null>(null);
  const svgRef = useRef<SVGSVGElement | null>(null);
  const gradientId = `trend-${useId().replace(/:/g, "")}`;

  if (points.length === 0) {
    return <div className="empty-state">No monthly records match this selection.</div>;
  }

  const n = points.length;
  const innerW = W - PAD.left - PAD.right;
  const innerH = H - PAD.top - PAD.bottom;
  const rawMax = Math.max(...points.map((point) => Math.max(point.revenue, point.profit, point.target)), 1);
  const { step, max } = niceScale(rawMax);
  const yTicks = [0, 1, 2, 3, 4].map((index) => index * step);

  const x = (index: number) =>
    PAD.left + (n === 1 ? innerW / 2 : (index / (n - 1)) * innerW);
  const y = (value: number) => PAD.top + innerH * (1 - value / max);

  const linePath = (key: "revenue" | "profit" | "target") =>
    points
      .map((point, index) => `${index === 0 ? "M" : "L"} ${x(index).toFixed(2)} ${y(point[key]).toFixed(2)}`)
      .join(" ");
  const areaPath = `${linePath("revenue")} L ${x(n - 1).toFixed(2)} ${(PAD.top + innerH).toFixed(2)} L ${x(0).toFixed(2)} ${(PAD.top + innerH).toFixed(2)} Z`;

  const tickStep = n <= 12 ? 1 : n <= 24 ? 3 : 6;
  const tickIndices: number[] = [];
  for (let index = 0; index < n; index += tickStep) tickIndices.push(index);
  if (tickIndices[tickIndices.length - 1] !== n - 1) {
    if (n - 1 - tickIndices[tickIndices.length - 1] < Math.max(2, Math.floor(tickStep / 2))) {
      tickIndices.pop();
    }
    tickIndices.push(n - 1);
  }

  const xTickLabel = (point: MonthlyPoint) =>
    n <= 12 ? monthOnly(point.ym) : monthShort(point.ym);

  const handlePointer = (event: React.PointerEvent<SVGSVGElement>) => {
    const svg = svgRef.current;
    if (!svg) return;
    const rect = svg.getBoundingClientRect();
    if (rect.width === 0) return;
    const pointerX = ((event.clientX - rect.left) / rect.width) * W;
    if (n === 1) {
      setActive(0);
      return;
    }
    const rawIndex = ((pointerX - PAD.left) / innerW) * (n - 1);
    setActive(Math.max(0, Math.min(n - 1, Math.round(rawIndex))));
  };

  const activePoint = active === null ? null : points[active];
  const tooltipLeft =
    active === null ? 50 : Math.min(86, Math.max(14, (x(active) / W) * 100));

  return (
    <div className="trend-chart">
      <div className="chart-legend">
        <span className="chart-legend-item">
          <i className="legend-swatch swatch-revenue" />
          Net revenue
        </span>
        <span className="chart-legend-item">
          <i className="legend-swatch swatch-target" />
          Target
        </span>
        <span className="chart-legend-item">
          <i className="legend-swatch swatch-profit" />
          Gross profit
        </span>
        <span className="chart-hint">Hover or tap a month to inspect</span>
      </div>

      <div className="chart-wrap">
        <svg
          ref={svgRef}
          className="chart-svg"
          viewBox={`0 0 ${W} ${H}`}
          role="img"
          aria-label={`Monthly net revenue, gross profit, and target across ${n} months.`}
          onPointerMove={handlePointer}
          onPointerDown={handlePointer}
          onPointerLeave={() => setActive(null)}
        >
          <defs>
            <linearGradient id={gradientId} x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="#1F7A5C" stopOpacity="0.2" />
              <stop offset="100%" stopColor="#1F7A5C" stopOpacity="0.01" />
            </linearGradient>
          </defs>

          {yTicks.map((tick) => (
            <g key={tick}>
              <line
                className="chart-grid-line"
                x1={PAD.left}
                x2={W - PAD.right}
                y1={y(tick)}
                y2={y(tick)}
              />
              <text
                className="chart-axis-label"
                x={PAD.left - 10}
                y={y(tick) + 4}
                textAnchor="end"
              >
                {moneyAxis(tick)}
              </text>
            </g>
          ))}

          {tickIndices.map((index, position) => (
            <text
              key={points[index].ym}
              className="chart-axis-label"
              x={x(index)}
              y={H - 12}
              textAnchor={
                tickIndices.length === 1
                  ? "middle"
                  : position === 0
                    ? "start"
                    : position === tickIndices.length - 1
                      ? "end"
                      : "middle"
              }
            >
              {xTickLabel(points[index])}
            </text>
          ))}

          <path d={areaPath} fill={`url(#${gradientId})`} />
          <path className="chart-line-target" d={linePath("target")} />
          <path className="chart-line-profit" d={linePath("profit")} />
          <path className="chart-line-revenue" d={linePath("revenue")} />

          {active !== null && activePoint ? (
            <g>
              <line
                className="chart-cursor"
                x1={x(active)}
                x2={x(active)}
                y1={PAD.top}
                y2={PAD.top + innerH}
              />
              <circle
                className="chart-dot"
                cx={x(active)}
                cy={y(activePoint.target)}
                r={4}
                fill="#E09A3E"
              />
              <circle
                className="chart-dot"
                cx={x(active)}
                cy={y(activePoint.profit)}
                r={4.2}
                fill="#3C6FA8"
              />
              <circle
                className="chart-dot"
                cx={x(active)}
                cy={y(activePoint.revenue)}
                r={5}
                fill="#1F7A5C"
              />
            </g>
          ) : null}
        </svg>

        {activePoint ? (
          <div className="chart-tooltip" style={{ left: `${tooltipLeft}%` }}>
            <span className="chart-tooltip-title">{monthName(activePoint.ym)}</span>
            <div className="chart-tooltip-row">
              <i className="legend-dot dot-revenue" />
              Net revenue
              <strong>{moneyFull(activePoint.revenue)}</strong>
            </div>
            <div className="chart-tooltip-row">
              <i className="legend-dot dot-target" />
              Target
              <strong>{moneyFull(activePoint.target)}</strong>
            </div>
            <div className="chart-tooltip-row">
              <i className="legend-dot dot-profit" />
              Gross profit
              <strong>{moneyFull(activePoint.profit)}</strong>
            </div>
            <div className="chart-tooltip-foot">{pct(activePoint.attainment)} of target</div>
          </div>
        ) : null}
      </div>
    </div>
  );
}
