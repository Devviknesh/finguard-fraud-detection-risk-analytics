import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import {
  AlertTriangle,
  ArrowUpRight,
  Banknote,
  CheckCircle,
  Filter,
  Flame,
  ShieldAlert,
  TrendingUp,
} from "lucide-react";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { apiFetch } from "@/lib/api";
import { formatCompactINR, formatINR, formatIST } from "@/lib/format";
import { AlertStatusBadge, RiskBadge } from "@/components/ui/Badges";
import type { DashboardSummary, FraudAlertItem, TransactionItem } from "@/types";

const RISK_COLORS: Record<string, string> = {
  LOW: "#10B981",
  MEDIUM: "#F59E0B",
  HIGH: "#F97316",
  CRITICAL: "#EF4444",
};

export function DashboardPage() {
  const [riskFilter, setRiskFilter] = useState("");
  const [daysFilter, setDaysFilter] = useState("90");

  const startDateIso = (() => {
    if (daysFilter === "all") return "";
    const anchor = new Date("2026-12-02T00:00:00Z");
    anchor.setUTCDate(anchor.getUTCDate() - Number(daysFilter));
    return anchor.toISOString();
  })();

  const queryParams = new URLSearchParams();
  if (startDateIso) queryParams.set("start_date", startDateIso);
  if (riskFilter) queryParams.set("risk_level", riskFilter);
  const qs = queryParams.toString() ? `?${queryParams.toString()}` : "";

  const dateOnlyParams = new URLSearchParams();
  if (startDateIso) dateOnlyParams.set("start_date", startDateIso);
  const dateQs = dateOnlyParams.toString() ? `?${dateOnlyParams.toString()}` : "";

  const summaryQ = useQuery({
    queryKey: ["dashboard-summary", riskFilter, daysFilter],
    queryFn: () => apiFetch<DashboardSummary>(`/analytics/summary${qs}`),
  });

  const trendsQ = useQuery({
    queryKey: ["fraud-trends", daysFilter],
    queryFn: () =>
      apiFetch<
        {
          date: string;
          total_transactions: number;
          flagged_transactions: number;
          total_value: number;
          alerts_created: number;
        }[]
      >(`/analytics/fraud-trends${dateQs}`),
  });

  const distQ = useQuery({
    queryKey: ["risk-distribution", daysFilter],
    queryFn: () =>
      apiFetch<{ risk_level: string; count: number; total_value: number }[]>(
        `/analytics/risk-distribution${dateQs}`
      ),
  });

  const analyticsQ = useQuery({
    queryKey: ["tx-analytics", daysFilter],
    queryFn: () =>
      apiFetch<{
        by_channel: { name: string; count: number; flagged_count: number; total_value: number }[];
        by_category: { name: string; count: number; flagged_count: number; total_value: number }[];
        by_location: { name: string; count: number; flagged_count: number }[];
      }>(`/analytics/transactions${dateQs}`),
  });

  const recentSuspiciousQ = useQuery({
    queryKey: ["recent-suspicious", riskFilter],
    queryFn: () =>
      apiFetch<{ items: TransactionItem[] }>(
        `/transactions?risk_level=${riskFilter || "CRITICAL"}&page=1&page_size=6`
      ),
  });

  const recentAlertsQ = useQuery({
    queryKey: ["recent-alerts", riskFilter],
    queryFn: () =>
      apiFetch<{ items: FraudAlertItem[] }>(
        `/alerts?${riskFilter ? `risk_level=${riskFilter}&` : ""}page=1&page_size=6`
      ),
  });

  const summary = summaryQ.data;

  const kpis = summary
    ? [
        {
          label: "Total Transactions",
          value: summary.total_transactions.toLocaleString("en-IN"),
          sub: `${formatCompactINR(summary.total_transaction_value)} total volume`,
          icon: TrendingUp,
          accent: "text-navy-900 dark:text-sky-300",
        },
        {
          label: "Flagged Transactions",
          value: summary.flagged_transactions.toLocaleString("en-IN"),
          sub: `Threshold ≥ ${summary.alert_threshold}/100`,
          icon: AlertTriangle,
          accent: "text-orange-600 dark:text-orange-400",
        },
        {
          label: "High / Critical Risk",
          value: `${summary.high_risk_transactions} / ${summary.critical_risk_transactions}`,
          sub: "High vs Critical severity",
          icon: Flame,
          accent: "text-rose-600 dark:text-rose-400",
        },
        {
          label: "Open Fraud Alerts",
          value: summary.open_fraud_alerts.toLocaleString("en-IN"),
          sub: `${summary.under_review_alerts} currently under review`,
          icon: ShieldAlert,
          accent: "text-rose-600 dark:text-rose-400",
        },
        {
          label: "Confirmed Synthetic Fraud",
          value: summary.confirmed_synthetic_fraud_cases.toLocaleString("en-IN"),
          sub: `${summary.false_positive_cases} false positives cleared`,
          icon: CheckCircle,
          accent: "text-emerald-600 dark:text-emerald-400",
        },
        {
          label: "Flagged Exposure Value",
          value: formatCompactINR(summary.flagged_transaction_value),
          sub: "Monitored exposure (not prevented loss)",
          icon: Banknote,
          accent: "text-amber-600 dark:text-amber-400",
        },
      ]
    : [];

  return (
    <div className="space-y-6">
      {/* Page Header & Filters */}
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-navy-950 dark:text-white">Executive Risk Dashboard</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Real-time overview of synthetic transaction monitoring, fraud exposure, and investigation backlog.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <div className="flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs dark:border-slate-700 dark:bg-slate-900">
            <Filter className="h-3.5 w-3.5 text-slate-400" />
            <select
              aria-label="Date range filter"
              value={daysFilter}
              onChange={(e) => setDaysFilter(e.target.value)}
              className="bg-transparent font-medium text-slate-700 focus:outline-none dark:text-slate-200"
            >
              <option value="90">Last 90 Days</option>
              <option value="30">Last 30 Days</option>
              <option value="14">Last 14 Days</option>
              <option value="all">All Time</option>
            </select>
          </div>

          <select
            aria-label="Risk level filter"
            value={riskFilter}
            onChange={(e) => setRiskFilter(e.target.value)}
            className="rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 focus:outline-none dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200"
          >
            <option value="">All Risk Levels</option>
            <option value="CRITICAL">Critical Only</option>
            <option value="HIGH">High Only</option>
            <option value="MEDIUM">Medium Only</option>
            <option value="LOW">Low Only</option>
          </select>

          <Link
            to="/simulator"
            className="inline-flex items-center gap-1.5 rounded-lg bg-navy-900 px-3.5 py-2 text-xs font-semibold text-white hover:bg-navy-800 dark:bg-sky-600 dark:hover:bg-sky-500"
          >
            Simulate Transaction
            <ArrowUpRight className="h-3.5 w-3.5" />
          </Link>
        </div>
      </div>

      {/* Error banner */}
      {summaryQ.isError && (
        <div className="rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-800 dark:border-rose-800 dark:bg-rose-950/50 dark:text-rose-200">
          Failed to load dashboard metrics. Please ensure the API server is running.
        </div>
      )}

      {/* KPI Grid */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {summaryQ.isLoading
          ? Array.from({ length: 6 }).map((_, idx) => (
              <div
                key={idx}
                className="h-28 animate-pulse rounded-xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900"
              />
            ))
          : kpis.map((kpi) => {
              const Icon = kpi.icon;
              return (
                <div
                  key={kpi.label}
                  className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900"
                >
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">
                      {kpi.label}
                    </span>
                    <Icon className={`h-4 w-4 ${kpi.accent}`} />
                  </div>
                  <div className="mt-2 text-2xl font-bold tracking-tight text-slate-900 tabular-nums dark:text-white">
                    {kpi.value}
                  </div>
                  <div className="mt-1 text-xs text-slate-500 dark:text-slate-400">{kpi.sub}</div>
                </div>
              );
            })}
      </div>

      {/* Charts Row 1 */}
      <div className="grid gap-6 lg:grid-cols-12">
        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900 lg:col-span-8">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h2 className="text-sm font-semibold text-slate-900 dark:text-white">
                Transaction Volume & Flagged Activity Trend
              </h2>
              <p className="text-xs text-slate-500">Daily IST volume vs flagged transactions</p>
            </div>
          </div>
          <div className="h-72 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={trendsQ.data || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" opacity={0.4} />
                <XAxis dataKey="date" tick={{ fontSize: 11 }} minTickGap={24} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Area
                  type="monotone"
                  dataKey="total_transactions"
                  name="Total Txns"
                  stroke="#1E3A8A"
                  fill="#3B82F6"
                  fillOpacity={0.15}
                  isAnimationActive={false}
                />
                <Area
                  type="monotone"
                  dataKey="flagged_transactions"
                  name="Flagged Txns"
                  stroke="#EF4444"
                  fill="#EF4444"
                  fillOpacity={0.25}
                  isAnimationActive={false}
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900 lg:col-span-4">
          <h2 className="text-sm font-semibold text-slate-900 dark:text-white">Risk Score Distribution</h2>
          <p className="text-xs text-slate-500 mb-4">Transactions across heuristic risk tiers</p>
          <div className="h-56 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={distQ.data || []}
                  dataKey="count"
                  nameKey="risk_level"
                  cx="50%"
                  cy="50%"
                  innerRadius={48}
                  outerRadius={78}
                  paddingAngle={3}
                >
                  {(distQ.data || []).map((entry) => (
                    <Cell key={entry.risk_level} fill={RISK_COLORS[entry.risk_level] || "#64748B"} />
                  ))}
                </Pie>
                <Tooltip />
              </PieChart>
            </ResponsiveContainer>
          </div>
          <div className="mt-2 grid grid-cols-2 gap-2 text-xs">
            {(distQ.data || []).map((d) => (
              <div key={d.risk_level} className="flex items-center justify-between rounded bg-slate-50 px-2.5 py-1.5 dark:bg-slate-800">
                <span className="flex items-center gap-1.5 font-medium">
                  <span
                    className="h-2 w-2 rounded-full"
                    style={{ backgroundColor: RISK_COLORS[d.risk_level] || "#64748B" }}
                  />
                  {d.risk_level}
                </span>
                <span className="font-mono font-semibold tabular-nums">{d.count}</span>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Charts Row 2 */}
      <div className="grid gap-6 lg:grid-cols-3">
        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900">
          <h2 className="text-sm font-semibold text-slate-900 dark:text-white">Channel Distribution</h2>
          <p className="text-xs text-slate-500 mb-4">Transactions by Indian banking rail</p>
          <div className="h-56">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={analyticsQ.data?.by_channel || []} layout="vertical">
                <CartesianGrid strokeDasharray="3 3" opacity={0.3} />
                <XAxis type="number" tick={{ fontSize: 10 }} />
                <YAxis type="category" dataKey="name" width={100} tick={{ fontSize: 10 }} />
                <Tooltip />
                <Bar dataKey="count" name="Total" fill="#1F396B" radius={[0, 4, 4, 0]} />
                <Bar dataKey="flagged_count" name="Flagged" fill="#EF4444" radius={[0, 4, 4, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900">
          <h2 className="text-sm font-semibold text-slate-900 dark:text-white">Flagged Activity by City</h2>
          <p className="text-xs text-slate-500 mb-4">Top locations generating risk flags</p>
          <div className="h-56">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={(analyticsQ.data?.by_location || []).slice(0, 7)}>
                <CartesianGrid strokeDasharray="3 3" opacity={0.3} />
                <XAxis dataKey="name" tick={{ fontSize: 10 }} />
                <YAxis tick={{ fontSize: 10 }} />
                <Tooltip />
                <Bar dataKey="flagged_count" name="Flagged Txns" fill="#F97316" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900">
          <h2 className="text-sm font-semibold text-slate-900 dark:text-white">Value by Merchant Category</h2>
          <p className="text-xs text-slate-500 mb-4">Top merchant categories (INR)</p>
          <div className="h-56">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={(analyticsQ.data?.by_category || []).slice(0, 6)} layout="vertical">
                <CartesianGrid strokeDasharray="3 3" opacity={0.3} />
                <XAxis type="number" tick={{ fontSize: 10 }} />
                <YAxis type="category" dataKey="name" width={115} tick={{ fontSize: 10 }} />
                <Tooltip formatter={(val: number) => formatINR(val)} />
                <Bar dataKey="total_value" name="Value (INR)" fill="#0284C7" radius={[0, 4, 4, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Recent Tables */}
      <div className="grid gap-6 lg:grid-cols-2">
        {/* Recent Suspicious Transactions */}
        <div className="rounded-xl border border-slate-200 bg-white shadow-sm dark:border-slate-800 dark:bg-slate-900">
          <div className="flex items-center justify-between border-b border-slate-100 px-5 py-4 dark:border-slate-800">
            <h2 className="text-sm font-semibold text-slate-900 dark:text-white">Recent High-Risk Transactions</h2>
            <Link to="/transactions" className="text-xs font-semibold text-sky-600 hover:underline dark:text-sky-400">
              View All
            </Link>
          </div>
          <div className="divide-y divide-slate-100 dark:divide-slate-800">
            {(recentSuspiciousQ.data?.items || []).map((tx) => (
              <Link
                key={tx.id}
                to={`/transactions/${tx.id}`}
                className="flex items-center justify-between px-5 py-3 hover:bg-slate-50 dark:hover:bg-slate-800/50"
              >
                <div className="min-w-0">
                  <div className="flex items-center gap-2">
                    <span className="font-mono text-xs font-semibold text-navy-900 dark:text-sky-300">
                      {tx.transaction_ref}
                    </span>
                    <span className="text-xs text-slate-500">· {tx.channel}</span>
                  </div>
                  <div className="text-xs text-slate-600 truncate dark:text-slate-400">
                    {tx.customer_name} · {tx.city} · {formatIST(tx.occurred_at)}
                  </div>
                </div>
                <div className="text-right shrink-0 ml-3">
                  <div className="font-mono text-xs font-bold tabular-nums text-slate-900 dark:text-white">
                    {formatINR(tx.amount)}
                  </div>
                  <div className="mt-0.5">
                    <RiskBadge level={tx.risk_level} score={tx.risk_score} />
                  </div>
                </div>
              </Link>
            ))}
          </div>
        </div>

        {/* Recent Fraud Alerts */}
        <div className="rounded-xl border border-slate-200 bg-white shadow-sm dark:border-slate-800 dark:bg-slate-900">
          <div className="flex items-center justify-between border-b border-slate-100 px-5 py-4 dark:border-slate-800">
            <h2 className="text-sm font-semibold text-slate-900 dark:text-white">Recent Fraud Alerts</h2>
            <Link to="/alerts" className="text-xs font-semibold text-sky-600 hover:underline dark:text-sky-400">
              Open Queue
            </Link>
          </div>
          <div className="divide-y divide-slate-100 dark:divide-slate-800">
            {(recentAlertsQ.data?.items || []).map((al) => (
              <Link
                key={al.id}
                to={`/alerts?selected=${al.id}`}
                className="flex items-center justify-between px-5 py-3 hover:bg-slate-50 dark:hover:bg-slate-800/50"
              >
                <div className="min-w-0">
                  <div className="flex items-center gap-2">
                    <span className="font-mono text-xs font-semibold text-navy-900 dark:text-sky-300">
                      {al.alert_ref}
                    </span>
                    <AlertStatusBadge status={al.status} />
                  </div>
                  <div className="text-xs text-slate-600 truncate dark:text-slate-400">
                    {al.customer_name} · {al.transaction_ref} · {formatINR(al.amount)}
                  </div>
                </div>
                <div className="shrink-0 ml-3">
                  <RiskBadge level={al.risk_level} score={al.risk_score} />
                </div>
              </Link>
            ))}
          </div>
        </div>
      </div>

      {/* Explicit Exposure Disclaimer */}
      <div className="rounded-xl border border-slate-200 bg-white px-4 py-3 text-xs text-slate-500 dark:border-slate-800 dark:bg-slate-900 dark:text-slate-400">
        <strong>Note:</strong> {summary?.disclaimer}
      </div>
    </div>
  );
}
