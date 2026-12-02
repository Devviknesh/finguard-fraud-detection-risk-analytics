import { Link } from "react-router-dom";
import {
  Activity,
  ArrowRight,
  BarChart3,
  CheckCircle2,
  ClipboardCheck,
  Cpu,
  Database,
  Lock,
  ShieldCheck,
} from "lucide-react";
import { ShieldLogo } from "@/components/ui/ShieldLogo";
import { useAuth } from "@/hooks/useAuth";

export function LandingPage() {
  const { user } = useAuth();

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900 dark:bg-slate-950 dark:text-slate-100">
      {/* Header */}
      <header className="border-b border-slate-200 bg-white/90 backdrop-blur dark:border-slate-800 dark:bg-slate-900/90">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-4 py-4 sm:px-6">
          <div className="flex items-center gap-3">
            <ShieldLogo className="h-9 w-9" />
            <div>
              <span className="text-lg font-bold tracking-tight text-navy-900 dark:text-white">FinGuard</span>
              <span className="ml-2 hidden rounded bg-slate-100 px-2 py-0.5 text-[11px] font-medium text-slate-600 dark:bg-slate-800 dark:text-slate-300 sm:inline">
                Portfolio Prototype
              </span>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <a
              href="https://github.com/Devviknesh/finguard-fraud-detection-risk-analytics"
              target="_blank"
              rel="noreferrer"
              className="hidden sm:inline-flex items-center rounded-lg border border-slate-300 px-3.5 py-2 text-sm font-medium text-slate-700 hover:bg-slate-100 dark:border-slate-700 dark:text-slate-200 dark:hover:bg-slate-800"
            >
              GitHub Repo
            </a>
            <Link
              to={user ? "/dashboard" : "/login"}
              className="inline-flex items-center gap-2 rounded-lg bg-navy-900 px-4 py-2 text-sm font-semibold text-white hover:bg-navy-800 dark:bg-sky-600 dark:hover:bg-sky-500"
            >
              {user ? "Open Dashboard" : "Launch Dashboard"}
              <ArrowRight className="h-4 w-4" />
            </Link>
          </div>
        </div>
      </header>

      {/* Hero */}
      <section className="mx-auto max-w-6xl px-4 py-14 sm:px-6 lg:py-20">
        <div className="grid gap-10 lg:grid-cols-12 lg:items-center">
          <div className="lg:col-span-7 space-y-6">
            <div className="inline-flex items-center gap-2 rounded-full border border-sky-200 bg-sky-50 px-3 py-1 text-xs font-semibold text-sky-800 dark:border-sky-800 dark:bg-sky-950/60 dark:text-sky-300">
              <ShieldCheck className="h-3.5 w-3.5" />
              Explainable Digital Risk & Transaction Monitoring System
            </div>
            <h1 className="text-3xl font-bold tracking-tight text-navy-950 dark:text-white sm:text-4xl lg:text-5xl">
              FinGuard — Banking Transaction Fraud Detection & Risk Analytics
            </h1>
            <p className="text-base leading-relaxed text-slate-600 dark:text-slate-300 sm:text-lg">
              Intelligent Transaction Monitoring, Fraud Detection & Financial Risk Management. Built with a transparent
              0–100 rule-based scoring engine, causal Scikit-learn Isolation Forest anomaly detection, role-based
              investigation workflows, and append-only audit trails.
            </p>
            <div className="flex flex-wrap gap-3">
              <Link
                to={user ? "/dashboard" : "/login"}
                className="inline-flex items-center gap-2 rounded-lg bg-navy-900 px-5 py-3 text-sm font-semibold text-white shadow-sm hover:bg-navy-800 dark:bg-sky-600 dark:hover:bg-sky-500"
              >
                Launch Dashboard
                <ArrowRight className="h-4 w-4" />
              </Link>
              <Link
                to="/login?demo=analyst"
                className="inline-flex items-center gap-2 rounded-lg border border-slate-300 bg-white px-5 py-3 text-sm font-semibold text-slate-800 hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-100 dark:hover:bg-slate-800"
              >
                Demo Access (Analyst / Auditor)
              </Link>
            </div>
          </div>

          {/* Architecture Summary Card */}
          <div className="lg:col-span-5">
            <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900">
              <div className="text-xs font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400">
                Sample Explainable Risk Output
              </div>
              <div className="mt-3 flex items-baseline justify-between border-b border-slate-100 pb-3 dark:border-slate-800">
                <div>
                  <div className="font-mono text-sm font-semibold text-slate-900 dark:text-white">TXN-2026-001245</div>
                  <div className="text-xs text-slate-500">INR ₹85,000.00 · IMPS · Unfamiliar Device</div>
                </div>
                <span className="rounded-full bg-rose-100 px-3 py-1 text-xs font-bold text-rose-800 dark:bg-rose-950 dark:text-rose-300">
                  CRITICAL · 80/100
                </span>
              </div>
              <ul className="mt-4 space-y-2.5 text-xs">
                {[
                  ["Amount substantially above historical average", "+25"],
                  ["Multiple transactions within short time window", "+20"],
                  ["Previously unseen transaction location", "+15"],
                  ["New or unfamiliar device detected", "+10"],
                  ["Unusual late-night IST transaction time", "+10"],
                ].map(([label, pts]) => (
                  <li key={label} className="flex items-center justify-between gap-2 text-slate-700 dark:text-slate-300">
                    <span className="flex items-center gap-2">
                      <CheckCircle2 className="h-3.5 w-3.5 text-rose-500 shrink-0" />
                      {label}
                    </span>
                    <span className="font-mono font-semibold text-rose-600 dark:text-rose-400">{pts}</span>
                  </li>
                ))}
              </ul>
              <div className="mt-4 rounded-lg bg-slate-50 p-3 text-xs text-slate-600 dark:bg-slate-800/70 dark:text-slate-300">
                <strong>Recommended Action:</strong> Refer immediately for manual fraud investigation.
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Capabilities */}
      <section className="border-t border-slate-200 bg-white py-14 dark:border-slate-800 dark:bg-slate-900/50">
        <div className="mx-auto max-w-6xl px-4 sm:px-6">
          <h2 className="text-xl font-bold text-navy-950 dark:text-white sm:text-2xl">
            Core Risk Management & Engineering Capabilities
          </h2>
          <div className="mt-8 grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
            {[
              {
                icon: Activity,
                title: "Transaction Monitoring",
                desc: "Detective control across 10,600+ synthetic transactions across UPI, Card, ATM, IMPS, NEFT, and Online Banking.",
              },
              {
                icon: ShieldCheck,
                title: "Explainable Rule Scoring",
                desc: "Causal 0–100 heuristic scoring with configurable rule weights, versioned thresholds, and zero future-data leakage.",
              },
              {
                icon: Cpu,
                title: "Isolation Forest ML",
                desc: "Supplementary unsupervised anomaly detection trained chronologically with transparent confusion matrix & FPR metrics.",
              },
              {
                icon: ClipboardCheck,
                title: "Alert Investigation Workflow",
                desc: "Corrective control lifecycle (Open, Under Review, Confirmed Fraud, False Positive, Resolved) with analyst notes.",
              },
              {
                icon: Lock,
                title: "RBAC & Audit Trails",
                desc: "Server-side separation of duties across Admin, Risk Analyst, and read-only Auditor roles with append-only logging.",
              },
              {
                icon: BarChart3,
                title: "Interactive Simulator & Reports",
                desc: "Live transaction simulator with preset fraud scenarios, CSV exports, and printable executive risk summaries.",
              },
            ].map((item) => {
              const Icon = item.icon;
              return (
                <div
                  key={item.title}
                  className="rounded-xl border border-slate-200 bg-slate-50/70 p-5 dark:border-slate-800 dark:bg-slate-900"
                >
                  <div className="inline-flex rounded-lg bg-navy-900/10 p-2.5 text-navy-900 dark:bg-sky-500/15 dark:text-sky-300">
                    <Icon className="h-5 w-5" />
                  </div>
                  <h3 className="mt-3 text-base font-semibold text-slate-900 dark:text-white">{item.title}</h3>
                  <p className="mt-1.5 text-sm leading-relaxed text-slate-600 dark:text-slate-400">{item.desc}</p>
                </div>
              );
            })}
          </div>
        </div>
      </section>

      {/* Architecture & Tech Stack */}
      <section className="mx-auto max-w-6xl px-4 py-12 sm:px-6">
        <div className="rounded-2xl border border-slate-200 bg-white p-6 dark:border-slate-800 dark:bg-slate-900">
          <div className="flex items-center gap-2 text-sm font-semibold text-navy-900 dark:text-sky-300">
            <Database className="h-4 w-4" />
            Technology Architecture
          </div>
          <p className="mt-2 text-sm text-slate-600 dark:text-slate-400">
            React + TypeScript + Tailwind + Recharts → FastAPI REST API (Argon2 + JWT + RBAC) → Explainable Rule
            Engine & Scikit-learn Isolation Forest → PostgreSQL (Neon) / SQLite via SQLAlchemy & Alembic.
          </p>
        </div>

        <footer className="mt-8 rounded-xl border border-amber-200 bg-amber-50/70 p-4 text-xs leading-relaxed text-amber-900 dark:border-amber-900/60 dark:bg-amber-950/30 dark:text-amber-200">
          <strong>Synthetic Data & Educational Disclaimer:</strong> FinGuard is an independent portfolio and educational
          prototype built exclusively with deterministic synthetic financial data. No real customer PII, bank accounts,
          or payment processing are involved, and this prototype does not represent a certified regulatory compliance
          product.
        </footer>
      </section>
    </div>
  );
}
