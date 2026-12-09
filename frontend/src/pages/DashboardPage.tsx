import { useCallback, useEffect, useState } from "react";

import { formatUtc, getDashboard } from "../api/client";
import MetricCard from "../components/MetricCard";
import type { DashboardSummary } from "../types/api";

function errorMessage(error: unknown): string {
  return error instanceof Error ? error.message : "Unexpected error";
}

export default function DashboardPage() {
  const [summary, setSummary] = useState<DashboardSummary | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      setSummary(await getDashboard());
    } catch (caught) {
      setError(errorMessage(caught));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  return (
    <section>
      <div className="page-heading">
        <h2>SLA Dashboard</h2>
        <button type="button" onClick={() => void load()} disabled={loading}>
          Refresh dashboard
        </button>
      </div>

      {loading ? <p>Loading dashboard…</p> : null}
      {error ? (
        <p role="alert" className="error">
          Unable to load dashboard. {error}
        </p>
      ) : null}

      {!loading && !error && summary ? (
        <>
          <div className="metric-grid">
            <MetricCard label="Total tickets" value={summary.total_tickets} testId="metric-total" />
            <MetricCard label="Within SLA" value={summary.within_sla} testId="metric-within" />
            <MetricCard label="Overdue" value={summary.overdue} testId="metric-overdue" />
            <MetricCard
              label="Resolved late"
              value={summary.resolved_late}
              testId="metric-resolved-late"
            />
            <MetricCard
              label="Data quality exceptions"
              value={summary.data_quality_exceptions}
              testId="metric-data-quality"
            />
            <MetricCard
              label="Compliance"
              value={
                summary.compliance_percentage === null
                  ? "N/A"
                  : `${summary.compliance_percentage.toFixed(1)}%`
              }
              testId="metric-compliance"
            />
          </div>

          {summary.total_tickets === 0 ? <p>No tickets yet.</p> : null}

          <p className="generated-at">
            <span aria-label="Dashboard generated at">Generated at</span>{" "}
            <span data-testid="generated-at">{formatUtc(summary.generated_at)}</span>
          </p>
        </>
      ) : null}
    </section>
  );
}
