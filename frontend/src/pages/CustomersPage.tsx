import { useEffect, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Link, useSearchParams } from "react-router-dom";
import { ChevronLeft, ChevronRight, MapPin, Search, Smartphone, User } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { formatINR, formatIST } from "@/lib/format";
import { AlertStatusBadge, RiskBadge } from "@/components/ui/Badges";
import type { CustomerItem, CustomerRiskProfile } from "@/types";

export function CustomersPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const [search, setSearch] = useState("");
  const [riskTier, setRiskTier] = useState("");
  const [segment, setSegment] = useState("");
  const [page, setPage] = useState(1);

  const selectedParam = searchParams.get("selected");
  const [selectedId, setSelectedId] = useState<number | null>(selectedParam ? Number(selectedParam) : null);

  const params = new URLSearchParams({ page: String(page), page_size: "12" });
  if (search.trim()) params.set("search", search.trim());
  if (riskTier) params.set("risk_tier", riskTier);
  if (segment) params.set("segment", segment);

  const listQ = useQuery({
    queryKey: ["customers", params.toString()],
    queryFn: () =>
      apiFetch<{ items: CustomerItem[]; total: number; page: number; page_size: number }>(
        `/customers?${params.toString()}`
      ),
  });

  useEffect(() => {
    if (!selectedId && listQ.data?.items.length) {
      setSelectedId(listQ.data.items[0].id);
    }
  }, [listQ.data, selectedId]);

  const profileQ = useQuery({
    queryKey: ["customer-profile", selectedId],
    queryFn: () => apiFetch<CustomerRiskProfile>(`/customers/${selectedId}/risk-profile`),
    enabled: Boolean(selectedId),
  });

  const totalPages = Math.max(1, Math.ceil((listQ.data?.total || 0) / 12));

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-2xl font-bold text-navy-950 dark:text-white">Customer Risk Profiles</h1>
        <p className="text-sm text-slate-500 dark:text-slate-400">
          Inspect fictional customer behavioural baselines, known devices, locations, and historical alert exposure.
        </p>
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
            placeholder="Search customer code, name, city..."
            className="w-full rounded-lg border border-slate-300 bg-white py-2 pl-9 pr-3 text-xs dark:border-slate-700 dark:bg-slate-950"
          />
        </div>
        <select
          aria-label="Filter by customer risk tier"
          value={riskTier}
          onChange={(e) => {
            setRiskTier(e.target.value);
            setPage(1);
          }}
          className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs dark:border-slate-700 dark:bg-slate-950"
        >
          <option value="">All Risk Tiers</option>
          <option value="CRITICAL">Critical</option>
          <option value="HIGH">High</option>
          <option value="MEDIUM">Medium</option>
          <option value="LOW">Low</option>
        </select>
        <select
          aria-label="Filter by segment"
          value={segment}
          onChange={(e) => {
            setSegment(e.target.value);
            setPage(1);
          }}
          className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs dark:border-slate-700 dark:bg-slate-950"
        >
          <option value="">All Segments</option>
          <option value="Retail">Retail</option>
          <option value="Salaried">Salaried</option>
          <option value="HNI">HNI</option>
          <option value="SME">SME</option>
        </select>
      </div>

      <div className="grid gap-6 lg:grid-cols-12">
        {/* Directory */}
        <div className="rounded-xl border border-slate-200 bg-white shadow-sm dark:border-slate-800 dark:bg-slate-900 lg:col-span-5 flex flex-col">
          <div className="border-b border-slate-100 px-4 py-3 text-xs font-semibold text-slate-600 dark:border-slate-800 dark:text-slate-300">
            Customers ({listQ.data?.total || 0})
          </div>
          <div className="divide-y divide-slate-100 dark:divide-slate-800 flex-1">
            {listQ.data?.items.map((c) => (
              <button
                key={c.id}
                type="button"
                onClick={() => {
                  setSelectedId(c.id);
                  setSearchParams({ selected: String(c.id) });
                }}
                className={`w-full text-left px-4 py-3 transition-colors ${
                  selectedId === c.id ? "bg-sky-50/80 dark:bg-sky-950/40" : "hover:bg-slate-50 dark:hover:bg-slate-800/50"
                }`}
              >
                <div className="flex items-center justify-between">
                  <span className="font-mono text-xs font-bold text-navy-900 dark:text-sky-300">{c.customer_code}</span>
                  <RiskBadge level={c.risk_tier} />
                </div>
                <div className="mt-1 text-sm font-medium text-slate-900 dark:text-white">{c.full_name}</div>
                <div className="text-[11px] text-slate-500">
                  {c.city} · {c.segment} · Income {formatINR(c.typical_monthly_income)}/mo
                </div>
              </button>
            ))}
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

        {/* Profile Detail */}
        <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900 lg:col-span-7">
          {!profileQ.data ? (
            <div className="flex h-64 items-center justify-center text-sm text-slate-400">
              Select a customer to view their risk profile.
            </div>
          ) : (
            <div className="space-y-6">
              <div className="flex flex-wrap items-start justify-between gap-3 border-b border-slate-100 pb-4 dark:border-slate-800">
                <div className="flex items-center gap-3">
                  <div className="flex h-11 w-11 items-center justify-center rounded-full bg-navy-900/10 text-navy-900 dark:bg-sky-500/20 dark:text-sky-300">
                    <User className="h-5 w-5" />
                  </div>
                  <div>
                    <h2 className="text-lg font-bold text-navy-950 dark:text-white">
                      {profileQ.data.customer.full_name}
                    </h2>
                    <p className="text-xs text-slate-500">
                      {profileQ.data.customer.customer_code} · {profileQ.data.customer.segment} ·{" "}
                      {profileQ.data.customer.city}, {profileQ.data.customer.country}
                    </p>
                  </div>
                </div>
                <RiskBadge level={profileQ.data.customer.risk_tier} />
              </div>

              {/* Spending KPIs */}
              <div className="grid grid-cols-2 gap-3 sm:grid-cols-4 text-xs">
                <div className="rounded-lg bg-slate-50 p-3 dark:bg-slate-800">
                  <div className="text-slate-400">Transactions</div>
                  <div className="mt-1 font-mono text-base font-bold">{profileQ.data.total_transactions}</div>
                </div>
                <div className="rounded-lg bg-slate-50 p-3 dark:bg-slate-800">
                  <div className="text-slate-400">Avg Spend</div>
                  <div className="mt-1 font-mono text-base font-bold">
                    {formatINR(profileQ.data.average_transaction_amount)}
                  </div>
                </div>
                <div className="rounded-lg bg-slate-50 p-3 dark:bg-slate-800">
                  <div className="text-slate-400">Max Spend</div>
                  <div className="mt-1 font-mono text-base font-bold">
                    {formatINR(profileQ.data.max_transaction_amount)}
                  </div>
                </div>
                <div className="rounded-lg bg-slate-50 p-3 dark:bg-slate-800">
                  <div className="text-slate-400">Flagged / Open</div>
                  <div className="mt-1 font-mono text-base font-bold text-rose-600">
                    {profileQ.data.flagged_transactions} / {profileQ.data.open_alerts}
                  </div>
                </div>
              </div>

              {/* Devices & Locations */}
              <div className="grid gap-4 sm:grid-cols-2">
                <div className="rounded-lg border border-slate-200 p-4 dark:border-slate-800">
                  <h3 className="flex items-center gap-1.5 text-xs font-semibold uppercase text-slate-500 mb-2">
                    <Smartphone className="h-3.5 w-3.5" /> Devices Observed
                  </h3>
                  <ul className="space-y-1.5 text-xs">
                    {profileQ.data.frequently_used_devices.map((d) => (
                      <li key={d.device_id} className="flex items-center justify-between">
                        <span className="font-mono">{d.device_id}</span>
                        <span className="text-slate-500">
                          {d.count} txns {d.is_known ? "(Known)" : "(Unfamiliar)"}
                        </span>
                      </li>
                    ))}
                  </ul>
                </div>
                <div className="rounded-lg border border-slate-200 p-4 dark:border-slate-800">
                  <h3 className="flex items-center gap-1.5 text-xs font-semibold uppercase text-slate-500 mb-2">
                    <MapPin className="h-3.5 w-3.5" /> Common Locations
                  </h3>
                  <ul className="space-y-1.5 text-xs">
                    {profileQ.data.common_locations.map((loc) => (
                      <li key={loc.location} className="flex items-center justify-between">
                        <span>{loc.location}</span>
                        <span className="font-mono text-slate-500">{loc.count} txns</span>
                      </li>
                    ))}
                  </ul>
                </div>
              </div>

              {/* Recent Alerts */}
              {profileQ.data.recent_alerts.length > 0 && (
                <div>
                  <h3 className="text-xs font-semibold uppercase text-slate-500 mb-2">Previous Fraud Alerts</h3>
                  <div className="space-y-2">
                    {profileQ.data.recent_alerts.map((al) => (
                      <Link
                        key={al.id}
                        to={`/alerts?selected=${al.id}`}
                        className="flex items-center justify-between rounded-lg border border-slate-200 px-3 py-2 text-xs hover:bg-slate-50 dark:border-slate-800 dark:hover:bg-slate-800/50"
                      >
                        <span className="font-mono font-semibold text-sky-600">{al.alert_ref}</span>
                        <div className="flex items-center gap-2">
                          <AlertStatusBadge status={al.status} />
                          <RiskBadge level={al.risk_level} score={al.risk_score} />
                        </div>
                      </Link>
                    ))}
                  </div>
                </div>
              )}

              {/* Recent Transactions */}
              <div>
                <h3 className="text-xs font-semibold uppercase text-slate-500 mb-2">Recent Transactions</h3>
                <div className="divide-y divide-slate-100 rounded-lg border border-slate-200 dark:divide-slate-800 dark:border-slate-800">
                  {profileQ.data.recent_transactions.slice(0, 5).map((t) => (
                    <Link
                      key={t.id}
                      to={`/transactions/${t.id}`}
                      className="flex items-center justify-between px-3 py-2 text-xs hover:bg-slate-50 dark:hover:bg-slate-800/50"
                    >
                      <div>
                        <span className="font-mono font-semibold text-navy-900 dark:text-sky-300">
                          {t.transaction_ref}
                        </span>
                        <span className="ml-2 text-slate-500">{t.merchant_name} · {formatIST(t.occurred_at)}</span>
                      </div>
                      <div className="flex items-center gap-2">
                        <span className="font-mono font-semibold">{formatINR(t.amount)}</span>
                        <RiskBadge level={t.risk_level} score={t.risk_score} />
                      </div>
                    </Link>
                  ))}
                </div>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
