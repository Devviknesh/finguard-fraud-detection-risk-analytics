import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { ArrowLeft, Eye, EyeOff, Lock, Mail, ShieldAlert, UserCheck } from "lucide-react";
import { ShieldLogo } from "@/components/ui/ShieldLogo";
import { useAuth } from "@/hooks/useAuth";
import { useToast } from "@/components/ui/Toast";
import type { UserRole } from "@/types";

export function LoginPage() {
  const { login, demoLogin } = useAuth();
  const { notify } = useToast();
  const navigate = useNavigate();

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    if (!email.trim() || password.length < 6) {
      setError("Please enter a valid email address and password (minimum 6 characters).");
      return;
    }
    setSubmitting(true);
    try {
      const user = await login(email.trim(), password);
      notify(`Signed in as ${user.full_name}`, "success");
      navigate("/dashboard");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Authentication failed");
    } finally {
      setSubmitting(false);
    }
  };

  const handleDemo = async (role: UserRole) => {
    setError(null);
    setSubmitting(true);
    try {
      const user = await demoLogin(role);
      notify(`Demo session started (${user.role.toUpperCase()})`, "success");
      navigate("/dashboard");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Demo login unavailable");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="flex min-h-screen flex-col justify-center bg-slate-50 px-4 py-10 dark:bg-slate-950 sm:px-6">
      <div className="mx-auto w-full max-w-md">
        <Link
          to="/"
          className="mb-6 inline-flex items-center gap-1.5 text-sm font-medium text-slate-600 hover:text-navy-900 dark:text-slate-400 dark:hover:text-white"
        >
          <ArrowLeft className="h-4 w-4" />
          Back to FinGuard Overview
        </Link>

        <div className="rounded-2xl border border-slate-200 bg-white p-7 shadow-sm dark:border-slate-800 dark:bg-slate-900">
          <div className="flex items-center gap-3">
            <ShieldLogo className="h-10 w-10" />
            <div>
              <h1 className="text-xl font-bold text-navy-950 dark:text-white">Sign in to FinGuard</h1>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                Role-based fraud monitoring & risk analytics
              </p>
            </div>
          </div>

          {error && (
            <div
              role="alert"
              className="mt-5 flex items-start gap-2 rounded-lg border border-rose-200 bg-rose-50 p-3 text-xs text-rose-800 dark:border-rose-800 dark:bg-rose-950/60 dark:text-rose-200"
            >
              <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0" />
              <span>{error}</span>
            </div>
          )}

          <form onSubmit={handleSubmit} className="mt-6 space-y-4">
            <div>
              <label htmlFor="email" className="block text-xs font-semibold uppercase tracking-wide text-slate-600 dark:text-slate-300">
                Work Email
              </label>
              <div className="relative mt-1.5">
                <Mail className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
                <input
                  id="email"
                  type="email"
                  autoComplete="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="analyst.demo@finguard.in"
                  className="w-full rounded-lg border border-slate-300 bg-white py-2 pl-9 pr-3 text-sm text-slate-900 focus:border-navy-800 focus:outline-none focus:ring-2 focus:ring-sky-500/20 dark:border-slate-700 dark:bg-slate-950 dark:text-white"
                />
              </div>
            </div>

            <div>
              <label htmlFor="password" className="block text-xs font-semibold uppercase tracking-wide text-slate-600 dark:text-slate-300">
                Password
              </label>
              <div className="relative mt-1.5">
                <Lock className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
                <input
                  id="password"
                  type={showPassword ? "text" : "password"}
                  autoComplete="current-password"
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="••••••••••••"
                  className="w-full rounded-lg border border-slate-300 bg-white py-2 pl-9 pr-10 text-sm text-slate-900 focus:border-navy-800 focus:outline-none focus:ring-2 focus:ring-sky-500/20 dark:border-slate-700 dark:bg-slate-950 dark:text-white"
                />
                <button
                  type="button"
                  onClick={() => setShowPassword((prev) => !prev)}
                  className="absolute right-2.5 top-2 rounded p-0.5 text-slate-400 hover:text-slate-700 dark:hover:text-slate-200"
                  aria-label={showPassword ? "Hide password" : "Show password"}
                >
                  {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                </button>
              </div>
            </div>

            <button
              type="submit"
              disabled={submitting}
              className="w-full rounded-lg bg-navy-900 py-2.5 text-sm font-semibold text-white hover:bg-navy-800 disabled:opacity-60 dark:bg-sky-600 dark:hover:bg-sky-500"
            >
              {submitting ? "Authenticating..." : "Sign In"}
            </button>
          </form>

          {/* Portfolio Reviewer Demo Access */}
          <div className="mt-6 border-t border-slate-200 pt-5 dark:border-slate-800">
            <div className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">
              <UserCheck className="h-3.5 w-3.5 text-sky-600" />
              Portfolio Reviewer Demo Access
            </div>
            <p className="mt-1 text-[11px] text-slate-500 dark:text-slate-400">
              Demo sessions use isolated synthetic data and restrict destructive or credential-changing actions.
            </p>
            <div className="mt-3 grid grid-cols-1 gap-2 sm:grid-cols-3">
              <button
                type="button"
                disabled={submitting}
                onClick={() => handleDemo("analyst")}
                className="rounded-lg border border-sky-200 bg-sky-50 px-3 py-2 text-left hover:bg-sky-100 dark:border-sky-800 dark:bg-sky-950/50 dark:hover:bg-sky-900/60"
              >
                <div className="text-xs font-semibold text-sky-900 dark:text-sky-200">Risk Analyst</div>
                <div className="text-[10px] text-sky-700 dark:text-sky-400">Investigate & Simulate</div>
              </button>
              <button
                type="button"
                disabled={submitting}
                onClick={() => handleDemo("auditor")}
                className="rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 text-left hover:bg-slate-100 dark:border-slate-700 dark:bg-slate-800/70 dark:hover:bg-slate-800"
              >
                <div className="text-xs font-semibold text-slate-900 dark:text-slate-200">Auditor</div>
                <div className="text-[10px] text-slate-600 dark:text-slate-400">Read-Only & Audit Logs</div>
              </button>
              <button
                type="button"
                disabled={submitting}
                onClick={() => handleDemo("admin")}
                className="rounded-lg border border-indigo-200 bg-indigo-50 px-3 py-2 text-left hover:bg-indigo-100 dark:border-indigo-800 dark:bg-indigo-950/50 dark:hover:bg-indigo-900/60"
              >
                <div className="text-xs font-semibold text-indigo-900 dark:text-indigo-200">Admin Preview</div>
                <div className="text-[10px] text-indigo-700 dark:text-indigo-400">View Rules & RBAC</div>
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
