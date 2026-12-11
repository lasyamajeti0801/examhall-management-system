import React, { useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { api } from "@/services/api";
import { useToast } from "@/contexts/ToastContext";
import { Button, Card, Input } from "@/components/ui";

export function ResetPasswordPage() {
  const [params] = useSearchParams();
  const navigate = useNavigate();
  const { toast } = useToast();
  const [email, setEmail] = useState(params.get("email") || "");
  const [token, setToken] = useState(params.get("token") || "");
  const [newPassword, setNewPassword] = useState("");
  const [loading, setLoading] = useState(false);

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    try {
      await api.post("/auth/reset-password/", { email, token, new_password: newPassword });
      toast("Password reset successfully. Please sign in.", "success");
      navigate("/login");
    } catch (err: any) {
      toast(err.response?.data?.detail || "Reset failed", "error");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-slate-50 px-4 dark:bg-slate-950">
      <Card className="w-full max-w-md p-6 space-y-4">
        <h2 className="text-xl font-bold">Set New Password</h2>
        <form onSubmit={submit} className="space-y-4">
          <Input label="Email" type="email" required value={email} onChange={(e) => setEmail(e.target.value)} />
          <Input label="Reset Token" required value={token} onChange={(e) => setToken(e.target.value)} />
          <Input label="New Password" type="password" required value={newPassword} onChange={(e) => setNewPassword(e.target.value)} />
          <Button type="submit" loading={loading} className="w-full">Reset Password</Button>
        </form>
        <Link to="/login" className="block text-center text-xs text-indigo-600 hover:underline">Back to Login</Link>
      </Card>
    </div>
  );
}
