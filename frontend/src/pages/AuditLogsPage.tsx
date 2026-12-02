import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { ChevronLeft, ChevronRight, Lock, Search } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { formatIST } from "@/lib/format";
import { useAuth } from "@/hooks/useAuth";
import type { AuditLogItem } from "@/types";

export function AuditLogsPage() {
  const { user } = useAuth();
  const [search, setSearch] = useState("");
  const [action, setAction] = useState("");
  const [page, setPage] = useState(1);

  const canView = user?.role === "admin" || user?.role === "auditor";

  const params = new URLSearchParams({ page: String(page), page_size: "25" });
  if (search.trim()) params.set("search", search.trim());
  if (action) params.set("action", action);

  const logsQ = useQuery({
    queryKey: ["audit-logs", params.toString()],
    queryFn: () =>
      apiFetch<{ items: AuditLogItem[]; total: number; page: number; page_size: number }>(
        `/audit-logs?${params.toString()}`
      ),
    enabled: canView,
  });

  if (!canView) {
    return (
      <div className="rounded-xl border border-amber-200 bg-amber-50 p-6 text-sm text-amber-900 dark:border-amber-800 dark:bg-amber-950/50 dark:text-amber-200">
        <div className="flex items-center gap-2 font-semibold">
          <Lock className="h-4 w-4" /> Segregation of Duties Enforcement
        </div>
        <p className="mt-1 text-xs">
          Audit logs are restricted to Administrator and Auditor roles. Your current role ({user?.role}) cannot access
          system audit trails.
        </p>
      </div>
    );
  }

  const totalPages = Math.max(1, Math.ceil((logsQ.data?.total || 0) / 25));

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-2xl font-bold text-navy-950 dark:text-white">System Audit Trail</h1>
        <p className="text-sm text-slate-500 dark:text-slate-400">
          Append-only application audit log capturing authentication, investigations, simulations, configuration edits,
          and report exports.
        </p>
      </div>

      <div className="grid gap-3 rounded-xl border border-slate-200 bg-white p-4 shadow-sm dark:border-slate-800 dark:bg-slate-900 sm:grid-cols-2">
        <div className="relative">
          <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
          <input
            type="text"
            value={search}
            onChange={(e) => {
              setSearch(e.target.value);
              setPage(1);
            }}
            placeholder="Search user email, resource, details..."
            className="w-full rounded-lg border border-slate-300 bg-white py-2 pl-9 pr-3 text-xs dark:border-slate-700 dark:bg-slate-950"
          />
        </div>
        <select
          aria-label="Filter by audit action"
          value={action}
          onChange={(e) => {
            setAction(e.target.value);
            setPage(1);
          }}
          className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs dark:border-slate-700 dark:bg-slate-950"
        >
          <option value="">All Actions</option>
          <option value="AUTH_LOGIN_SUCCESS">AUTH_LOGIN_SUCCESS</option>
          <option value="AUTH_DEMO_LOGIN">AUTH_DEMO_LOGIN</option>
          <option value="AUTH_LOGIN_FAILED">AUTH_LOGIN_FAILED</option>
          <option value="AUTH_LOGOUT">AUTH_LOGOUT</option>
          <option value="TRANSACTION_SIMULATED">TRANSACTION_SIMULATED</option>
          <option value="FRAUD_ALERT_CREATED">FRAUD_ALERT_CREATED</option>
          <option value="ALERT_STATUS_UPDATED">ALERT_STATUS_UPDATED</option>
          <option value="INVESTIGATION_NOTE_ADDED">INVESTIGATION_NOTE_ADDED</option>
          <option value="REPORT_EXPORTED">REPORT_EXPORTED</option>
          <option value="RISK_RULE_UPDATED">RISK_RULE_UPDATED</option>
        </select>
      </div>

      <div className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm dark:border-slate-800 dark:bg-slate-900">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-slate-200 bg-slate-50 text-[11px] uppercase text-slate-500 dark:border-slate-800 dark:bg-slate-950">
              <tr>
                <th className="px-4 py-3">Timestamp (IST)</th>
                <th className="px-4 py-3">User</th>
                <th className="px-4 py-3">Action</th>
                <th className="px-4 py-3">Resource</th>
                <th className="px-4 py-3">State Change / Details</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
              {(logsQ.data?.items || []).map((log) => (
                <tr key={log.id} className="hover:bg-slate-50 dark:hover:bg-slate-800/40">
                  <td className="px-4 py-3 whitespace-nowrap text-slate-500">{formatIST(log.created_at)}</td>
                  <td className="px-4 py-3">
                    <div className="font-medium text-slate-900 dark:text-white">{log.user_email || "anonymous"}</div>
                    <div className="text-[10px] uppercase text-slate-400">{log.user_role || "—"}</div>
                  </td>
                  <td className="px-4 py-3 font-mono font-semibold text-navy-900 dark:text-sky-300">{log.action}</td>
                  <td className="px-4 py-3 font-mono text-slate-600 dark:text-slate-300">
                    {log.resource_type}
                    {log.resource_id ? `:${log.resource_id}` : ""}
                  </td>
                  <td className="px-4 py-3 max-w-md">
                    {log.details && <div className="text-slate-700 dark:text-slate-200">{log.details}</div>}
                    {(log.previous_value || log.updated_value) && (
                      <div className="mt-1 font-mono text-[10px] text-slate-500 break-all">
                        {log.previous_value ? `Prev: ${log.previous_value} ` : ""}
                        {log.updated_value ? `→ New: ${log.updated_value}` : ""}
                      </div>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <div className="flex items-center justify-between border-t border-slate-200 px-4 py-3 text-xs dark:border-slate-800">
          <span>
            Page {page} of {totalPages} ({logsQ.data?.total || 0} entries)
          </span>
          <div className="flex gap-2">
            <button
              type="button"
              disabled={page <= 1}
              onClick={() => setPage((p) => Math.max(1, p - 1))}
              className="rounded border border-slate-300 px-2.5 py-1 disabled:opacity-40 dark:border-slate-700"
            >
              <ChevronLeft className="h-3.5 w-3.5" />
            </button>
            <button
              type="button"
              disabled={page >= totalPages}
              onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
              className="rounded border border-slate-300 px-2.5 py-1 disabled:opacity-40 dark:border-slate-700"
            >
              <ChevronRight className="h-3.5 w-3.5" />
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
