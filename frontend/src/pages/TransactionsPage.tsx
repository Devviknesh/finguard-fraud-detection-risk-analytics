import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { useNavigate } from "react-router-dom";
import { ArrowUpDown, ChevronLeft, ChevronRight, Download, Search } from "lucide-react";
import { apiFetch, downloadCsvReport } from "@/lib/api";
import { formatINR, formatIST } from "@/lib/format";
import { AlertStatusBadge, RiskBadge } from "@/components/ui/Badges";
import { useToast } from "@/components/ui/Toast";
import type { TransactionItem } from "@/types";

export function TransactionsPage() {
  const navigate = useNavigate();
  const { notify } = useToast();

  const [search, setSearch] = useState("");
  const [riskLevel, setRiskLevel] = useState("");
  const [channel, setChannel] = useState("");
  const [city, setCity] = useState("");
  const [reviewStatus, setReviewStatus] = useState("");
  const [minAmount, setMinAmount] = useState("");
  const [maxAmount, setMaxAmount] = useState("");
  const [sortBy, setSortBy] = useState("occurred_at");
  const [sortDir, setSortDir] = useState<"asc" | "desc">("desc");
  const [page, setPage] = useState(1);
  const pageSize = 20;

  const params = new URLSearchParams({
    page: String(page),
    page_size: String(pageSize),
    sort_by: sortBy,
    sort_dir: sortDir,
  });
  if (search.trim()) params.set("search", search.trim());
  if (riskLevel) params.set("risk_level", riskLevel);
  if (channel) params.set("channel", channel);
  if (city.trim()) params.set("city", city.trim());
  if (reviewStatus) params.set("review_status", reviewStatus);
  if (minAmount) params.set("min_amount", minAmount);
  if (maxAmount) params.set("max_amount", maxAmount);

  const txQuery = useQuery({
    queryKey: ["transactions", params.toString()],
    queryFn: () =>
      apiFetch<{ items: TransactionItem[]; total: number; page: number; page_size: number }>(
        `/transactions?${params.toString()}`
      ),
  });

  const handleSort = (col: string) => {
    if (sortBy === col) {
      setSortDir((prev) => (prev === "desc" ? "asc" : "desc"));
    } else {
      setSortBy(col);
      setSortDir("desc");
    }
    setPage(1);
  };

  const handleExport = async () => {
    try {
      const exportParams = new URLSearchParams();
      if (riskLevel) exportParams.set("risk_level", riskLevel);
      if (channel) exportParams.set("channel", channel);
      const qs = exportParams.toString() ? `?${exportParams.toString()}` : "";
      await downloadCsvReport(`/transactions/export${qs}`, "finguard_transactions_report.csv");
      notify("Transactions CSV exported and logged to audit trail", "success");
    } catch (err) {
      notify(err instanceof Error ? err.message : "Export failed", "error");
    }
  };

  const totalPages = Math.max(1, Math.ceil((txQuery.data?.total || 0) / pageSize));

  return (
    <div className="space-y-5">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl font-bold text-navy-950 dark:text-white">Transaction Monitoring</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Search, filter, and inspect banking transactions evaluated by FinGuard&apos;s rule &amp; ML engines.
          </p>
        </div>
        <button
          type="button"
          onClick={handleExport}
          className="inline-flex items-center gap-2 rounded-lg border border-slate-300 bg-white px-4 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200 dark:hover:bg-slate-800"
        >
          <Download className="h-4 w-4" />
          Export CSV
        </button>
      </div>

      {/* Filters */}
      <div className="grid gap-3 rounded-xl border border-slate-200 bg-white p-4 shadow-sm dark:border-slate-800 dark:bg-slate-900 sm:grid-cols-2 lg:grid-cols-4">
        <div className="relative">
          <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
          <input
            type="text"
            value={search}
            onChange={(e) => {
              setSearch(e.target.value);
              setPage(1);
            }}
            placeholder="Search TXN ref, customer, merchant..."
            className="w-full rounded-lg border border-slate-300 bg-white py-2 pl-9 pr-3 text-xs dark:border-slate-700 dark:bg-slate-950"
          />
        </div>

        <select
          aria-label="Filter by risk level"
          value={riskLevel}
          onChange={(e) => {
            setRiskLevel(e.target.value);
            setPage(1);
          }}
          className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs dark:border-slate-700 dark:bg-slate-950"
        >
          <option value="">All Risk Levels</option>
          <option value="CRITICAL">Critical</option>
          <option value="HIGH">High</option>
          <option value="MEDIUM">Medium</option>
          <option value="LOW">Low</option>
        </select>

        <select
          aria-label="Filter by channel"
          value={channel}
          onChange={(e) => {
            setChannel(e.target.value);
            setPage(1);
          }}
          className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs dark:border-slate-700 dark:bg-slate-950"
        >
          <option value="">All Channels</option>
          <option value="UPI">UPI</option>
          <option value="DEBIT_CARD">Debit Card</option>
          <option value="CREDIT_CARD">Credit Card</option>
          <option value="ATM_WITHDRAWAL">ATM Withdrawal</option>
          <option value="IMPS">IMPS</option>
          <option value="NEFT">NEFT</option>
          <option value="ONLINE_BANKING">Online Banking</option>
        </select>

        <select
          aria-label="Filter by review status"
          value={reviewStatus}
          onChange={(e) => {
            setReviewStatus(e.target.value);
            setPage(1);
          }}
          className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs dark:border-slate-700 dark:bg-slate-950"
        >
          <option value="">All Review Statuses</option>
          <option value="OPEN">Open Alert</option>
          <option value="UNDER_REVIEW">Under Review</option>
          <option value="CONFIRMED_FRAUD">Confirmed Fraud</option>
          <option value="FALSE_POSITIVE">False Positive</option>
          <option value="RESOLVED">Resolved</option>
          <option value="NONE">No Alert</option>
        </select>

        <input
          type="text"
          value={city}
          onChange={(e) => {
            setCity(e.target.value);
            setPage(1);
          }}
          placeholder="Filter by City (e.g., Mumbai)"
          className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs dark:border-slate-700 dark:bg-slate-950"
        />

        <input
          type="number"
          min="0"
          value={minAmount}
          onChange={(e) => {
            setMinAmount(e.target.value);
            setPage(1);
          }}
          placeholder="Min Amount (INR)"
          className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs dark:border-slate-700 dark:bg-slate-950"
        />

        <input
          type="number"
          min="0"
          value={maxAmount}
          onChange={(e) => {
            setMaxAmount(e.target.value);
            setPage(1);
          }}
          placeholder="Max Amount (INR)"
          className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs dark:border-slate-700 dark:bg-slate-950"
        />

        <button
          type="button"
          onClick={() => {
            setSearch("");
            setRiskLevel("");
            setChannel("");
            setCity("");
            setReviewStatus("");
            setMinAmount("");
            setMaxAmount("");
            setPage(1);
          }}
          className="rounded-lg border border-slate-200 px-3 py-2 text-xs font-medium text-slate-600 hover:bg-slate-50 dark:border-slate-700 dark:text-slate-300 dark:hover:bg-slate-800"
        >
          Reset Filters
        </button>
      </div>

      {/* Table */}
      <div className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm dark:border-slate-800 dark:bg-slate-900">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-slate-200 bg-slate-50 text-[11px] font-semibold uppercase tracking-wide text-slate-500 dark:border-slate-800 dark:bg-slate-950 dark:text-slate-400">
              <tr>
                <th className="px-4 py-3">Transaction ID</th>
                <th className="px-4 py-3">Customer</th>
                <th className="px-4 py-3">
                  <button type="button" onClick={() => handleSort("amount")} className="inline-flex items-center gap-1 hover:text-slate-900">
                    Amount <ArrowUpDown className="h-3 w-3" />
                  </button>
                </th>
                <th className="px-4 py-3">
                  <button type="button" onClick={() => handleSort("occurred_at")} className="inline-flex items-center gap-1 hover:text-slate-900">
                    Timestamp (IST) <ArrowUpDown className="h-3 w-3" />
                  </button>
                </th>
                <th className="px-4 py-3">Channel</th>
                <th className="px-4 py-3">Location</th>
                <th className="px-4 py-3">
                  <button type="button" onClick={() => handleSort("risk_score")} className="inline-flex items-center gap-1 hover:text-slate-900">
                    Risk Score <ArrowUpDown className="h-3 w-3" />
                  </button>
                </th>
                <th className="px-4 py-3">Review Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
              {txQuery.isLoading ? (
                Array.from({ length: 8 }).map((_, i) => (
                  <tr key={i}>
                    <td colSpan={8} className="px-4 py-3.5">
                      <div className="h-4 animate-pulse rounded bg-slate-100 dark:bg-slate-800" />
                    </td>
                  </tr>
                ))
              ) : txQuery.data?.items.length === 0 ? (
                <tr>
                  <td colSpan={8} className="px-4 py-10 text-center text-sm text-slate-500">
                    No transactions match the selected filters.
                  </td>
                </tr>
              ) : (
                txQuery.data?.items.map((tx) => (
                  <tr
                    key={tx.id}
                    onClick={() => navigate(`/transactions/${tx.id}`)}
                    className="cursor-pointer hover:bg-slate-50 dark:hover:bg-slate-800/50"
                  >
                    <td className="px-4 py-3 font-mono font-semibold text-navy-900 dark:text-sky-300">
                      {tx.transaction_ref}
                      {tx.is_simulated && (
                        <span className="ml-1.5 rounded bg-sky-100 px-1.5 py-0.5 text-[10px] text-sky-700 dark:bg-sky-900/60 dark:text-sky-300">
                          SIM
                        </span>
                      )}
                    </td>
                    <td className="px-4 py-3">
                      <div className="font-medium text-slate-900 dark:text-white">{tx.customer_name}</div>
                      <div className="text-[11px] text-slate-500">{tx.customer_code}</div>
                    </td>
                    <td className="px-4 py-3 font-mono font-semibold tabular-nums text-slate-900 dark:text-white">
                      {formatINR(tx.amount)}
                    </td>
                    <td className="px-4 py-3 text-slate-600 dark:text-slate-300 whitespace-nowrap">
                      {formatIST(tx.occurred_at)}
                    </td>
                    <td className="px-4 py-3">
                      <span className="rounded bg-slate-100 px-2 py-0.5 font-medium text-slate-700 dark:bg-slate-800 dark:text-slate-300">
                        {tx.channel}
                      </span>
                    </td>
                    <td className="px-4 py-3 text-slate-600 dark:text-slate-300">
                      {tx.city}, {tx.country}
                    </td>
                    <td className="px-4 py-3">
                      <RiskBadge level={tx.risk_level} score={tx.risk_score} />
                    </td>
                    <td className="px-4 py-3">
                      {tx.alert_status ? (
                        <AlertStatusBadge status={tx.alert_status} />
                      ) : (
                        <span className="text-slate-400">No Alert</span>
                      )}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>

        {/* Pagination */}
        <div className="flex items-center justify-between border-t border-slate-200 px-4 py-3 text-xs text-slate-600 dark:border-slate-800 dark:text-slate-400">
          <div>
            Showing page <strong>{page}</strong> of <strong>{totalPages}</strong> (
            {(txQuery.data?.total || 0).toLocaleString("en-IN")} total records)
          </div>
          <div className="flex items-center gap-2">
            <button
              type="button"
              disabled={page <= 1}
              onClick={() => setPage((p) => Math.max(1, p - 1))}
              className="inline-flex items-center gap-1 rounded border border-slate-300 px-2.5 py-1 hover:bg-slate-50 disabled:opacity-40 dark:border-slate-700 dark:hover:bg-slate-800"
            >
              <ChevronLeft className="h-3.5 w-3.5" /> Prev
            </button>
            <button
              type="button"
              disabled={page >= totalPages}
              onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
              className="inline-flex items-center gap-1 rounded border border-slate-300 px-2.5 py-1 hover:bg-slate-50 disabled:opacity-40 dark:border-slate-700 dark:hover:bg-slate-800"
            >
              Next <ChevronRight className="h-3.5 w-3.5" />
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
