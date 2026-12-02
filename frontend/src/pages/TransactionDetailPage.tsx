import { useQuery } from "@tanstack/react-query";
import { Link, useParams } from "react-router-dom";
import { ArrowLeft, Cpu, MapPin, ShieldAlert, Smartphone, User } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { formatINR, formatIST } from "@/lib/format";
import { AlertStatusBadge, RiskBadge } from "@/components/ui/Badges";
import type { TransactionDetail } from "@/types";

export function TransactionDetailPage() {
  const { id } = useParams<{ id: string }>();

  const detailQ = useQuery({
    queryKey: ["transaction-detail", id],
    queryFn: () => apiFetch<TransactionDetail>(`/transactions/${id}`),
    enabled: Boolean(id),
  });

  if (detailQ.isLoading) {
    return <div className="h-96 animate-pulse rounded-xl bg-white dark:bg-slate-900" />;
  }

  if (detailQ.isError || !detailQ.data) {
    return (
      <div className="space-y-4">
        <Link to="/transactions" className="inline-flex items-center gap-1.5 text-sm font-medium text-sky-600">
          <ArrowLeft className="h-4 w-4" /> Back to Transactions
        </Link>
        <div className="rounded-xl border border-rose-200 bg-rose-50 p-6 text-sm text-rose-800 dark:border-rose-800 dark:bg-rose-950/50 dark:text-rose-200">
          Transaction record could not be loaded.
        </div>
      </div>
    );
  }

  const tx = detailQ.data;
  const ra = tx.risk_assessment;
  const avgAmt = parseFloat(tx.customer_avg_amount || "0");
  const txAmt = parseFloat(tx.amount || "0");
  const ratio = avgAmt > 0 ? (txAmt / avgAmt).toFixed(2) : "N/A";

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <Link
            to="/transactions"
            className="inline-flex items-center gap-1 rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200"
          >
            <ArrowLeft className="h-3.5 w-3.5" /> Back
          </Link>
          <div>
            <h1 className="font-mono text-xl font-bold text-navy-950 dark:text-white">{tx.transaction_ref}</h1>
            <p className="text-xs text-slate-500">{formatIST(tx.occurred_at)}</p>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <RiskBadge level={ra.risk_level} score={ra.risk_score} />
          {tx.alert && (
            <Link to={`/alerts?selected=${tx.alert.id}`} className="inline-flex items-center gap-1.5">
              <AlertStatusBadge status={tx.alert.status} />
            </Link>
          )}
        </div>
      </div>

      {/* Top Grid: Risk Gauge & Explainability + Metadata */}
      <div className="grid gap-6 lg:grid-cols-12">
        <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900 lg:col-span-7 space-y-5">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-sm font-semibold text-slate-900 dark:text-white">Explainable Risk Assessment</h2>
              <p className="text-xs text-slate-500">Rule Version: {ra.rule_version} · Heuristic Indicator (0–100)</p>
            </div>
            <div className="text-right">
              <div className="font-mono text-3xl font-bold tabular-nums text-navy-950 dark:text-white">
                {ra.risk_score}
                <span className="text-sm font-normal text-slate-400">/100</span>
              </div>
            </div>
          </div>

          {/* Risk Meter Bar */}
          <div>
            <div className="h-3 w-full overflow-hidden rounded-full bg-slate-100 dark:bg-slate-800">
              <div
                className={`h-full transition-all ${
                  ra.risk_score >= 80
                    ? "bg-rose-600"
                    : ra.risk_score >= 60
                    ? "bg-orange-500"
                    : ra.risk_score >= 30
                    ? "bg-amber-500"
                    : "bg-emerald-500"
                }`}
                style={{ width: `${ra.risk_score}%` }}
              />
            </div>
            <div className="mt-1.5 flex justify-between text-[10px] font-medium text-slate-400">
              <span>0–29 Low</span>
              <span>30–59 Medium</span>
              <span>60–79 High</span>
              <span>80–100 Critical</span>
            </div>
          </div>

          {/* Contributing Factors */}
          <div>
            <h3 className="text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">
              Contributing Risk Factors ({ra.factors.length})
            </h3>
            {ra.factors.length === 0 ? (
              <div className="mt-2 rounded-lg border border-emerald-200 bg-emerald-50/70 p-3 text-xs text-emerald-800 dark:border-emerald-900 dark:bg-emerald-950/40 dark:text-emerald-200">
                No heuristic risk rules were triggered for this transaction.
              </div>
            ) : (
              <div className="mt-2 space-y-2.5">
                {ra.factors.map((f, idx) => (
                  <div
                    key={`${f.rule_code}-${idx}`}
                    className="rounded-lg border border-slate-200 bg-slate-50/70 p-3 dark:border-slate-800 dark:bg-slate-950/60"
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="text-xs font-semibold text-slate-900 dark:text-white">{f.factor_name}</span>
                      <span className="rounded bg-rose-100 px-2 py-0.5 font-mono text-xs font-bold text-rose-700 dark:bg-rose-950 dark:text-rose-300">
                        +{f.points} pts
                      </span>
                    </div>
                    <p className="mt-1 text-xs text-slate-600 dark:text-slate-400">{f.evidence}</p>
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* ML Signal & Recommended Action */}
          <div className="grid gap-3 sm:grid-cols-2">
            <div className="rounded-lg border border-slate-200 p-3.5 dark:border-slate-800">
              <div className="flex items-center gap-1.5 text-xs font-semibold text-slate-700 dark:text-slate-300">
                <Cpu className="h-4 w-4 text-sky-600" />
                ML Isolation Forest Signal
              </div>
              <div className="mt-2 flex items-baseline justify-between">
                <span className="font-mono text-lg font-bold tabular-nums">{ra.ml_anomaly_score.toFixed(3)}</span>
                <span
                  className={`rounded px-2 py-0.5 text-[11px] font-semibold ${
                    ra.ml_is_anomaly
                      ? "bg-rose-100 text-rose-700 dark:bg-rose-950 dark:text-rose-300"
                      : "bg-emerald-100 text-emerald-700 dark:bg-emerald-950 dark:text-emerald-300"
                  }`}
                >
                  {ra.ml_is_anomaly ? "Anomaly Detected" : "Within Normal Cluster"}
                </span>
              </div>
            </div>

            <div className="rounded-lg border border-slate-200 p-3.5 dark:border-slate-800">
              <div className="flex items-center gap-1.5 text-xs font-semibold text-slate-700 dark:text-slate-300">
                <ShieldAlert className="h-4 w-4 text-orange-500" />
                Recommended Action
              </div>
              <p className="mt-1.5 text-xs text-slate-600 dark:text-slate-300">{ra.recommended_action}</p>
            </div>
          </div>
        </div>

        {/* Right Column: Metadata & Customer Baseline */}
        <div className="space-y-6 lg:col-span-5">
          <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900">
            <h2 className="text-sm font-semibold text-slate-900 dark:text-white mb-4">Transaction Metadata</h2>
            <dl className="grid grid-cols-2 gap-y-3 gap-x-4 text-xs">
              <div>
                <dt className="text-slate-400">Amount</dt>
                <dd className="font-mono text-sm font-bold text-slate-900 dark:text-white">{formatINR(tx.amount)}</dd>
              </div>
              <div>
                <dt className="text-slate-400">Status / Channel</dt>
                <dd className="font-medium text-slate-800 dark:text-slate-200">
                  {tx.status} · {tx.channel}
                </dd>
              </div>
              <div>
                <dt className="text-slate-400">Merchant</dt>
                <dd className="font-medium text-slate-800 dark:text-slate-200">{tx.merchant_name}</dd>
              </div>
              <div>
                <dt className="text-slate-400">Category</dt>
                <dd className="font-medium text-slate-800 dark:text-slate-200">{tx.merchant_category}</dd>
              </div>
              <div>
                <dt className="text-slate-400 flex items-center gap-1"><MapPin className="h-3 w-3" /> Location</dt>
                <dd className="font-medium text-slate-800 dark:text-slate-200">
                  {tx.city}, {tx.country}
                </dd>
              </div>
              <div>
                <dt className="text-slate-400 flex items-center gap-1"><Smartphone className="h-3 w-3" /> Device</dt>
                <dd className="font-mono font-medium text-slate-800 dark:text-slate-200">{tx.device_id}</dd>
              </div>
              <div>
                <dt className="text-slate-400">Account</dt>
                <dd className="font-mono text-slate-700 dark:text-slate-300">{tx.account_number_masked}</dd>
              </div>
              <div>
                <dt className="text-slate-400">Coordinates</dt>
                <dd className="font-mono text-slate-700 dark:text-slate-300">
                  {Number(tx.latitude).toFixed(3)}, {Number(tx.longitude).toFixed(3)}
                </dd>
              </div>
            </dl>
          </div>

          <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900">
            <div className="flex items-center justify-between mb-3">
              <h2 className="flex items-center gap-1.5 text-sm font-semibold text-slate-900 dark:text-white">
                <User className="h-4 w-4 text-sky-600" />
                Customer Spending Comparison
              </h2>
              <Link to={`/customers?selected=${tx.customer_id}`} className="text-xs font-semibold text-sky-600 hover:underline">
                Full Profile
              </Link>
            </div>
            <div className="grid grid-cols-2 gap-3 text-xs">
              <div className="rounded-lg bg-slate-50 p-3 dark:bg-slate-800">
                <div className="text-slate-400">Customer</div>
                <div className="font-semibold text-slate-900 dark:text-white">{tx.customer_name}</div>
                <div className="text-[11px] text-slate-500">{tx.customer_code} · {tx.customer_city}</div>
              </div>
              <div className="rounded-lg bg-slate-50 p-3 dark:bg-slate-800">
                <div className="text-slate-400">Prior Avg Spend</div>
                <div className="font-mono font-bold text-slate-900 dark:text-white">{formatINR(avgAmt)}</div>
                <div className="text-[11px] text-slate-500">
                  {tx.customer_tx_count_before} prior txns ({ratio}x ratio)
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Related Customer Transactions */}
      <div className="rounded-xl border border-slate-200 bg-white shadow-sm dark:border-slate-800 dark:bg-slate-900">
        <div className="border-b border-slate-100 px-5 py-3.5 dark:border-slate-800">
          <h2 className="text-sm font-semibold text-slate-900 dark:text-white">Related Customer Transactions</h2>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50 text-[11px] uppercase text-slate-500 dark:bg-slate-950">
              <tr>
                <th className="px-4 py-2.5">Ref</th>
                <th className="px-4 py-2.5">Amount</th>
                <th className="px-4 py-2.5">Channel</th>
                <th className="px-4 py-2.5">City</th>
                <th className="px-4 py-2.5">Timestamp (IST)</th>
                <th className="px-4 py-2.5">Risk</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
              {tx.related_transactions.map((rt) => (
                <tr key={rt.id} className="hover:bg-slate-50 dark:hover:bg-slate-800/50">
                  <td className="px-4 py-2.5 font-mono">
                    <Link to={`/transactions/${rt.id}`} className="font-semibold text-sky-600 hover:underline">
                      {rt.transaction_ref}
                    </Link>
                  </td>
                  <td className="px-4 py-2.5 font-mono font-semibold">{formatINR(rt.amount)}</td>
                  <td className="px-4 py-2.5">{rt.channel}</td>
                  <td className="px-4 py-2.5">{rt.city}</td>
                  <td className="px-4 py-2.5">{formatIST(rt.occurred_at)}</td>
                  <td className="px-4 py-2.5">
                    <RiskBadge level={rt.risk_level} score={rt.risk_score} />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
