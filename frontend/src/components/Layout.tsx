import React, { useState } from "react";
import { NavLink, useNavigate } from "react-router-dom";
import {
  Activity,
  BarChart3,
  ClipboardList,
  FileSpreadsheet,
  FlaskConical,
  LayoutDashboard,
  LogOut,
  Menu,
  Moon,
  Settings,
  ShieldAlert,
  Sun,
  Users,
  X,
} from "lucide-react";
import { useAuth } from "@/hooks/useAuth";
import { useTheme } from "@/hooks/useTheme";
import { RoleBadge } from "@/components/ui/Badges";
import { ShieldLogo } from "@/components/ui/ShieldLogo";

const NAV_ITEMS = [
  { to: "/dashboard", label: "Executive Dashboard", icon: LayoutDashboard, roles: ["admin", "analyst", "auditor"] },
  { to: "/transactions", label: "Transaction Monitoring", icon: Activity, roles: ["admin", "analyst", "auditor"] },
  { to: "/alerts", label: "Fraud Alerts", icon: ShieldAlert, roles: ["admin", "analyst", "auditor"] },
  { to: "/customers", label: "Customer Profiles", icon: Users, roles: ["admin", "analyst", "auditor"] },
  { to: "/analytics", label: "Risk & ML Analytics", icon: BarChart3, roles: ["admin", "analyst", "auditor"] },
  { to: "/simulator", label: "Transaction Simulator", icon: FlaskConical, roles: ["admin", "analyst", "auditor"] },
  { to: "/audit-logs", label: "Audit Logs", icon: ClipboardList, roles: ["admin", "auditor"] },
  { to: "/reports", label: "Reports", icon: FileSpreadsheet, roles: ["admin", "analyst", "auditor"] },
  { to: "/settings", label: "Settings & Admin", icon: Settings, roles: ["admin", "analyst", "auditor"] },
];

export function Layout({ children }: { children: React.ReactNode }) {
  const { user, logout } = useAuth();
  const { theme, toggleTheme } = useTheme();
  const navigate = useNavigate();
  const [mobileOpen, setMobileOpen] = useState(false);

  const handleLogout = async () => {
    await logout();
    navigate("/login");
  };

  const visibleItems = NAV_ITEMS.filter((item) => !user || item.roles.includes(user.role));

  const sidebarContent = (
    <div className="flex h-full flex-col bg-navy-950 text-slate-200">
      <div className="flex items-center justify-between border-b border-white/10 px-5 py-4">
        <NavLink to="/dashboard" className="flex items-center gap-3" onClick={() => setMobileOpen(false)}>
          <ShieldLogo className="h-8 w-8" />
          <div>
            <div className="text-base font-bold tracking-tight text-white">FinGuard</div>
            <div className="text-[11px] font-medium text-sky-300/80">Risk & Fraud Analytics</div>
          </div>
        </NavLink>
        <button
          type="button"
          onClick={() => setMobileOpen(false)}
          className="rounded p-1 text-slate-400 hover:bg-white/10 lg:hidden"
          aria-label="Close sidebar"
        >
          <X className="h-5 w-5" />
        </button>
      </div>

      <nav className="flex-1 space-y-1 overflow-y-auto px-3 py-4">
        {visibleItems.map((item) => {
          const Icon = item.icon;
          return (
            <NavLink
              key={item.to}
              to={item.to}
              onClick={() => setMobileOpen(false)}
              className={({ isActive }) =>
                `flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-colors ${
                  isActive
                    ? "bg-sky-500/15 text-sky-300 border border-sky-400/25"
                    : "text-slate-300 hover:bg-white/5 hover:text-white border border-transparent"
                }`
              }
            >
              <Icon className="h-4 w-4 shrink-0" />
              <span>{item.label}</span>
            </NavLink>
          );
        })}
      </nav>

      <div className="border-t border-white/10 p-4">
        <div className="rounded-lg bg-white/5 p-3">
          <div className="text-xs font-medium text-white truncate">{user?.full_name}</div>
          <div className="text-[11px] text-slate-400 truncate mb-2">{user?.email}</div>
          {user && <RoleBadge role={user.role} isDemo={user.is_demo} />}
        </div>
        <button
          type="button"
          onClick={handleLogout}
          className="mt-3 flex w-full items-center justify-center gap-2 rounded-lg border border-white/15 px-3 py-2 text-xs font-medium text-slate-200 hover:bg-white/10 transition-colors"
        >
          <LogOut className="h-3.5 w-3.5" />
          Sign Out
        </button>
      </div>
    </div>
  );

  return (
    <div className="flex min-h-screen bg-slate-50 dark:bg-slate-950">
      {/* Desktop Sidebar */}
      <aside className="no-print hidden w-64 shrink-0 lg:block">{sidebarContent}</aside>

      {/* Mobile Drawer */}
      {mobileOpen && (
        <div className="no-print fixed inset-0 z-50 flex lg:hidden">
          <div className="fixed inset-0 bg-slate-950/60" onClick={() => setMobileOpen(false)} />
          <div className="relative w-64 max-w-[85vw]">{sidebarContent}</div>
        </div>
      )}

      {/* Main Content */}
      <div className="flex flex-1 flex-col min-w-0">
        <header className="no-print sticky top-0 z-30 flex h-14 items-center justify-between border-b border-slate-200 bg-white/95 px-4 backdrop-blur dark:border-slate-800 dark:bg-slate-900/95 sm:px-6">
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={() => setMobileOpen(true)}
              className="rounded-lg border border-slate-200 p-1.5 text-slate-600 hover:bg-slate-100 dark:border-slate-700 dark:text-slate-300 dark:hover:bg-slate-800 lg:hidden"
              aria-label="Open menu"
            >
              <Menu className="h-5 w-5" />
            </button>
            <div className="hidden sm:flex items-center gap-2 text-xs text-slate-500 dark:text-slate-400">
              <span className="inline-block h-2 w-2 rounded-full bg-emerald-500" />
              <span>Synthetic Banking Dataset · INR (₹) · IST (UTC+5:30)</span>
            </div>
          </div>

          <div className="flex items-center gap-3">
            {user?.is_demo && (
              <span className="hidden md:inline-flex items-center rounded-full border border-amber-200 bg-amber-50 px-2.5 py-0.5 text-[11px] font-medium text-amber-800 dark:border-amber-800 dark:bg-amber-950/50 dark:text-amber-300">
                Portfolio Demo Session (Restricted)
              </span>
            )}
            <button
              type="button"
              onClick={toggleTheme}
              className="rounded-lg border border-slate-200 p-2 text-slate-600 hover:bg-slate-100 dark:border-slate-700 dark:text-slate-300 dark:hover:bg-slate-800"
              aria-label="Toggle color theme"
            >
              {theme === "dark" ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
            </button>
          </div>
        </header>

        <main className="flex-1 p-4 sm:p-6 lg:p-8 max-w-[1440px] w-full mx-auto">{children}</main>
      </div>
    </div>
  );
}
