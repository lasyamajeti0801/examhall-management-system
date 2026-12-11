import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { GraduationCap, Lock, Mail, Shield } from "lucide-react";
import { useAuth } from "@/contexts/AuthContext";
import { useToast } from "@/contexts/ToastContext";
import { Button, Card, Input } from "@/components/ui";

export function LoginPage() {
  const { login, getDashboardRoute } = useAuth();
  const { toast } = useToast();
  const navigate = useNavigate();

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [totpCode, setTotpCode] = useState("");
  const [needs2fa, setNeeds2fa] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      const res = await login(email, password, totpCode);
      if (res.requires2fa) {
        setNeeds2fa(true);
        toast("Enter 2FA code from your authenticator app", "info");
      } else if (res.user) {
        toast(`Welcome back, ${res.user.full_name}`, "success");
        navigate(getDashboardRoute(res.user.role));
      }
    } catch (err: any) {
      setError(err.response?.data?.message || err.response?.data?.detail || "Authentication failed.");
    } finally {
      setLoading(false);
    }
  };

  const fillDemo = (demoEmail: string) => {
    setEmail(demoEmail);
    setPassword("ExamSphere@2026");
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-slate-50 px-4 py-12 dark:bg-slate-950">
      <div className="w-full max-w-md space-y-6">
        <div className="text-center">
          <Link to="/" className="inline-flex items-center gap-2.5 text-2xl font-extrabold text-blue-950 dark:text-white">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-blue-900 text-white">
              <GraduationCap className="h-6 w-6" />
            </div>
            ExamSphere
          </Link>
          <p className="mt-2 text-sm text-slate-500">Sign in to your institutional examination portal</p>
        </div>

        <Card className="p-6">
          <form onSubmit={handleSubmit} className="space-y-4">
            {error && (
              <div className="rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-sm text-rose-700 dark:border-rose-900 dark:bg-rose-950/60 dark:text-rose-300">
                {error}
              </div>
            )}

            <div className="relative">
              <Input
                label="Email Address"
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="name@institution.edu"
              />
            </div>

            <Input
              label="Password"
              type="password"
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Enter password"
            />

            {needs2fa && (
              <Input
                label="Two-Factor Code (TOTP)"
                value={totpCode}
                onChange={(e) => setTotpCode(e.target.value)}
                placeholder="6-digit code"
              />
            )}

            <div className="flex items-center justify-between text-xs">
              <Link to="/forgot-password" className="font-medium text-indigo-600 hover:underline">
                Forgot password?
              </Link>
              <Link to="/verify-ticket" className="text-slate-500 hover:text-slate-700">
                Public ticket check
              </Link>
            </div>

            <Button type="submit" loading={loading} className="w-full" size="lg">
              <Lock className="h-4 w-4" /> Sign In
            </Button>
          </form>
        </Card>

        {import.meta.env.DEV && (
          <Card className="p-4 border-indigo-100 bg-indigo-50/40 dark:bg-slate-900">
            <div className="flex items-center gap-2 text-xs font-semibold text-indigo-800 dark:text-indigo-300 mb-2">
              <Shield className="h-4 w-4" /> Development Demo Accounts (Password: ExamSphere@2026)
            </div>
            <div className="grid grid-cols-2 gap-1.5 text-xs">
              {[
                { label: "Super Admin", email: "superadmin@examsphere.local" },
                { label: "Exam Admin", email: "admin@examsphere.local" },
                { label: "HOD (CSE)", email: "hod.cse@examsphere.local" },
                { label: "Invigilator", email: "invigilator@examsphere.local" },
                { label: "Student", email: "student@examsphere.local" },
              ].map((acc) => (
                <button
                  key={acc.email}
                  type="button"
                  onClick={() => fillDemo(acc.email)}
                  className="rounded-lg border border-indigo-200 bg-white px-2.5 py-1.5 text-left font-medium text-slate-700 hover:bg-indigo-50 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200"
                >
                  {acc.label}
                </button>
              ))}
            </div>
          </Card>
        )}
      </div>
    </div>
  );
}
