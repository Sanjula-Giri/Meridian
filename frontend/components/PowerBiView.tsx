"use client";

import { useState } from "react";

import { intFmt } from "@/lib/format";
import type { Overview, PowerBITable } from "@/lib/types";

function TableDetail({ table, defaultOpen = false }: { table: PowerBITable; defaultOpen?: boolean }) {
  return (
    <details className="table-detail" open={defaultOpen ? true : undefined}>
      <summary>
        <span>{table.name}</span>
        <span className="table-meta">{intFmt(table.rows)} rows</span>
      </summary>
      <div className="table-detail-body">
        <p>
          {table.grain}. {table.description}
        </p>
        <div className="column-chips">
          {table.columns.map((column) => (
            <code className="column-chip" key={column}>
              {column}
            </code>
          ))}
        </div>
      </div>
    </details>
  );
}

export function PowerBiView({ data }: { data: Overview }) {
  const { powerbi } = data;
  const [copied, setCopied] = useState<string | null>(null);

  const copyDax = async (name: string, text: string) => {
    try {
      if (navigator.clipboard?.writeText) {
        await navigator.clipboard.writeText(text);
      } else {
        throw new Error("Clipboard API unavailable");
      }
    } catch {
      const area = document.createElement("textarea");
      area.value = text;
      area.style.position = "fixed";
      area.style.opacity = "0";
      document.body.appendChild(area);
      area.select();
      try {
        document.execCommand("copy");
      } catch {
        // If copy is blocked, the user can still select the code block.
      }
      document.body.removeChild(area);
    }
    setCopied(name);
    window.setTimeout(() => {
      setCopied((current) => (current === name ? null : current));
    }, 1600);
  };

  const factTables = powerbi.tables.filter((table) => table.name.startsWith("fact_"));
  const dimTables = powerbi.tables.filter((table) => !table.name.startsWith("fact_"));

  return (
    <div className="page-view">
      <header className="page-intro">
        <div>
          <span className="eyebrow">Power BI kit</span>
          <h2>
            From clean CSVs to a <em>governed Power BI report.</em>
          </h2>
          <p>
            The pipeline exports a star schema, {powerbi.measures.length} DAX measures, a custom
            theme, and a page-by-page build guide. Use the kit to assemble and publish the report in
            Power BI Desktop.
          </p>
        </div>
        <div className="page-actions">
          <a className="btn btn-primary" href="/api/download/powerbi-kit">
            Download Power BI kit (.zip)
          </a>
          <a className="btn" href="/api/download/powerbi-guide">
            Build guide
          </a>
          <a className="btn" href="/api/download/measures">
            DAX measures
          </a>
        </div>
      </header>

      <div className="note-callout" role="note">
        <span className="note-mark" aria-hidden="true">
          i
        </span>
        <p>
          <strong>About the .pbix file.</strong> Power BI report files must be created in Power BI
          Desktop. This kit gives you every table, relationship, measure, theme, and layout needed
          to build the report. The interactive web dashboard mirrors the intended design for
          immediate review.
        </p>
      </div>

      <section className="snapshot-grid" aria-label="Power BI kit summary">
        <article className="snapshot-card">
          <span className="snapshot-label">Model tables</span>
          <strong>{powerbi.tables.length}</strong>
          <small>{factTables.length} facts · {dimTables.length} dimensions</small>
        </article>
        <article className="snapshot-card">
          <span className="snapshot-label">Relationships</span>
          <strong>{powerbi.relationships.length}</strong>
          <small>One-to-many, active</small>
        </article>
        <article className="snapshot-card">
          <span className="snapshot-label">DAX measures</span>
          <strong>{powerbi.measures.length}</strong>
          <small>Ready to paste into _Measures</small>
        </article>
        <article className="snapshot-card">
          <span className="snapshot-label">Report pages</span>
          <strong>{powerbi.pages.length}</strong>
          <small>Executive, regional, product, plan</small>
        </article>
      </section>

      <section className="panel">
        <header className="panel-head">
          <div>
            <h3>Star schema</h3>
            <p>Dimension tables sit on the one side and filter the fact tables on the many side.</p>
          </div>
          <span className="panel-tag">
            {powerbi.tables.length} tables · {powerbi.relationships.length} relationships
          </span>
        </header>

        <div className="schema-grid">
          <div>
            <span className="schema-col-title">Fact tables</span>
            <div className="schema-stack">
              {factTables.map((table) => (
                <TableDetail key={table.name} table={table} defaultOpen />
              ))}
            </div>
          </div>
          <div>
            <span className="schema-col-title">Dimension tables</span>
            <div className="schema-dims">
              {dimTables.map((table) => (
                <TableDetail key={table.name} table={table} />
              ))}
            </div>
          </div>
        </div>

        <div>
          <span className="schema-col-title relationship-title">Relationships</span>
          <div className="relationship-list">
            {powerbi.relationships.map((relationship) => (
              <div className="relationship" key={`${relationship.from}-${relationship.to}`}>
                <code>{relationship.from}</code>
                <span className="arrow" aria-hidden="true">
                  →
                </span>
                <code>{relationship.to}</code>
                <span className="relationship-card">{relationship.cardinality}</span>
              </div>
            ))}
          </div>
        </div>
      </section>

      <section className="section-block">
        <header className="block-head">
          <div>
            <span className="eyebrow">DAX measures</span>
            <h2>{powerbi.measures.length} measures for the _Measures table</h2>
          </div>
          <p>Copy any measure into Power BI Desktop. The format string is shown on each card.</p>
        </header>
        <div className="measures-grid">
          {powerbi.measures.map((measure) => (
            <article className="measure-card" key={measure.name}>
              <div className="measure-head">
                <div>
                  <h3>{measure.name}</h3>
                  <p>{measure.description}</p>
                </div>
                <span className="measure-format">{measure.format}</span>
              </div>
              <pre className="code-block" tabIndex={0}>
                <code>{measure.dax}</code>
              </pre>
              <div className="measure-actions">
                <button
                  type="button"
                  className={`copy-btn ${copied === measure.name ? "copied" : ""}`}
                  onClick={() => void copyDax(measure.name, measure.dax)}
                >
                  {copied === measure.name ? "Copied" : "Copy DAX"}
                </button>
              </div>
            </article>
          ))}
        </div>
      </section>

      <section className="section-block">
        <header className="block-head">
          <div>
            <span className="eyebrow">Report blueprint</span>
            <h2>Four pages for four audiences</h2>
          </div>
          <p>
            Add these visuals in Power BI Desktop. The web dashboard follows the Executive Overview
            layout.
          </p>
        </header>
        <div className="pages-grid">
          {powerbi.pages.map((page) => (
            <article className="page-card" key={page.page}>
              <span className="page-card-kicker">{page.audience}</span>
              <h3>{page.page}</h3>
              <ul>
                {page.visuals.map((visual) => (
                  <li key={visual}>{visual}</li>
                ))}
              </ul>
            </article>
          ))}
        </div>
      </section>

      <section className="section-block">
        <header className="block-head">
          <div>
            <span className="eyebrow">Build &amp; publish</span>
            <h2>Build checklist and kit files</h2>
          </div>
          <p>
            Follow the steps in order. The build guide contains the same checklist with extra model
            notes.
          </p>
        </header>

        <div className="build-grid">
          <section className="panel">
            <header className="panel-head">
              <div>
                <h3>Build checklist</h3>
                <p>About 15 minutes in Power BI Desktop.</p>
              </div>
              <span className="panel-tag">{powerbi.steps.length} steps</span>
            </header>
            <ol className="build-steps">
              {powerbi.steps.map((step) => (
                <li key={step}>{step}</li>
              ))}
            </ol>
          </section>

          <section className="panel">
            <header className="panel-head">
              <div>
                <h3>Kit files</h3>
                <p>Download individual files or the complete zip.</p>
              </div>
              <span className="panel-tag">{powerbi.files.length} files</span>
            </header>
            <div className="table-scroll">
              <table className="data-table kit-files-table">
                <thead>
                  <tr>
                    <th>File</th>
                    <th>Contents</th>
                  </tr>
                </thead>
                <tbody>
                  {powerbi.files.map((file) => (
                    <tr key={file.name}>
                      <td>
                        <a className="file-link" href={`/api/powerbi-files/${file.name}`}>
                          {file.name}
                        </a>
                      </td>
                      <td>{file.description}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <div className="panel-foot">
              Theme: <strong>{powerbi.theme_name}</strong>. Target table grain: region-month. When a
              page filters by category, channel, or segment, allocate targets by revenue share for a
              fair comparison.
            </div>
          </section>
        </div>
      </section>

      <div className="page-end-actions">
        <a className="btn btn-primary" href="/api/download/powerbi-kit">
          Download the complete Power BI kit
        </a>
        <a className="btn" href="/api/download/powerbi-guide">
          Read the build guide
        </a>
      </div>
    </div>
  );
}
