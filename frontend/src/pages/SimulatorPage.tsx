import React, { useEffect, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { AlertTriangle, CheckCircle2, Cpu, FlaskConical, Lock, Play, ShieldAlert } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { formatINR, formatIST } from "@/lib/format";
import { AlertStatusBadge, RiskBadge } from "@/components/ui/Badges";
import { useAuth } from "@/hooks/useAuth";
import { useToast } from "@/components/ui/Toast";
import type { CustomerItem, RiskAssessment, TransactionItem } from "@/types";

interface SimulationResult {
  transaction: TransactionItem;
  risk_assessment: RiskAssessment;
  alert_created: boolean;
  alert: { id: number; alert_ref: string; status: string; risk_score: number; risk_level: string } | null;
  disclaimer: string;
}

const CITIES = [
  "Mumbai",
  "Delhi",
  "Bengaluru",
  "Hyderabad",
  "Chennai",
  "Pune",
  "Kolkata",
  "Ahmedabad",
  "Jaipur",
  "Kochi",
  "Chandigarh",
  "Lucknow",
  "Surat",
  "Indore",
  "Nagpur",
  "London",
  "Dubai",
  "Singapore",
];
const CATEGORIES = [
  "Retail & Groceries",
  "Food & Dining",
  "Utilities & Telecom",
  "Travel & Transit",
  "Electronics & Apparel",
  "Crypto & Digital Assets",
  "Luxury Jewellery",
  "Gambling & Betting",
  "Cross-Border Remittance",
];

export function SimulatorPage() {
  const { user } = useAuth();
  const { notify } = useToast();
  const queryClient = useQueryClient();

  const customersQ = useQuery({
    queryKey: ["sim-customers"],
    queryFn: () => apiFetch<{ items: CustomerItem[] }>("/customers?page=1&page_size=25"),
  });

  const [customerId, setCustomerId] = useState<number>(1);
  const [amount, setAmount] = useState("2450");
  const [txType, setTxType] = useState("PURCHASE");
  const [channel, setChannel] = useState("UPI");
  const [merchantName, setMerchantName] = useState("BigBasket Fresh");
  const [merchantCategory, setMerchantCategory] = useState("Retail & Groceries");
  const [city, setCity] = useState("Mumbai");
  const [country, setCountry] = useState("India");
  const [deviceId, setDeviceId] = useState("DEV-0001-HOME");
  const [txStatus, setTxStatus] = useState("SUCCESS");
  const [timeMode, setTimeMode] = useState<"now" | "daytime" | "late_night">("daytime");
  const [presetLoading, setPresetLoading] = useState(false);
  const [result, setResult] = useState<SimulationResult | null>(null);

  const selectedCustomer = customersQ.data?.items.find((c) => c.id === customerId);

  useEffect(() => {
    if (customersQ.data?.items.length && !selectedCustomer) {
      const first = customersQ.data.items[0];
      setCustomerId(first.id);
      setCity(first.city);
    }
  }, [customersQ.data, selectedCustomer]);

  const isAuditor = user?.role === "auditor";

  const simulateMutation = useMutation({
    mutationFn: () => {
      let occurredAtIso: string | undefined;
      if (timeMode === "late_night") {
        // 02:15 IST -> 20:45 UTC
        const d = new Date();
        d.setUTCHours(20, 45, 0, 0);
        occurredAtIso = d.toISOString();
      } else if (timeMode === "daytime") {
        // 14:30 IST -> 09:00 UTC
        const d = new Date();
        d.setUTCHours(9, 0, 0, 0);
        occurredAtIso = d.toISOString();
      }
      return apiFetch<SimulationResult>("/transactions/simulate", {
        method: "POST",
        body: JSON.stringify({
          customer_id: customerId,
          amount: Number(amount),
          transaction_type: txType,
          channel,
          merchant_name: merchantName,
          merchant_category: merchantCategory,
          city,
          country: city === "London" ? "UK" : city === "Dubai" ? "UAE" : city === "Singapore" ? "Singapore" : country,
          device_id: deviceId,
          status: txStatus,
          occurred_at: occurredAtIso,
        }),
      });
    },
    onSuccess: (data) => {
      setResult(data);
      notify(
        data.alert_created
          ? `Simulated ${data.transaction.transaction_ref}: Alert ${data.alert?.alert_ref} generated`
          : `Simulated ${data.transaction.transaction_ref}: Risk Score ${data.risk_assessment.risk_score}/100`,
        data.alert_created ? "info" : "success"
      );
      queryClient.invalidateQueries({ queryKey: ["transactions"] });
      queryClient.invalidateQueries({ queryKey: ["alerts"] });
      queryClient.invalidateQueries({ queryKey: ["dashboard-summary"] });
    },
    onError: (err) => notify(err instanceof Error ? err.message : "Simulation failed", "error"),
  });

  const applyPreset = async (preset: "normal" | "large" | "rapid" | "device_loc" | "critical") => {
    const cust = selectedCustomer || customersQ.data?.items[0];
    const homeCity = cust?.city || "Mumbai";

    // Fetch customer's first known device if possible
    if (preset === "normal") {
      setPresetLoading(true);
      setAmount("1850");
      setTxType("PURCHASE");
      setChannel("UPI");
      setMerchantName("Swiggy Foods");
      setMerchantCategory("Food & Dining");
      setCity(homeCity);
      setCountry("India");
      setTxStatus("SUCCESS");
      setTimeMode("daytime");
      try {
        const prof = await apiFetch<{ frequently_used_devices: { device_id: string; is_known: boolean }[] }>(
          `/customers/${customerId}/risk-profile`
        );
        const known = prof.frequently_used_devices.find((d) => d.is_known);
        setDeviceId(known ? known.device_id : `DEV-${String(customerId).padStart(4, "0")}-KNOWN`);
      } catch {
        setDeviceId(`DEV-${String(customerId).padStart(4, "0")}-KNOWN`);
      } finally {
        setPresetLoading(false);
      }
    } else if (preset === "large") {
      setAmount("95000");
      setTxType("TRANSFER");
      setChannel("NEFT");
      setMerchantName("Apex Capital Transfer");
      setMerchantCategory("Retail & Groceries");
      setCity(homeCity);
      setCountry("India");
      setDeviceId("DEV-ROGUE-8821");
      setTxStatus("SUCCESS");
      setTimeMode("daytime");
    } else if (preset === "rapid") {
      setAmount("28500");
      setTxType("PURCHASE");
      setChannel("UPI");
      setMerchantName("Vortex CoinX");
      setMerchantCategory("Crypto & Digital Assets");
      setCity(homeCity === "Mumbai" ? "Delhi" : "Mumbai");
      setCountry("India");
      setDeviceId("DEV-RAPID-9012");
      setTxStatus("SUCCESS");
      setTimeMode("daytime");
    } else if (preset === "device_loc") {
      setAmount("42000");
      setTxType("PURCHASE");
      setChannel("CREDIT_CARD");
      setMerchantName("Royal Diamond House");
      setMerchantCategory("Luxury Jewellery");
      setCity("Dubai");
      setCountry("UAE");
      setDeviceId("DEV-UNFAMILIAR-4431");
      setTxStatus("SUCCESS");
      setTimeMode("daytime");
    } else if (preset === "critical") {
      setAmount("185000");
      setTxType("TRANSFER");
      setChannel("IMPS");
      setMerchantName("GlobalWire Remit");
      setMerchantCategory("Cross-Border Remittance");
      setCity("London");
      setCountry("UK");
      setDeviceId("DEV-NEW-CRITICAL-999");
      setTxStatus("SUCCESS");
      setTimeMode("late_night");
    }
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    simulateMutation.mutate();
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="flex items-center gap-2 text-2xl font-bold text-navy-950 dark:text-white">
          <FlaskConical className="h-6 w-6 text-sky-600" />
          Interactive Transaction Simulator
        </h1>
        <p className="text-sm text-slate-500 dark:text-slate-400">
          Submit a synthetic transaction or choose a preset fraud scenario to observe explainable rule scoring and ML
          anomaly detection in real time.
        </p>
      </div>

      {isAuditor && (
        <div className="flex items-center gap-2.5 rounded-xl border border-amber-200 bg-amber-50 p-4 text-xs text-amber-900 dark:border-amber-800 dark:bg-amber-950/50 dark:text-amber-200">
          <Lock className="h-4 w-4 shrink-0" />
          Auditor accounts have read-only access and cannot submit simulated transactions. Switch to Risk Analyst or
          Admin Preview to run live simulations.
        </div>
      )}

      {/* Preset Scenarios */}
      <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm dark:border-slate-800 dark:bg-slate-900">
        <div className="text-xs font-semibold uppercase tracking-wide text-slate-500 mb-3">
          One-Click Demo Scenarios
        </div>
        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            disabled={customersQ.isLoading || presetLoading}
            onClick={() => applyPreset("normal")}
            className="rounded-lg border border-emerald-200 bg-emerald-50 px-3 py-1.5 text-xs font-semibold text-emerald-800 hover:bg-emerald-100 disabled:opacity-50 dark:border-emerald-800 dark:bg-emerald-950/50 dark:text-emerald-300"
          >
            Normal Transaction
          </button>
          <button
            type="button"
            disabled={customersQ.isLoading || presetLoading}
            onClick={() => applyPreset("large")}
            className="rounded-lg border border-amber-200 bg-amber-50 px-3 py-1.5 text-xs font-semibold text-amber-800 hover:bg-amber-100 disabled:opacity-50 dark:border-amber-800 dark:bg-amber-950/50 dark:text-amber-300"
          >
            Unusually Large Amount
          </button>
          <button
            type="button"
            disabled={customersQ.isLoading || presetLoading}
            onClick={() => applyPreset("rapid")}
            className="rounded-lg border border-orange-200 bg-orange-50 px-3 py-1.5 text-xs font-semibold text-orange-800 hover:bg-orange-100 disabled:opacity-50 dark:border-orange-800 dark:bg-orange-950/50 dark:text-orange-300"
          >
            High-Risk Crypto Activity
          </button>
          <button
            type="button"
            disabled={customersQ.isLoading || presetLoading}
            onClick={() => applyPreset("device_loc")}
            className="rounded-lg border border-orange-200 bg-orange-50 px-3 py-1.5 text-xs font-semibold text-orange-800 hover:bg-orange-100 disabled:opacity-50 dark:border-orange-800 dark:bg-orange-950/50 dark:text-orange-300"
          >
            Unfamiliar Device &amp; Location
          </button>
          <button
            type="button"
            disabled={customersQ.isLoading || presetLoading}
            onClick={() => applyPreset("critical")}
            className="rounded-lg border border-rose-200 bg-rose-50 px-3 py-1.5 text-xs font-semibold text-rose-800 hover:bg-rose-100 disabled:opacity-50 dark:border-rose-800 dark:bg-rose-950/50 dark:text-rose-300"
          >
            Critical-Risk Takeover
          </button>
        </div>
      </div>

      <div className="grid gap-6 lg:grid-cols-12">
        {/* Form */}
        <form
          onSubmit={handleSubmit}
          className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900 lg:col-span-6 space-y-4"
        >
          <h2 className="text-sm font-semibold text-slate-900 dark:text-white">Transaction Parameters</h2>

          <div className="grid gap-4 sm:grid-cols-2">
            <div className="sm:col-span-2">
              <label className="block text-xs font-medium text-slate-600 dark:text-slate-300 mb-1">Customer</label>
              <select
                aria-label="Customer"
                value={customerId}
                onChange={(e) => setCustomerId(Number(e.target.value))}
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs dark:border-slate-700 dark:bg-slate-950"
              >
                {(customersQ.data?.items || []).map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.customer_code} — {c.full_name} ({c.city}, {c.segment})
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-xs font-medium text-slate-600 dark:text-slate-300 mb-1">Amount (INR)</label>
              <input
                type="number"
                step="0.01"
                min="1"
                required
                value={amount}
                onChange={(e) => setAmount(e.target.value)}
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs font-mono dark:border-slate-700 dark:bg-slate-950"
              />
            </div>

            <div>
              <label className="block text-xs font-medium text-slate-600 dark:text-slate-300 mb-1">Channel</label>
              <select
                aria-label="Channel"
                value={channel}
                onChange={(e) => setChannel(e.target.value)}
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs dark:border-slate-700 dark:bg-slate-950"
              >
                <option value="UPI">UPI</option>
                <option value="DEBIT_CARD">Debit Card</option>
                <option value="CREDIT_CARD">Credit Card</option>
                <option value="ATM_WITHDRAWAL">ATM Withdrawal</option>
                <option value="IMPS">IMPS</option>
                <option value="NEFT">NEFT</option>
                <option value="ONLINE_BANKING">Online Banking</option>
              </select>
            </div>

            <div>
              <label className="block text-xs font-medium text-slate-600 dark:text-slate-300 mb-1">Transaction Type</label>
              <select
                aria-label="Transaction Type"
                value={txType}
                onChange={(e) => setTxType(e.target.value)}
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs dark:border-slate-700 dark:bg-slate-950"
              >
                <option value="PURCHASE">Purchase</option>
                <option value="TRANSFER">Transfer</option>
                <option value="WITHDRAWAL">Withdrawal</option>
                <option value="BILL_PAYMENT">Bill Payment</option>
                <option value="P2P">P2P</option>
              </select>
            </div>

            <div>
              <label className="block text-xs font-medium text-slate-600 dark:text-slate-300 mb-1">Merchant Category</label>
              <select
                aria-label="Merchant Category"
                value={merchantCategory}
                onChange={(e) => setMerchantCategory(e.target.value)}
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs dark:border-slate-700 dark:bg-slate-950"
              >
                {CATEGORIES.map((cat) => (
                  <option key={cat} value={cat}>
                    {cat}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-xs font-medium text-slate-600 dark:text-slate-300 mb-1">Merchant Name</label>
              <input
                type="text"
                required
                value={merchantName}
                onChange={(e) => setMerchantName(e.target.value)}
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs dark:border-slate-700 dark:bg-slate-950"
              />
            </div>

            <div>
              <label className="block text-xs font-medium text-slate-600 dark:text-slate-300 mb-1">City</label>
              <select
                aria-label="City"
                value={city}
                onChange={(e) => setCity(e.target.value)}
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs dark:border-slate-700 dark:bg-slate-950"
              >
                {CITIES.map((c) => (
                  <option key={c} value={c}>
                    {c}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-xs font-medium text-slate-600 dark:text-slate-300 mb-1">Device ID</label>
              <input
                type="text"
                required
                value={deviceId}
                onChange={(e) => setDeviceId(e.target.value)}
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs font-mono dark:border-slate-700 dark:bg-slate-950"
              />
            </div>

            <div>
              <label className="block text-xs font-medium text-slate-600 dark:text-slate-300 mb-1">
                Transaction Time Window
              </label>
              <select
                aria-label="Transaction Time Window"
                value={timeMode}
                onChange={(e) => setTimeMode(e.target.value as "now" | "daytime" | "late_night")}
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs dark:border-slate-700 dark:bg-slate-950"
              >
                <option value="daytime">Standard Daytime (02:30 PM IST)</option>
                <option value="now">Current UTC/IST Time</option>
                <option value="late_night">Late Night (02:15 AM IST)</option>
              </select>
            </div>
          </div>

          <button
            type="submit"
            disabled={isAuditor || presetLoading || simulateMutation.isPending}
            className="inline-flex w-full items-center justify-center gap-2 rounded-lg bg-navy-900 py-2.5 text-sm font-semibold text-white hover:bg-navy-800 disabled:opacity-50 dark:bg-sky-600 dark:hover:bg-sky-500"
          >
            <Play className="h-4 w-4" />
            {simulateMutation.isPending ? "Evaluating Rules & ML..." : "Run Fraud Detection Simulation"}
          </button>
        </form>

        {/* Results Panel */}
        <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900 lg:col-span-6">
          {!result ? (
            <div className="flex h-full min-h-[320px] flex-col items-center justify-center text-center text-slate-400">
              <ShieldAlert className="h-10 w-10 mb-3 opacity-60" />
              <div className="text-sm font-medium text-slate-600 dark:text-slate-300">
                Ready to Evaluate Simulated Transaction
              </div>
              <p className="mt-1 max-w-xs text-xs">
                Choose a preset scenario or customize parameters on the left and click &ldquo;Run Fraud Detection
                Simulation&rdquo;.
              </p>
            </div>
          ) : (
            <div className="space-y-5">
              <div className="flex items-start justify-between border-b border-slate-100 pb-4 dark:border-slate-800">
                <div>
                  <div className="font-mono text-xs text-slate-500">{result.transaction.transaction_ref}</div>
                  <div className="text-xl font-bold text-navy-950 dark:text-white">
                    {formatINR(result.transaction.amount)}
                  </div>
                  <div className="text-xs text-slate-500">
                    {result.transaction.channel} · {result.transaction.city} ·{" "}
                    {formatIST(result.transaction.occurred_at)}
                  </div>
                </div>
                <div className="text-right">
                  <div className="font-mono text-3xl font-bold tabular-nums text-navy-950 dark:text-white">
                    {result.risk_assessment.risk_score}
                    <span className="text-sm font-normal text-slate-400">/100</span>
                  </div>
                  <RiskBadge level={result.risk_assessment.risk_level} />
                </div>
              </div>

              {/* Triggered Factors */}
              <div>
                <h3 className="text-xs font-semibold uppercase tracking-wide text-slate-500 mb-2">
                  Triggered Rules &amp; Contributions
                </h3>
                {result.risk_assessment.factors.length === 0 ? (
                  <div className="flex items-center gap-2 rounded-lg border border-emerald-200 bg-emerald-50 p-3 text-xs text-emerald-800 dark:border-emerald-900 dark:bg-emerald-950/50 dark:text-emerald-200">
                    <CheckCircle2 className="h-4 w-4" />
                    No risk rules triggered. Transaction aligns with customer baseline.
                  </div>
                ) : (
                  <div className="space-y-2">
                    {result.risk_assessment.factors.map((f, idx) => (
                      <div
                        key={`${f.rule_code}-${idx}`}
                        className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-xs dark:border-slate-800 dark:bg-slate-950/60"
                      >
                        <div className="flex items-center justify-between font-semibold">
                          <span>{f.factor_name}</span>
                          <span className="font-mono text-rose-600">+{f.points}</span>
                        </div>
                        <p className="mt-1 text-slate-600 dark:text-slate-400">{f.evidence}</p>
                      </div>
                    ))}
                  </div>
                )}
              </div>

              {/* ML Result & Alert */}
              <div className="grid gap-3 sm:grid-cols-2 text-xs">
                <div className="rounded-lg border border-slate-200 p-3 dark:border-slate-800">
                  <div className="flex items-center gap-1.5 font-semibold text-slate-700 dark:text-slate-300">
                    <Cpu className="h-4 w-4 text-sky-600" /> ML Isolation Forest
                  </div>
                  <div className="mt-1.5 font-mono font-bold">
                    Score {result.risk_assessment.ml_anomaly_score.toFixed(3)} ·{" "}
                    {result.risk_assessment.ml_is_anomaly ? "Anomaly" : "Normal"}
                  </div>
                </div>
                <div className="rounded-lg border border-slate-200 p-3 dark:border-slate-800">
                  <div className="font-semibold text-slate-700 dark:text-slate-300">Recommended Action</div>
                  <div className="mt-1 text-slate-600 dark:text-slate-400">
                    {result.risk_assessment.recommended_action}
                  </div>
                </div>
              </div>

              {result.alert_created && result.alert && (
                <div className="flex items-center justify-between rounded-xl border border-rose-200 bg-rose-50 p-3.5 text-xs dark:border-rose-800 dark:bg-rose-950/50">
                  <div className="flex items-center gap-2 text-rose-900 dark:text-rose-200">
                    <AlertTriangle className="h-4 w-4 shrink-0 text-rose-600" />
                    <span>
                      Fraud Alert <strong className="font-mono">{result.alert.alert_ref}</strong> automatically created
                      for analyst review.
                    </span>
                  </div>
                  <Link
                    to={`/alerts?selected=${result.alert.id}`}
                    className="inline-flex items-center gap-1.5 font-semibold text-rose-700 underline dark:text-rose-300"
                  >
                    <AlertStatusBadge status={result.alert.status} />
                    Investigate
                  </Link>
                </div>
              )}

              <p className="text-[11px] text-slate-400">{result.disclaimer}</p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
