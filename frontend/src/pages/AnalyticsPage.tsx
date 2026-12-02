import { useQuery } from "@tanstack/react-query";
import { Cpu, Info } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { apiFetch } from "@/lib/api";
import { formatINR } from "@/lib/format";
import type { ModelPerformance } from "@/types";

export function AnalyticsPage() {
  const txAnalyticsQ = useQuery({
    queryKey: ["analytics-transactions"],
    queryFn: () =>
      apiFetch<{
        by_channel: { name: string; count: number; flagged_count: number; total_value: number; avg_risk_score: number }[];
        by_category: { name: string; count: number; flagged_count: number; total_value: number; avg_risk_score: number }[];
        by_location: { name: string; count: number; flagged_count: number; avg_risk_score: number }[];
        top_indicators: { rule_code: string; factor_name: string; count: number }[];
        alert_resolution_breakdown: { status: string; count: number }[];
      }>("/analytics/transactions"),
  });

  const trendsQ = useQuery({
    queryKey: ["analytics-trends"],
    queryFn: () =>
      apiFetch<{ date: string; flagged_transactions: number; alerts_created: number; confirmed_fraud: number }[]>(
        "/analytics/fraud-trends"
      ),
  });

  const modelQ = useQuery({
    queryKey: ["model-performance"],
    queryFn: () => apiFetch<ModelPerformance>("/analytics/model-performance"),
  });

  const mp = modelQ.data;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-navy-950 dark:text-white">Risk Analytics &amp; Model Evaluation</h1>
        <p className="text-sm text-slate-500 dark:text-slate-400">
          Channel/category risk exposure, alert resolution effectiveness, and chronological ML evaluation on synthetic data.
        </p>
      </div>

      {/* Trends & Indicators */}
      <div className="grid gap-6 lg:grid-cols-12">
        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900 lg:col-span-7">
          <h2 className="text-sm font-semibold text-slate-900 dark:text-white">
            Flagged Transactions vs Confirmed Synthetic Fraud
          </h2>
          <p className="text-xs text-slate-500 mb-4">
            Distinguishing suspicious flagged activity from confirmed fraud outcomes
          </p>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={trendsQ.data || []}>
                <CartesianGrid strokeDasharray="3 3" opacity={0.3} />
                <XAxis dataKey="date" tick={{ fontSize: 10 }} minTickGap={24} />
                <YAxis tick={{ fontSize: 10 }} />
                <Tooltip />
                <Line type="monotone" dataKey="flagged_transactions" name="Flagged Txns" stroke="#F97316" dot={false} isAnimationActive={false} />
                <Line type="monotone" dataKey="confirmed_fraud" name="Confirmed Fraud" stroke="#EF4444" dot={false} isAnimationActive={false} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900 lg:col-span-5">
          <h2 className="text-sm font-semibold text-slate-900 dark:text-white">Alert Resolution Outcomes</h2>
          <p className="text-xs text-slate-500 mb-4">Investigation lifecycle distribution</p>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={txAnalyticsQ.data?.alert_resolution_breakdown || []}>
                <CartesianGrid strokeDasharray="3 3" opacity={0.3} />
                <XAxis dataKey="status" tick={{ fontSize: 10 }} />
                <YAxis tick={{ fontSize: 10 }} />
                <Tooltip />
                <Bar dataKey="count" name="Alerts" fill="#1F396B" radius={[4, 4, 0, 0]} isAnimationActive={false} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Top Triggered Rules & Channel Exposure Table */}
      <div className="grid gap-6 lg:grid-cols-2">
        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900">
          <h2 className="text-sm font-semibold text-slate-900 dark:text-white mb-3">Common Fraud Indicators Triggered</h2>
          <div className="space-y-2.5 text-xs">
            {(txAnalyticsQ.data?.top_indicators || []).map((ind) => (
              <div key={ind.rule_code} className="flex items-center justify-between rounded-lg bg-slate-50 px-3 py-2 dark:bg-slate-800">
                <div>
                  <div className="font-medium text-slate-900 dark:text-white">{ind.factor_name}</div>
                  <div className="font-mono text-[10px] text-slate-400">{ind.rule_code}</div>
                </div>
                <span className="font-mono font-bold text-navy-900 dark:text-sky-300">{ind.count}</span>
              </div>
            ))}
          </div>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900">
          <h2 className="text-sm font-semibold text-slate-900 dark:text-white mb-3">Risk Exposure by Channel</h2>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-slate-200 text-[11px] uppercase text-slate-500 dark:border-slate-800">
                <tr>
                  <th className="py-2">Channel</th>
                  <th className="py-2">Volume</th>
                  <th className="py-2">Flagged</th>
                  <th className="py-2">Avg Score</th>
                  <th className="py-2">Value</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                {(txAnalyticsQ.data?.by_channel || []).map((ch) => (
                  <tr key={ch.name}>
                    <td className="py-2 font-medium">{ch.name}</td>
                    <td className="py-2 font-mono">{ch.count}</td>
                    <td className="py-2 font-mono text-rose-600 font-semibold">{ch.flagged_count}</td>
                    <td className="py-2 font-mono">{ch.avg_risk_score}</td>
                    <td className="py-2 font-mono">{formatINR(ch.total_value)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>

      {/* ML Model Evaluation Section */}
      {mp && (
        <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900 space-y-5">
          <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 pb-4 dark:border-slate-800">
            <div>
              <h2 className="flex items-center gap-2 text-base font-bold text-navy-950 dark:text-white">
                <Cpu className="h-5 w-5 text-sky-600" />
                {mp.model_name}
              </h2>
              <p className="text-xs text-slate-500">
                {mp.dataset_label} · Train: {mp.train_samples.toLocaleString("en-IN")} · Test:{" "}
                {mp.test_samples.toLocaleString("en-IN")} · Synthetic Fraud Rate: {mp.fraud_rate_percent}%
              </p>
            </div>
            <span className="rounded-full border border-amber-200 bg-amber-50 px-3 py-1 text-[11px] font-semibold text-amber-800 dark:border-amber-800 dark:bg-amber-950/60 dark:text-amber-300">
              Synthetic-Data Evaluation Only
            </span>
          </div>

          {/* Comparison Cards */}
          <div className="grid gap-6 lg:grid-cols-2">
            {/* Isolation Forest Metrics */}
            <div className="rounded-xl border border-slate-200 p-4 dark:border-slate-800">
              <h3 className="text-xs font-semibold uppercase tracking-wide text-sky-700 dark:text-sky-300 mb-3">
                Isolation Forest (Supplementary Unsupervised ML)
              </h3>
              <div className="grid grid-cols-3 gap-3 text-xs mb-4">
                <div className="rounded bg-slate-50 p-2.5 dark:bg-slate-800">
                  <div className="text-slate-400">Precision</div>
                  <div className="font-mono text-base font-bold">
                    {(mp.isolation_forest_metrics.precision * 100).toFixed(1)}%
                  </div>
                </div>
                <div className="rounded bg-slate-50 p-2.5 dark:bg-slate-800">
                  <div className="text-slate-400">Recall / FDR</div>
                  <div className="font-mono text-base font-bold">
                    {(mp.isolation_forest_metrics.recall * 100).toFixed(1)}%
                  </div>
                </div>
                <div className="rounded bg-slate-50 p-2.5 dark:bg-slate-800">
                  <div className="text-slate-400">F1 Score</div>
                  <div className="font-mono text-base font-bold">
                    {(mp.isolation_forest_metrics.f1_score * 100).toFixed(1)}%
                  </div>
                </div>
              </div>
              <div className="text-xs text-slate-600 dark:text-slate-400 mb-2">
                False Positive Rate:{" "}
                <strong className="font-mono">
                  {(mp.isolation_forest_metrics.false_positive_rate * 100).toFixed(2)}%
                </strong>
              </div>
              <div className="grid grid-cols-2 gap-2 text-center text-xs">
                <div className="rounded border border-emerald-200 bg-emerald-50 p-2 dark:border-emerald-900 dark:bg-emerald-950/40">
                  TP: <strong className="font-mono">{mp.confusion_matrix.tp}</strong>
                </div>
                <div className="rounded border border-amber-200 bg-amber-50 p-2 dark:border-amber-900 dark:bg-amber-950/40">
                  FP: <strong className="font-mono">{mp.confusion_matrix.fp}</strong>
                </div>
                <div className="rounded border border-rose-200 bg-rose-50 p-2 dark:border-rose-900 dark:bg-rose-950/40">
                  FN: <strong className="font-mono">{mp.confusion_matrix.fn}</strong>
                </div>
                <div className="rounded border border-slate-200 bg-slate-50 p-2 dark:border-slate-700 dark:bg-slate-800">
                  TN: <strong className="font-mono">{mp.confusion_matrix.tn}</strong>
                </div>
              </div>
            </div>

            {/* Rule Engine Metrics */}
            <div className="rounded-xl border border-slate-200 p-4 dark:border-slate-800">
              <h3 className="text-xs font-semibold uppercase tracking-wide text-navy-900 dark:text-indigo-300 mb-3">
                Explainable Rule Engine (Primary Decision Mechanism ≥ 60)
              </h3>
              <div className="grid grid-cols-3 gap-3 text-xs mb-4">
                <div className="rounded bg-slate-50 p-2.5 dark:bg-slate-800">
                  <div className="text-slate-400">Precision</div>
                  <div className="font-mono text-base font-bold">
                    {(mp.rule_engine_metrics.precision * 100).toFixed(1)}%
                  </div>
                </div>
                <div className="rounded bg-slate-50 p-2.5 dark:bg-slate-800">
                  <div className="text-slate-400">Recall / FDR</div>
                  <div className="font-mono text-base font-bold">
                    {(mp.rule_engine_metrics.recall * 100).toFixed(1)}%
                  </div>
                </div>
                <div className="rounded bg-slate-50 p-2.5 dark:bg-slate-800">
                  <div className="text-slate-400">F1 Score</div>
                  <div className="font-mono text-base font-bold">
                    {(mp.rule_engine_metrics.f1_score * 100).toFixed(1)}%
                  </div>
                </div>
              </div>
              <div className="text-xs text-slate-600 dark:text-slate-400 mb-2">
                False Positive Rate:{" "}
                <strong className="font-mono">
                  {(mp.rule_engine_metrics.false_positive_rate * 100).toFixed(2)}%
                </strong>
              </div>
              <div className="grid grid-cols-2 gap-2 text-center text-xs">
                <div className="rounded border border-emerald-200 bg-emerald-50 p-2 dark:border-emerald-900 dark:bg-emerald-950/40">
                  TP: <strong className="font-mono">{mp.rule_confusion_matrix.tp}</strong>
                </div>
                <div className="rounded border border-amber-200 bg-amber-50 p-2 dark:border-amber-900 dark:bg-amber-950/40">
                  FP: <strong className="font-mono">{mp.rule_confusion_matrix.fp}</strong>
                </div>
                <div className="rounded border border-rose-200 bg-rose-50 p-2 dark:border-rose-900 dark:bg-rose-950/40">
                  FN: <strong className="font-mono">{mp.rule_confusion_matrix.fn}</strong>
                </div>
                <div className="rounded border border-slate-200 bg-slate-50 p-2 dark:border-slate-700 dark:bg-slate-800">
                  TN: <strong className="font-mono">{mp.rule_confusion_matrix.tn}</strong>
                </div>
              </div>
            </div>
          </div>

          {/* Why Isolation Forest & Limitations */}
          <div className="grid gap-4 lg:grid-cols-2 text-xs">
            <div className="rounded-lg bg-slate-50 p-4 dark:bg-slate-800/60">
              <div className="flex items-center gap-1.5 font-semibold text-slate-900 dark:text-white mb-1.5">
                <Info className="h-4 w-4 text-sky-600" /> Why Isolation Forest?
              </div>
              <p className="leading-relaxed text-slate-600 dark:text-slate-300">{mp.why_isolation_forest}</p>
            </div>
            <div className="rounded-lg bg-slate-50 p-4 dark:bg-slate-800/60">
              <div className="font-semibold text-slate-900 dark:text-white mb-1.5">Model Limitations</div>
              <ul className="list-disc pl-4 space-y-1 text-slate-600 dark:text-slate-300">
                {mp.model_limitations.map((lim) => (
                  <li key={lim}>{lim}</li>
                ))}
              </ul>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
