import React, { useEffect, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Link, useSearchParams } from "react-router-dom";
import { ChevronLeft, ChevronRight, Download, Lock, MessageSquarePlus, Search, ShieldAlert } from "lucide-react";
import { apiFetch, downloadCsvReport } from "@/lib/api";
import { formatINR, formatIST } from "@/lib/format";
import { AlertStatusBadge, RiskBadge } from "@/components/ui/Badges";
import { useAuth } from "@/hooks/useAuth";
import { useToast } from "@/components/ui/Toast";
import type { AlertStatus, FraudAlertDetail, FraudAlertItem } from "@/types";

const STATUS_OPTIONS: AlertStatus[] = [
  "OPEN",
  "UNDER_REVIEW",
  "CONFIRMED_FRAUD",
  "FALSE_POSITIVE",
  "RESOLVED",
];

export function AlertsPage() {
  const { user } = useAuth();
  const { notify } = useToast();
  const queryClient = useQueryClient();
  const [searchParams, setSearchParams] = useSearchParams();

  const [statusFilter, setStatusFilter] = useState("");
  const [riskFilter, setRiskFilter] = useState("");
  const [search, setSearch] = useState("");
  const [page, setPage] = useState(1);

  const selectedIdParam = searchParams.get("selected");
  const [selectedId, setSelectedId] = useState<number | null>(selectedIdParam ? Number(selectedIdParam) : null);

  const [newStatus, setNewStatus] = useState<AlertStatus>("UNDER_REVIEW");
  const [resolutionReason, setResolutionReason] = useState("");
  const [noteText, setNoteText] = useState("");

  const isAuditor = user?.role === "auditor";

  const params = new URLSearchParams({ page: String(page), page_size: "12" });
  if (statusFilter) params.set("status", statusFilter);
  if (riskFilter) params.set("risk_level", riskFilter);
  if (search.trim()) params.set("search", search.trim());

  const alertsQ = useQuery({
    queryKey: ["alerts", params.toString()],
    queryFn: () =>
      apiFetch<{ items: FraudAlertItem[]; total: number; page: number; page_size: number }>(
        `/alerts?${params.toString()}`
      ),
  });

  useEffect(() => {
    if (!selectedId && alertsQ.data?.items.length) {
      setSelectedId(alertsQ.data.items[0].id);
    }
  }, [alertsQ.data, selectedId]);

  const detailQ = useQuery({
    queryKey: ["alert-detail", selectedId],
    queryFn: () => apiFetch<FraudAlertDetail>(`/alerts/${selectedId}`),
    enabled: Boolean(selectedId),
  });

  useEffect(() => {
    if (detailQ.data) {
      setNewStatus(detailQ.data.status);
      setResolutionReason(detailQ.data.resolution_reason || "");
    }
  }, [detailQ.data]);

  const statusMutation = useMutation({
    mutationFn: () =>
      apiFetch<FraudAlertDetail>(`/alerts/${selectedId}/status`, {
        method: "PATCH",
        body: JSON.stringify({
          status: newStatus,
          resolution_reason: resolutionReason.trim() || null,
        }),
      }),
    onSuccess: () => {
      notify("Alert status updated and recorded in audit trail", "success");
      queryClient.invalidateQueries({ queryKey: ["alerts"] });
      queryClient.invalidateQueries({ queryKey: ["alert-detail", selectedId] });
      queryClient.invalidateQueries({ queryKey: ["dashboard-summary"] });
    },
    onError: (err) => notify(err instanceof Error ? err.message : "Failed to update alert", "error"),
  });

  const noteMutation = useMutation({
    mutationFn: (text: string) =>
      apiFetch(`/alerts/${selectedId}/notes`, {
        method: "POST",
        body: JSON.stringify({ note_text: text }),
      }),
    onSuccess: () => {
      setNoteText("");
      notify("Investigation note added", "success");
      queryClient.invalidateQueries({ queryKey: ["alert-detail", selectedId] });
    },
    onError: (err) => notify(err instanceof Error ? err.message : "Failed to add note", "error"),
  });

  const handleAddNote = (e: React.FormEvent) => {
    e.preventDefault();
    if (noteText.trim().length < 2) return;
    noteMutation.mutate(noteText.trim());
  };

  const totalPages = Math.max(1, Math.ceil((alertsQ.data?.total || 0) / 12));

  return (
    <div className="space-y-5">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl font-bold text-navy-950 dark:text-white">Fraud Alerts & Investigation</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Review escalated alerts, examine rule & ML evidence, and document corrective investigation outcomes.
          </p>
        </div>
        <button
          type="button"
          onClick={async () => {
            try {
              const qs = statusFilter ? `?status=${statusFilter}` : "";
              await downloadCsvReport(`/alerts/export${qs}`, "finguard_fraud_alerts_report.csv");
              notify("Fraud alerts CSV exported", "success");
            } catch (err) {
              notify(err instanceof Error ? err.message : "Export failed", "error");
            }
          }}
          className="inline-flex items-center gap-2 rounded-lg border border-slate-300 bg-white px-4 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200"
        >
          <Download className="h-4 w-4" /> Export Alerts CSV
        </button>
      </div>

      {/* Filters */}
      <div className="grid gap-3 rounded-xl border border-slate-200 bg-white p-4 shadow-sm dark:border-slate-800 dark:bg-slate-900 sm:grid-cols-3">
        <div className="relative">
          <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
          <input
            type="text"
            value={search}
            onChange={(e) => {
              setSearch(e.target.value);
              setPage(1);
            }}
            placeholder="Search alert ref, TXN ref, customer..."
            className="w-full rounded-lg border border-slate-300 bg-white py-2 pl-9 pr-3 text-xs dark:border-slate-700 dark:bg-slate-950"
          />
        </div>
        <select
          aria-label="Filter alerts by status"
          value={statusFilter}
          onChange={(e) => {
            setStatusFilter(e.target.value);
            setPage(1);
          }}
          className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs dark:border-slate-700 dark:bg-slate-950"
        >
          <option value="">All Statuses</option>
          {STATUS_OPTIONS.map((st) => (
            <option key={st} value={st}>
              {st.replace("_", " ")}
            </option>
          ))}
        </select>
        <select
          aria-label="Filter alerts by risk level"
          value={riskFilter}
          onChange={(e) => {
            setRiskFilter(e.target.value);
            setPage(1);
          }}
          className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs dark:border-slate-700 dark:bg-slate-950"
        >
          <option value="">All Risk Levels</option>
          <option value="CRITICAL">Critical</option>
          <option value="HIGH">High</option>
        </select>
      </div>

      {/* Split View */}
      <div className="grid gap-6 lg:grid-cols-12">
        {/* Alert Queue List */}
        <div className="rounded-xl border border-slate-200 bg-white shadow-sm dark:border-slate-800 dark:bg-slate-900 lg:col-span-5 flex flex-col">
          <div className="border-b border-slate-100 px-4 py-3 text-xs font-semibold text-slate-600 dark:border-slate-800 dark:text-slate-300">
            Alert Queue ({alertsQ.data?.total || 0})
          </div>
          <div className="divide-y divide-slate-100 dark:divide-slate-800 flex-1">
            {alertsQ.isLoading ? (
              <div className="p-6 text-center text-xs text-slate-400">Loading alerts...</div>
            ) : alertsQ.data?.items.length === 0 ? (
              <div className="p-8 text-center text-xs text-slate-500">No fraud alerts match these filters.</div>
            ) : (
              alertsQ.data?.items.map((a) => (
                <button
                  key={a.id}
                  type="button"
                  onClick={() => {
                    setSelectedId(a.id);
                    setSearchParams({ selected: String(a.id) });
                  }}
                  className={`w-full text-left px-4 py-3.5 transition-colors ${
                    selectedId === a.id
                      ? "bg-sky-50/80 dark:bg-sky-950/40"
                      : "hover:bg-slate-50 dark:hover:bg-slate-800/50"
                  }`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-mono text-xs font-bold text-navy-900 dark:text-sky-300">{a.alert_ref}</span>
                    <AlertStatusBadge status={a.status} />
                  </div>
                  <div className="mt-1 flex items-center justify-between text-xs">
                    <span className="font-medium text-slate-800 dark:text-slate-200 truncate">{a.customer_name}</span>
                    <span className="font-mono font-semibold tabular-nums">{formatINR(a.amount)}</span>
                  </div>
                  <div className="mt-1.5 flex items-center justify-between text-[11px] text-slate-500">
                    <span>{a.channel} · {a.city}</span>
                    <RiskBadge level={a.risk_level} score={a.risk_score} />
                  </div>
                </button>
              ))
            )}
          </div>
          <div className="flex items-center justify-between border-t border-slate-100 px-4 py-2.5 text-xs dark:border-slate-800">
            <span>Page {page} / {totalPages}</span>
            <div className="flex gap-1.5">
              <button
                type="button"
                disabled={page <= 1}
                onClick={() => setPage((p) => Math.max(1, p - 1))}
                className="rounded border border-slate-200 p-1 disabled:opacity-40 dark:border-slate-700"
              >
                <ChevronLeft className="h-3.5 w-3.5" />
              </button>
              <button
                type="button"
                disabled={page >= totalPages}
                onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
                className="rounded border border-slate-200 p-1 disabled:opacity-40 dark:border-slate-700"
              >
                <ChevronRight className="h-3.5 w-3.5" />
              </button>
            </div>
          </div>
        </div>

        {/* Investigation Workspace */}
        <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900 lg:col-span-7">
          {!detailQ.data ? (
            <div className="flex h-64 flex-col items-center justify-center text-slate-400">
              <ShieldAlert className="h-8 w-8 mb-2" />
              <p className="text-sm">Select an alert from the queue to inspect evidence.</p>
            </div>
          ) : (
            <div className="space-y-5">
              <div className="flex flex-wrap items-start justify-between gap-3 border-b border-slate-100 pb-4 dark:border-slate-800">
                <div>
                  <div className="flex items-center gap-2">
                    <h2 className="font-mono text-lg font-bold text-navy-950 dark:text-white">
                      {detailQ.data.alert_ref}
                    </h2>
                    <AlertStatusBadge status={detailQ.data.status} />
                  </div>
                  <p className="mt-1 text-xs text-slate-500">
                    Transaction{" "}
                    <Link
                      to={`/transactions/${detailQ.data.transaction_id}`}
                      className="font-mono font-semibold text-sky-600 hover:underline"
                    >
                      {detailQ.data.transaction_ref}
                    </Link>{" "}
                    · {formatINR(detailQ.data.amount)} · {formatIST(detailQ.data.occurred_at)}
                  </p>
                </div>
                <RiskBadge level={detailQ.data.risk_level} score={detailQ.data.risk_score} />
              </div>

              {/* Triggered Risk Evidence */}
              <div>
                <h3 className="text-xs font-semibold uppercase tracking-wide text-slate-500">
                  Triggered Risk Indicators ({detailQ.data.factors.length})
                </h3>
                <div className="mt-2 space-y-2">
                  {detailQ.data.factors.map((f, i) => (
                    <div
                      key={`${f.rule_code}-${i}`}
                      className="rounded-lg border border-slate-200 bg-slate-50/70 p-3 text-xs dark:border-slate-800 dark:bg-slate-950/60"
                    >
                      <div className="flex justify-between font-semibold">
                        <span>{f.factor_name}</span>
                        <span className="font-mono text-rose-600">+{f.points}</span>
                      </div>
                      <p className="mt-0.5 text-slate-600 dark:text-slate-400">{f.evidence}</p>
                    </div>
                  ))}
                </div>
                <div className="mt-2 text-xs text-slate-500">
                  ML Isolation Forest Score:{" "}
                  <strong className="font-mono">{detailQ.data.ml_anomaly_score.toFixed(3)}</strong> (
                  {detailQ.data.ml_is_anomaly ? "Anomaly" : "Normal Cluster"})
                </div>
              </div>

              {/* Status Update Controls (RBAC protected) */}
              <div className="rounded-xl border border-slate-200 bg-slate-50 p-4 dark:border-slate-800 dark:bg-slate-950/50">
                <h3 className="text-xs font-semibold uppercase tracking-wide text-slate-600 dark:text-slate-300">
                  Investigation Decision
                </h3>
                {isAuditor ? (
                  <div className="mt-2 flex items-center gap-2 text-xs text-amber-700 dark:text-amber-300">
                    <Lock className="h-4 w-4 shrink-0" />
                    Read-only Auditor role: you can review investigations and audit trails, but cannot modify alert
                    statuses or notes.
                  </div>
                ) : (
                  <div className="mt-3 space-y-3">
                    <div className="grid gap-3 sm:grid-cols-2">
                      <div>
                        <label className="block text-[11px] font-medium text-slate-500 mb-1">Status</label>
                        <select
                          aria-label="Update investigation status"
                          value={newStatus}
                          onChange={(e) => setNewStatus(e.target.value as AlertStatus)}
                          className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs dark:border-slate-700 dark:bg-slate-900"
                        >
                          {STATUS_OPTIONS.map((st) => (
                            <option key={st} value={st}>
                              {st.replace("_", " ")}
                            </option>
                          ))}
                        </select>
                      </div>
                      <div>
                        <label className="block text-[11px] font-medium text-slate-500 mb-1">Resolution Reason</label>
                        <input
                          type="text"
                          value={resolutionReason}
                          onChange={(e) => setResolutionReason(e.target.value)}
                          placeholder="e.g., Confirmed takeover / Customer verified"
                          className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs dark:border-slate-700 dark:bg-slate-900"
                        />
                      </div>
                    </div>
                    <button
                      type="button"
                      disabled={statusMutation.isPending}
                      onClick={() => statusMutation.mutate()}
                      className="rounded-lg bg-navy-900 px-4 py-2 text-xs font-semibold text-white hover:bg-navy-800 disabled:opacity-50 dark:bg-sky-600"
                    >
                      {statusMutation.isPending ? "Saving..." : "Update Investigation Status"}
                    </button>
                  </div>
                )}
              </div>

              {/* Investigation Notes */}
              <div>
                <h3 className="text-xs font-semibold uppercase tracking-wide text-slate-500 mb-2">
                  Investigation Notes ({detailQ.data.notes.length})
                </h3>
                <div className="space-y-2 max-h-48 overflow-y-auto">
                  {detailQ.data.notes.length === 0 ? (
                    <p className="text-xs text-slate-400">No investigation notes recorded yet.</p>
                  ) : (
                    detailQ.data.notes.map((n) => (
                      <div key={n.id} className="rounded-lg border border-slate-200 p-3 text-xs dark:border-slate-800">
                        <div className="flex justify-between text-[11px] text-slate-500">
                          <span className="font-semibold text-slate-700 dark:text-slate-300">
                            {n.author_name || "Analyst"}
                          </span>
                          <span>{formatIST(n.created_at)}</span>
                        </div>
                        <p className="mt-1 text-slate-800 dark:text-slate-200">{n.note_text}</p>
                      </div>
                    ))
                  )}
                </div>

                {!isAuditor && (
                  <form onSubmit={handleAddNote} className="mt-3 flex gap-2">
                    <input
                      type="text"
                      value={noteText}
                      onChange={(e) => setNoteText(e.target.value)}
                      placeholder="Add an investigation note..."
                      className="flex-1 rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs dark:border-slate-700 dark:bg-slate-950"
                    />
                    <button
                      type="submit"
                      disabled={noteMutation.isPending}
                      className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs font-semibold hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-800"
                    >
                      <MessageSquarePlus className="h-3.5 w-3.5" />
                      Add Note
                    </button>
                  </form>
                )}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
