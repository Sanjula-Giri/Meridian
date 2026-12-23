"use client";

import { useCallback, useEffect, useState } from "react";

import { DashboardView } from "./DashboardView";
import { EdaView } from "./EdaView";
import { PowerBiView } from "./PowerBiView";
import { DEFAULT_FILTERS, type Filters } from "@/lib/analytics";
import { intFmt, moneyCompact, pct, yearShort } from "@/lib/format";
import type { Overview } from "@/lib/types";

type Tab = "dashboard" | "eda" | "powerbi";

const TABS: { id: Tab; label: string }[] = [
  { id: "dashboard", label: "Dashboard" },
  { id: "eda", label: "EDA report" },
  { id: "powerbi", label: "Power BI kit" },
];

function BrandMark() {
  return (
    <span className="brand-mark" aria-hidden="true">
      <svg width="21" height="21" viewBox="0 0 24 24" fill="none">
        <path d="M4 19V13" stroke="#E8B05A" strokeWidth="2.6" strokeLinecap="round" />
        <path d="M10 19V9" stroke="#FFFFFF" strokeWidth="2.6" strokeLinecap="round" />
        <path d="M16 19V5" stroke="#8FD6B9" strokeWidth="2.6" strokeLinecap="round" />
      </svg>
    </span>
  );
}

function SiteHeader({ tab, onTab }: { tab: Tab; onTab: (tab: Tab) => void }) {
  return (
    <header className="site-header">
      <div className="header-inner">
        <button
          type="button"
          className="brand"
          onClick={() => onTab("dashboard")}
          aria-label="Meridian Retail Group — open dashboard"
        >
          <BrandMark />
          <span className="brand-text">
            <strong>MERIDIAN</strong>
            <small>Retail Group</small>
          </span>
        </button>

        <nav className="tabs" aria-label="Workspace sections">
          {TABS.map((item) => (
            <button
              key={item.id}
              type="button"
              className={`tab ${tab === item.id ? "is-active" : ""}`}
              aria-current={tab === item.id ? "page" : undefined}
              onClick={() => onTab(item.id)}
            >
              {item.label}
            </button>
          ))}
        </nav>

        <div className="header-actions">
          <a className="btn btn-sm header-data-btn" href="/api/download/cleaned">
            Data CSV <span aria-hidden="true">↓</span>
          </a>
        </div>
      </div>
    </header>
  );
}

async function readError(response: Response): Promise<string> {
  let detail = `${response.status} ${response.statusText}`;
  try {
    const body = (await response.json()) as { detail?: string };
    if (body?.detail) detail = body.detail;
  } catch {
    // Keep the status text when the response is not JSON.
  }
  return detail;
}

function BootScreen({ error, onRetry }: { error: string | null; onRetry: () => void }) {
  return (
    <div className="boot">
      <div className="boot-card">
        {error ? (
          <>
            <span className="boot-kicker">Connection issue</span>
            <h2>The analytics API did not answer.</h2>
            <p>{error}</p>
            <p>Start the backend, then try again:</p>
            <code>cd backend &amp;&amp; python -m uvicorn main:app --port 8000</code>
            <button type="button" className="btn btn-primary" onClick={onRetry}>
              Retry
            </button>
          </>
        ) : (
          <>
            <span className="boot-spinner" aria-hidden="true" />
            <h2>Loading the sales workspace…</h2>
            <p>Reading the cleaned dataset, KPI summary, and EDA findings.</p>
          </>
        )}
      </div>
    </div>
  );
}

export function SalesWorkspace() {
  const [data, setData] = useState<Overview | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [tab, setTab] = useState<Tab>("dashboard");
  const [filters, setFilters] = useState<Filters>({ ...DEFAULT_FILTERS });

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const response = await fetch("/api/overview", { cache: "no-store" });
      if (!response.ok) throw new Error(await readError(response));
      const payload = (await response.json()) as Overview;
      setData(payload);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not load dashboard data.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const changeTab = (next: Tab) => {
    setTab(next);
    if (typeof window !== "undefined") window.scrollTo(0, 0);
  };

  const resetFilters = () => setFilters({ ...DEFAULT_FILTERS });

  const firstYear = data?.options.years[0] ?? 2023;
  const lastYear = data?.options.years[data.options.years.length - 1] ?? 2026;

  return (
    <>
      <SiteHeader tab={tab} onTab={changeTab} />

      {!data || loading ? (
        <main className="shell">
          <BootScreen error={loading ? null : error} onRetry={() => void load()} />
        </main>
      ) : (
        <>
          <main className="shell">
            {tab === "dashboard" ? (
              <>
                <section className="hero">
                  <div className="hero-copy">
                    <span className="eyebrow">
                      Regional sales performance · {yearShort(firstYear)}–{yearShort(lastYear)}
                    </span>
                    <h1>
                      Know where growth is made. <em>See where targets slip.</em>
                    </h1>
                    <p>
                      An end-to-end analytics workspace for {data.meta.company}:{" "}
                      {intFmt(data.meta.rows)} cleaned order lines, {data.options.regions.length}{" "}
                      regions, {data.options.categories.length} categories, and a Power BI-ready
                      model. Filter the dashboard, read the EDA findings, and download the data
                      behind every chart.
                    </p>
                  </div>

                  <aside className="hero-panel" aria-label="Dataset summary">
                    <div className="hero-stats">
                      <div className="hero-stat">
                        <span className="hero-stat-label">Net revenue</span>
                        <strong>{moneyCompact(data.summary.overall.revenue)}</strong>
                        <small>{pct(data.summary.overall.attainment)} of target</small>
                      </div>
                      <div className="hero-stat">
                        <span className="hero-stat-label">Clean order lines</span>
                        <strong>{intFmt(data.meta.rows)}</strong>
                        <small>{intFmt(data.meta.raw_rows)} raw rows</small>
                      </div>
                      <div className="hero-stat">
                        <span className="hero-stat-label">Orders</span>
                        <strong>{intFmt(data.summary.overall.orders)}</strong>
                        <small>{intFmt(data.summary.overall.units)} units sold</small>
                      </div>
                      <div className="hero-stat">
                        <span className="hero-stat-label">Gross margin</span>
                        <strong>{pct(data.summary.overall.margin)}</strong>
                        <small>{moneyCompact(data.summary.overall.profit)} gross profit</small>
                      </div>
                    </div>
                    <div className="hero-panel-foot">
                      <span>
                        {data.options.regions.length} regions · {data.options.categories.length}{" "}
                        categories · {data.options.channels.length} channels
                      </span>
                      <span>{data.meta.source}</span>
                    </div>
                  </aside>
                </section>

                <DashboardView
                  data={data}
                  filters={filters}
                  onFiltersChange={setFilters}
                  onResetFilters={resetFilters}
                />
              </>
            ) : null}

            {tab === "eda" ? <EdaView data={data} /> : null}
            {tab === "powerbi" ? <PowerBiView data={data} /> : null}
          </main>

          <footer className="site-footer">
            <div className="footer-inner">
              <span>
                <strong>{data.meta.company}</strong> · {data.meta.title}
              </span>
              <span>pandas ETL · matplotlib EDA · FastAPI · Next.js · Power BI kit</span>
            </div>
          </footer>
        </>
      )}
    </>
  );
}
