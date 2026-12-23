"use client";

import { intFmt, moneyCompact, pct, signedPct, yearShort } from "@/lib/format";
import type { Overview } from "@/lib/types";

export function EdaView({ data }: { data: Overview }) {
  const { summary, quality, findings, figures, recommendations } = data;
  const overall = summary.overall;
  const years = summary.by_year;
  const latestYear = years[years.length - 1].year;
  const previousYear = years.length > 1 ? years[years.length - 2].year : latestYear;

  const checkItems = [
    { label: "Missing values", value: String(quality.checks.missing_values ?? 0) },
    { label: "Duplicate line IDs", value: String(quality.checks.duplicate_line_ids ?? 0) },
    { label: "Negative revenue rows", value: String(quality.checks.negative_revenue_rows ?? 0) },
    { label: "Invalid margin rows", value: String(quality.checks.invalid_margin_rows ?? 0) },
    { label: "Period", value: String(quality.checks.date_range ?? "—") },
    {
      label: "Unique orders",
      value: intFmt(Number(quality.checks.unique_orders ?? 0)),
    },
    { label: "Unique products", value: String(quality.checks.unique_products ?? "—") },
  ];

  return (
    <div className="page-view">
      <header className="page-intro">
        <div>
          <span className="eyebrow">Exploratory data analysis</span>
          <h2>
            What the numbers say — <em>and what to do next.</em>
          </h2>
          <p>
            From {intFmt(quality.raw_rows)} raw export rows to {intFmt(quality.final_rows)} clean
            order lines. This analysis covers revenue, profit, target attainment, seasonality,
            regions, categories, channels, and products.
          </p>
        </div>
        <div className="page-actions">
          <a className="btn btn-primary" href="/api/download/report">
            Download EDA report
          </a>
          <a className="btn" href="/api/download/cleaned">
            Cleaned CSV
          </a>
        </div>
      </header>

      <section className="snapshot-grid" aria-label="Analysis snapshot">
        <article className="snapshot-card">
          <span className="snapshot-label">Net revenue · FY{years[0].year}–FY{latestYear}</span>
          <strong>{moneyCompact(overall.revenue)}</strong>
          <small>{pct(overall.attainment)} of the {moneyCompact(overall.target)} target</small>
        </article>
        <article className="snapshot-card">
          <span className="snapshot-label">Gross margin</span>
          <strong>{pct(overall.margin)}</strong>
          <small>{moneyCompact(overall.profit)} gross profit</small>
        </article>
        <article className="snapshot-card">
          <span className="snapshot-label">Orders</span>
          <strong>{intFmt(overall.orders)}</strong>
          <small>{intFmt(overall.units)} units sold</small>
        </article>
        <article className="snapshot-card">
          <span className="snapshot-label">Average order value</span>
          <strong>{moneyCompact(overall.aov)}</strong>
          <small>{pct(overall.discount_rate)} weighted discount rate</small>
        </article>
      </section>

      <section className="panel quality-panel">
        <header className="panel-head">
          <div>
            <h3>Data quality</h3>
            <p>Every cleaning action is logged, and the output is validated before analysis.</p>
          </div>
          <span className="panel-tag">
            {quality.final_columns} columns · {String(quality.checks.missing_values ?? 0)} missing
            values
          </span>
        </header>

        <div className="quality-overview">
          <div className="quality-stat">
            <span>Raw export rows</span>
            <strong>{intFmt(quality.raw_rows)}</strong>
          </div>
          <div className="quality-arrow" aria-hidden="true">
            →
          </div>
          <div className="quality-stat">
            <span>Rows removed</span>
            <strong>{intFmt(quality.removed_rows)}</strong>
          </div>
          <div className="quality-arrow" aria-hidden="true">
            →
          </div>
          <div className="quality-stat good">
            <span>Clean rows</span>
            <strong>{intFmt(quality.final_rows)}</strong>
          </div>
        </div>

        <div className="check-row">
          {checkItems.map((item) => (
            <span className="check-chip" key={item.label}>
              {item.label}: <strong>{item.value}</strong>
            </span>
          ))}
        </div>

        <div className="table-scroll">
          <table className="data-table quality-table">
            <thead>
              <tr>
                <th>Cleaning step</th>
                <th>Action</th>
                <th className="num">Rows affected</th>
              </tr>
            </thead>
            <tbody>
              {quality.steps.map((step) => (
                <tr key={step.step}>
                  <td>{step.step}</td>
                  <td>{step.action}</td>
                  <td className="num">{intFmt(step.rows_affected)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      <section className="section-block">
        <header className="block-head">
          <div>
            <span className="eyebrow">Key findings</span>
            <h2>Six signals for decision-makers</h2>
          </div>
          <p>Each finding is calculated from the cleaned dataset and updates when the pipeline reruns.</p>
        </header>
        <div className="findings-grid">
          {findings.map((finding, index) => (
            <article className={`finding-card tone-${finding.tone}`} key={finding.title}>
              <div className="finding-top">
                <span className="finding-num">{String(index + 1).padStart(2, "0")}</span>
                <span className="finding-metric">{finding.metric}</span>
              </div>
              <h3>{finding.title}</h3>
              <p>{finding.body}</p>
            </article>
          ))}
        </div>
      </section>

      <section className="section-block">
        <header className="block-head">
          <div>
            <span className="eyebrow">Scorecard</span>
            <h2>Performance at a glance</h2>
          </div>
          <p>
            Regional attainment uses four-year totals. Growth compares FY{String(latestYear).slice(-2)}{" "}
            with FY{String(previousYear).slice(-2)}.
          </p>
        </header>

        <div className="tables-grid">
          <section className="panel">
            <header className="panel-head">
              <div>
                <h3>Performance by year</h3>
                <p>Revenue, profit, and plan attainment.</p>
              </div>
              <span className="panel-tag">{years.length} years</span>
            </header>
            <div className="table-scroll">
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Year</th>
                    <th className="num">Revenue</th>
                    <th className="num">Profit</th>
                    <th className="num">Margin</th>
                    <th className="num">Attainment</th>
                    <th className="num">Growth</th>
                  </tr>
                </thead>
                <tbody>
                  {years.map((row) => (
                    <tr key={row.year}>
                      <td>
                        <strong>{yearShort(row.year)}</strong>
                      </td>
                      <td className="num">{moneyCompact(row.revenue)}</td>
                      <td className="num">{moneyCompact(row.profit)}</td>
                      <td className="num">{pct(row.margin)}</td>
                      <td className="num">{pct(row.attainment)}</td>
                      <td className="num">{signedPct(row.growth)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>

          <section className="panel">
            <header className="panel-head">
              <div>
                <h3>Regional scorecard</h3>
                <p>Four-year totals with the latest year&apos;s growth.</p>
              </div>
              <span className="panel-tag">{summary.by_region.length} regions</span>
            </header>
            <div className="table-scroll">
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Region</th>
                    <th className="num">Revenue</th>
                    <th className="num">Share</th>
                    <th className="num">Margin</th>
                    <th className="num">Attainment</th>
                    <th className="num">FY{String(latestYear).slice(-2)} growth</th>
                  </tr>
                </thead>
                <tbody>
                  {summary.by_region.map((row) => (
                    <tr key={row.region}>
                      <td>
                        <strong>{row.region}</strong>
                      </td>
                      <td className="num">{moneyCompact(row.revenue)}</td>
                      <td className="num">{pct(row.share)}</td>
                      <td className="num">{pct(row.margin)}</td>
                      <td className="num">{pct(row.attainment)}</td>
                      <td className="num">{signedPct(row.growth_latest)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
        </div>
      </section>

      <section className="section-block">
        <header className="block-head">
          <div>
            <span className="eyebrow">Visual analysis</span>
            <h2>Presentation-ready charts</h2>
          </div>
          <p>Seven figures for slides and stakeholder reviews. Download any chart as a PNG.</p>
        </header>
        <div className="figure-grid">
          {figures.map((figure, index) => (
            <figure
              className={`figure-card ${index === 0 ? "figure-wide" : ""}`}
              key={figure.file}
            >
              <div className="figure-img-wrap">
                {/* eslint-disable-next-line @next/next/no-img-element */}
                <img
                  src={`/api/figures/${figure.file}`}
                  alt={figure.title}
                  width={1600}
                  height={854}
                />
              </div>
              <figcaption>
                <div>
                  <span className="figure-index">Figure {String(index + 1).padStart(2, "0")}</span>
                  <h3>{figure.title}</h3>
                  <p>{figure.caption}</p>
                </div>
                <a
                  className="figure-download"
                  href={`/api/figures/${figure.file}`}
                  download={figure.file}
                  aria-label={`Download figure ${index + 1}: ${figure.title} as PNG`}
                >
                  PNG ↓
                </a>
              </figcaption>
            </figure>
          ))}
        </div>
      </section>

      <section className="section-block">
        <header className="block-head">
          <div>
            <span className="eyebrow">Recommendations</span>
            <h2>Turn insights into action</h2>
          </div>
          <p>Six moves for sales, category, and finance leaders, based on the patterns in the data.</p>
        </header>
        <div className="recommendation-grid">
          {recommendations.map((recommendation, index) => (
            <article className="rec-card" key={recommendation.title}>
              <span className="rec-number">{String(index + 1).padStart(2, "0")}</span>
              <div>
                <h3>{recommendation.title}</h3>
                <p>{recommendation.body}</p>
              </div>
            </article>
          ))}
        </div>
      </section>

      <div className="page-end-actions">
        <a className="btn btn-primary" href="/api/download/report">
          Download the full EDA report
        </a>
        <a className="btn" href="/api/download/cleaned">
          Download cleaned dataset
        </a>
      </div>
    </div>
  );
}
