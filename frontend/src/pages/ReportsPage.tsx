import { useQuery } from "@tanstack/react-query";
import { Download, FileSpreadsheet, Printer } from "lucide-react";
import { apiFetch, downloadCsvReport } from "@/lib/api";
import { formatINR } from "@/lib/format";
import { useToast } from "@/components/ui/Toast";
import type { DashboardSummary, ModelPerformance } from "@/types";

export function ReportsPage() {
  const { notify } = useToast();

  const summaryQ = useQuery({
    queryKey: ["report-summary"],
    queryFn: () => apiFetch<DashboardSummary>("/analytics/summary"),
  });

  const distQ = useQuery({
    queryKey: ["report-dist"],
    queryFn: () => apiFetch<{ risk_level: string; count: number; total_value: number }[]>("/analytics/risk-distribution"),
  });

  const modelQ = useQuery({
    queryKey: ["report-model"],
    queryFn: () => apiFetch<ModelPerformance>("/analytics/model-performance"),
  });

  const exportCsv = async (path: string, filename: string, label: string) => {
    try {
      await downloadCsvReport(path, filename);
      notify(`${label} exported and logged to audit trail`, "success");
    } catch (err) {
      notify(err instanceof Error ? err.message : "Export failed", "error");
    }
  };

  return (
    <div className="space-y-6">
      <div className="no-print flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-navy-950 dark:text-white">Risk &amp; Compliance Reports</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Download CSV datasets or print an executive risk summary for governance review.
          </p>
        </div>
        <button
          type="button"
          onClick={() => window.print()}
          className="inline-flex items-center gap-2 rounded-lg bg-navy-900 px-4 py-2 text-xs font-semibold text-white hover:bg-navy-800 dark:bg-sky-600"
        >
          <Printer className="h-4 w-4" />
          Print Executive Report
        </button>
      </div>

      {/* Downloadable CSV Reports */}
      <div className="no-print grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900">
          <FileSpreadsheet className="h-6 w-6 text-sky-600" />
          <h2 className="mt-3 text-sm font-semibold text-slate-900 dark:text-white">Transaction Monitoring CSV</h2>
          <p className="mt-1 text-xs text-slate-500">
            Full ledger of monitored transactions with risk scores, ML anomaly flags, and IST timestamps.
          </p>
          <button
            type="button"
            onClick={() => exportCsv("/transactions/export", "finguard_transactions_report.csv", "Transactions report")}
            className="mt-4 inline-flex items-center gap-1.5 rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-semibold hover:bg-slate-50 dark:border-slate-700 dark:hover:bg-slate-800"
          >
            <Download className="h-3.5 w-3.5" /> Download CSV
          </button>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900">
          <FileSpreadsheet className="h-6 w-6 text-rose-600" />
          <h2 className="mt-3 text-sm font-semibold text-slate-900 dark:text-white">Fraud Alerts &amp; Outcomes CSV</h2>
          <p className="mt-1 text-xs text-slate-500">
            Escalated alerts with analyst assignments, investigation statuses, and resolution reasons.
          </p>
          <button
            type="button"
            onClick={() => exportCsv("/alerts/export", "finguard_fraud_alerts_report.csv", "Fraud alerts report")}
            className="mt-4 inline-flex items-center gap-1.5 rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-semibold hover:bg-slate-50 dark:border-slate-700 dark:hover:bg-slate-800"
          >
            <Download className="h-3.5 w-3.5" /> Download CSV
          </button>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900">
          <FileSpreadsheet className="h-6 w-6 text-emerald-600" />
          <h2 className="mt-3 text-sm font-semibold text-slate-900 dark:text-white">High &amp; Critical Alerts CSV</h2>
          <p className="mt-1 text-xs text-slate-500">
            Filtered export of critical-severity transactions requiring heightened supervisory review.
          </p>
          <button
            type="button"
            onClick={() =>
              exportCsv(
                "/transactions/export?risk_level=CRITICAL",
                "finguard_critical_transactions.csv",
                "Critical transactions report"
              )
            }
            className="mt-4 inline-flex items-center gap-1.5 rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-semibold hover:bg-slate-50 dark:border-slate-700 dark:hover:bg-slate-800"
          >
            <Download className="h-3.5 w-3.5" /> Download CSV
          </button>
        </div>
      </div>

      {/* Printable Executive Risk Summary */}
      <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900 space-y-5">
        <div className="border-b border-slate-200 pb-4 dark:border-slate-800">
          <h2 className="text-lg font-bold text-navy-950 dark:text-white">
            FinGuard Executive Risk &amp; Model Governance Summary
          </h2>
          <p className="text-xs text-slate-500">
            Synthetic Dataset Portfolio Report · Monitored Currency: INR · Alert Threshold ≥{" "}
            {summaryQ.data?.alert_threshold ?? 60}/100
          </p>
        </div>

        {summaryQ.data && (
          <div className="grid grid-cols-2 gap-4 sm:grid-cols-4 text-xs">
            <div>
              <div className="text-slate-400">Monitored Volume</div>
              <div className="font-mono text-base font-bold">{summaryQ.data.total_transactions.toLocaleString("en-IN")}</div>
              <div className="text-slate-500">{formatINR(summaryQ.data.total_transaction_value)}</div>
            </div>
            <div>
              <div className="text-slate-400">Flagged Transactions</div>
              <div className="font-mono text-base font-bold text-orange-600">{summaryQ.data.flagged_transactions}</div>
              <div className="text-slate-500">{formatINR(summaryQ.data.flagged_transaction_value)} exposure</div>
            </div>
            <div>
              <div className="text-slate-400">Open / Under Review</div>
              <div className="font-mono text-base font-bold text-rose-600">
                {summaryQ.data.open_fraud_alerts} / {summaryQ.data.under_review_alerts}
              </div>
            </div>
            <div>
              <div className="text-slate-400">Confirmed / False Positives</div>
              <div className="font-mono text-base font-bold">
                {summaryQ.data.confirmed_synthetic_fraud_cases} / {summaryQ.data.false_positive_cases}
              </div>
            </div>
          </div>
        )}

        <div>
          <h3 className="text-xs font-semibold uppercase tracking-wide text-slate-500 mb-2">Risk Tier Distribution</h3>
          <table className="w-full text-left text-xs border border-slate-200 dark:border-slate-800">
            <thead className="bg-slate-50 dark:bg-slate-950">
              <tr>
                <th className="px-3 py-2">Risk Tier</th>
                <th className="px-3 py-2">Transaction Count</th>
                <th className="px-3 py-2">Total Value (INR)</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
              {(distQ.data || []).map((d) => (
                <tr key={d.risk_level}>
                  <td className="px-3 py-2 font-semibold">{d.risk_level}</td>
                  <td className="px-3 py-2 font-mono">{d.count.toLocaleString("en-IN")}</td>
                  <td className="px-3 py-2 font-mono">{formatINR(d.total_value)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        {modelQ.data && (
          <div className="text-xs text-slate-600 dark:text-slate-300">
            <strong>Model Evaluation (Chronological Synthetic Test Split):</strong> Rule Engine Precision{" "}
            {(modelQ.data.rule_engine_metrics.precision * 100).toFixed(1)}%, Recall{" "}
            {(modelQ.data.rule_engine_metrics.recall * 100).toFixed(1)}%, FPR{" "}
            {(modelQ.data.rule_engine_metrics.false_positive_rate * 100).toFixed(2)}%. Isolation Forest Precision{" "}
            {(modelQ.data.isolation_forest_metrics.precision * 100).toFixed(1)}%, Recall{" "}
            {(modelQ.data.isolation_forest_metrics.recall * 100).toFixed(1)}%, FPR{" "}
            {(modelQ.data.isolation_forest_metrics.false_positive_rate * 100).toFixed(2)}%.
          </div>
        )}
      </div>
    </div>
  );
}
