import React, { createContext, useContext, useEffect, useState } from "react";
import { api } from "@/services/api";
import { User, UserRole } from "@/types";

interface AuthContextValue {
  user: User | null;
  loading: boolean;
  login: (email: string, password: string, totpCode?: string) => Promise<{ requires2fa?: boolean; user?: User }>;
  logout: () => Promise<void>;
  refreshUser: () => Promise<void>;
  getDashboardRoute: (role?: UserRole) => string;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function getDashboardRouteForRole(role?: UserRole): string {
  switch (role) {
    case "SUPER_ADMIN":
    case "EXAM_ADMIN":
    case "HOD":
      return "/admin/dashboard";
    case "INVIGILATOR":
      return "/invigilator/dashboard";
    case "STUDENT":
      return "/student/dashboard";
    default:
      return "/login";
  }
}

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(() => {
    const cached = localStorage.getItem("examsphere_user");
    return cached ? JSON.parse(cached) : null;
  });
  const [loading, setLoading] = useState(true);

  const refreshUser = async () => {
    const token = localStorage.getItem("examsphere_access_token");
    if (!token) {
      setUser(null);
      setLoading(false);
      return;
    }
    try {
      const { data } = await api.get<User>("/auth/me/");
      setUser(data);
      localStorage.setItem("examsphere_user", JSON.stringify(data));
    } catch {
      setUser(null);
      localStorage.removeItem("examsphere_access_token");
      localStorage.removeItem("examsphere_refresh_token");
      localStorage.removeItem("examsphere_user");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    refreshUser();
  }, []);

  const login = async (email: string, password: string, totpCode = "") => {
    const res = await api.post("/auth/login/", { email, password, totp_code: totpCode });
    if (res.status === 202 || res.data?.requires_2fa) {
      return { requires2fa: true };
    }
    const { access, refresh, user: loggedUser } = res.data;
    localStorage.setItem("examsphere_access_token", access);
    localStorage.setItem("examsphere_refresh_token", refresh);
    localStorage.setItem("examsphere_user", JSON.stringify(loggedUser));
    setUser(loggedUser);
    return { user: loggedUser };
  };

  const logout = async () => {
    const refresh = localStorage.getItem("examsphere_refresh_token");
    try {
      await api.post("/auth/logout/", { refresh });
    } catch {
      // ignore network error on logout
    }
    localStorage.removeItem("examsphere_access_token");
    localStorage.removeItem("examsphere_refresh_token");
    localStorage.removeItem("examsphere_user");
    setUser(null);
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        loading,
        login,
        logout,
        refreshUser,
        getDashboardRoute: (r) => getDashboardRouteForRole(r || user?.role),
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used within AuthProvider");
  return ctx;
}
