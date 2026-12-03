import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import { apiFetch, setAccessToken, setDemoSessionId } from "@/lib/api";
import type { TokenResponse, UserRole, UserSummary } from "@/types";

interface AuthContextValue {
  user: UserSummary | null;
  loading: boolean;
  login: (email: string, password: string) => Promise<UserSummary>;
  demoLogin: (role: UserRole) => Promise<UserSummary>;
  logout: () => Promise<void>;
  refreshUser: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<UserSummary | null>(null);
  const [loading, setLoading] = useState(true);

  const refreshUser = useCallback(async () => {
    try {
      const res = await apiFetch<{ authenticated: boolean; user: UserSummary | null }>("/auth/session");
      if (res.authenticated && res.user) {
        setUser(res.user);
      } else {
        setUser(null);
        setAccessToken(null);
      }
    } catch {
      setUser(null);
      setAccessToken(null);
    }
  }, []);

  useEffect(() => {
    (async () => {
      await refreshUser();
      setLoading(false);
    })();
  }, [refreshUser]);

  const login = useCallback(async (email: string, password: string) => {
    const res = await apiFetch<TokenResponse>("/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    });
    setAccessToken(res.access_token);
    if (res.demo_session_id) setDemoSessionId(res.demo_session_id);
    setUser(res.user);
    return res.user;
  }, []);

  const demoLogin = useCallback(async (role: UserRole) => {
    const res = await apiFetch<TokenResponse>("/auth/demo-login", {
      method: "POST",
      body: JSON.stringify({ role }),
    });
    setAccessToken(res.access_token);
    if (res.demo_session_id) setDemoSessionId(res.demo_session_id);
    setUser(res.user);
    return res.user;
  }, []);

  const logout = useCallback(async () => {
    try {
      await apiFetch("/auth/logout", { method: "POST" });
    } catch {
      // ignore logout transport error
    }
    setAccessToken(null);
    setUser(null);
  }, []);

  return (
    <AuthContext.Provider value={{ user, loading, login, demoLogin, logout, refreshUser }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider");
  return ctx;
}
