import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Lock, Moon, Shield, Sliders, Sun, Users } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { RoleBadge } from "@/components/ui/Badges";
import { useAuth } from "@/hooks/useAuth";
import { useTheme } from "@/hooks/useTheme";
import { useToast } from "@/components/ui/Toast";
import type { RiskRuleItem, UserSummary } from "@/types";

export function SettingsPage() {
  const { user } = useAuth();
  const { theme, toggleTheme } = useTheme();
  const { notify } = useToast();
  const queryClient = useQueryClient();

  const rulesQ = useQuery({
    queryKey: ["risk-rules"],
    queryFn: () => apiFetch<RiskRuleItem[]>("/risk-rules"),
  });

  const configQ = useQuery({
    queryKey: ["risk-config"],
    queryFn: () => apiFetch<{ version_tag: string; alert_threshold: number; description: string }>("/risk-rules/config"),
  });

  const usersQ = useQuery({
    queryKey: ["admin-users"],
    queryFn: () => apiFetch<UserSummary[]>("/users"),
    enabled: user?.role === "admin" || user?.role === "auditor",
  });

  const [thresholdInput, setThresholdInput] = useState<string>("");

  const canModifyRules = user?.role === "admin" && !user?.is_demo;

  const thresholdMutation = useMutation({
    mutationFn: (val: number) =>
      apiFetch("/risk-rules/config/threshold", {
        method: "PATCH",
        body: JSON.stringify({ alert_threshold: val, description: "Updated alert threshold via Settings" }),
      }),
    onSuccess: () => {
      notify("Alert threshold updated and versioned", "success");
      queryClient.invalidateQueries({ queryKey: ["risk-config"] });
    },
    onError: (err) => notify(err instanceof Error ? err.message : "Update blocked", "error"),
  });

  const ruleToggleMutation = useMutation({
    mutationFn: ({ id, is_enabled }: { id: number; is_enabled: boolean }) =>
      apiFetch(`/risk-rules/${id}`, {
        method: "PATCH",
        body: JSON.stringify({ is_enabled }),
      }),
    onSuccess: () => {
      notify("Risk rule updated", "success");
      queryClient.invalidateQueries({ queryKey: ["risk-rules"] });
    },
    onError: (err) => notify(err instanceof Error ? err.message : "Rule update blocked", "error"),
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-navy-950 dark:text-white">Settings &amp; Administration</h1>
        <p className="text-sm text-slate-500 dark:text-slate-400">
          Profile preferences, configurable risk thresholds, rule weights, and RBAC user directory.
        </p>
      </div>

      {/* User Profile & Theme */}
      <div className="grid gap-6 lg:grid-cols-2">
        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900">
          <h2 className="text-sm font-semibold text-slate-900 dark:text-white mb-3">Active Session Profile</h2>
          <div className="space-y-2 text-xs">
            <div className="flex justify-between">
              <span className="text-slate-500">Full Name</span>
              <span className="font-semibold">{user?.full_name}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-slate-500">Email</span>
              <span className="font-mono">{user?.email}</span>
            </div>
            <div className="flex justify-between items-center">
              <span className="text-slate-500">Role</span>
              {user && <RoleBadge role={user.role} isDemo={user.is_demo} />}
            </div>
          </div>
          <div className="mt-4 flex items-center justify-between border-t border-slate-100 pt-4 dark:border-slate-800">
            <span className="text-xs font-medium text-slate-600 dark:text-slate-300">Appearance Theme</span>
            <button
              type="button"
              onClick={toggleTheme}
              className="inline-flex items-center gap-2 rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-semibold dark:border-slate-700"
            >
              {theme === "dark" ? <Sun className="h-3.5 w-3.5" /> : <Moon className="h-3.5 w-3.5" />}
              {theme === "dark" ? "Switch to Light Mode" : "Switch to Dark Mode"}
            </button>
          </div>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900">
          <h2 className="flex items-center gap-2 text-sm font-semibold text-slate-900 dark:text-white mb-3">
            <Shield className="h-4 w-4 text-sky-600" /> Application &amp; Governance Info
          </h2>
          <ul className="space-y-2 text-xs text-slate-600 dark:text-slate-300">
            <li>
              <strong>Risk Configuration Version:</strong> {configQ.data?.version_tag || "v1.0.0"} (Alert Threshold ≥{" "}
              {configQ.data?.alert_threshold ?? 60}/100)
            </li>
            <li>
              <strong>Scoring Nature:</strong> Heuristic indicator (0–100), not a calibrated probability of fraud.
            </li>
            <li>
              <strong>Security Controls:</strong> Argon2id password hashing, short-lived HS256 JWT + HttpOnly cookie,
              server-side RBAC, and demo-account safeguards.
            </li>
          </ul>
        </div>
      </div>

      {/* Risk Rules & Thresholds */}
      <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="flex items-center gap-2 text-sm font-semibold text-slate-900 dark:text-white">
              <Sliders className="h-4 w-4 text-sky-600" /> Heuristic Risk Rules &amp; Weights
            </h2>
            <p className="text-xs text-slate-500">
              Active rules evaluated sequentially against prior customer history.
            </p>
          </div>

          {!canModifyRules && (
            <span className="inline-flex items-center gap-1.5 rounded-md border border-amber-200 bg-amber-50 px-2.5 py-1 text-[11px] font-medium text-amber-800 dark:border-amber-800 dark:bg-amber-950/60 dark:text-amber-300">
              <Lock className="h-3.5 w-3.5" />
              {user?.is_demo ? "Demo users cannot modify global configuration" : "Admin-only configuration"}
            </span>
          )}
        </div>

        {canModifyRules && (
          <div className="flex flex-wrap items-center gap-2 rounded-lg bg-slate-50 p-3 text-xs dark:bg-slate-800">
            <span className="font-medium">Global Alert Threshold:</span>
            <input
              type="number"
              min={20}
              max={95}
              placeholder={String(configQ.data?.alert_threshold ?? 60)}
              value={thresholdInput}
              onChange={(e) => setThresholdInput(e.target.value)}
              className="w-24 rounded border border-slate-300 bg-white px-2 py-1 font-mono dark:border-slate-700 dark:bg-slate-900"
            />
            <button
              type="button"
              onClick={() => {
                const val = Number(thresholdInput);
                if (val >= 20 && val <= 95) thresholdMutation.mutate(val);
              }}
              className="rounded bg-navy-900 px-3 py-1 font-semibold text-white dark:bg-sky-600"
            >
              Update Threshold
            </button>
          </div>
        )}

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-slate-200 text-[11px] uppercase text-slate-500 dark:border-slate-800">
              <tr>
                <th className="py-2.5">Rule Code</th>
                <th className="py-2.5">Indicator Name</th>
                <th className="py-2.5">Weight</th>
                <th className="py-2.5">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
              {(rulesQ.data || []).map((r) => (
                <tr key={r.id}>
                  <td className="py-2.5 font-mono font-semibold">{r.rule_code}</td>
                  <td className="py-2.5">
                    <div className="font-medium">{r.name}</div>
                    <div className="text-[11px] text-slate-500">{r.description}</div>
                  </td>
                  <td className="py-2.5 font-mono font-bold">+{r.weight}</td>
                  <td className="py-2.5">
                    {canModifyRules ? (
                      <button
                        type="button"
                        onClick={() => ruleToggleMutation.mutate({ id: r.id, is_enabled: !r.is_enabled })}
                        className={`rounded px-2 py-0.5 text-[11px] font-semibold ${
                          r.is_enabled
                            ? "bg-emerald-100 text-emerald-700 dark:bg-emerald-950 dark:text-emerald-300"
                            : "bg-slate-200 text-slate-600"
                        }`}
                      >
                        {r.is_enabled ? "Enabled" : "Disabled"}
                      </button>
                    ) : (
                      <span className="rounded bg-emerald-50 px-2 py-0.5 text-[11px] font-semibold text-emerald-700 dark:bg-emerald-950 dark:text-emerald-300">
                        {r.is_enabled ? "Enabled" : "Disabled"}
                      </span>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* RBAC User Directory (Admin & Auditor) */}
      {(user?.role === "admin" || user?.role === "auditor") && usersQ.data && (
        <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900">
          <h2 className="flex items-center gap-2 text-sm font-semibold text-slate-900 dark:text-white mb-4">
            <Users className="h-4 w-4 text-sky-600" /> Registered RBAC Accounts
          </h2>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-slate-200 text-[11px] uppercase text-slate-500 dark:border-slate-800">
                <tr>
                  <th className="py-2">Name</th>
                  <th className="py-2">Email</th>
                  <th className="py-2">Role</th>
                  <th className="py-2">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                {usersQ.data.map((u) => (
                  <tr key={u.id}>
                    <td className="py-2 font-medium">{u.full_name}</td>
                    <td className="py-2 font-mono text-slate-500">{u.email}</td>
                    <td className="py-2">
                      <RoleBadge role={u.role} isDemo={u.is_demo} />
                    </td>
                    <td className="py-2">{u.is_active ? "Active" : "Disabled"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
