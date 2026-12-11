import React, { useState } from "react";
import { Link } from "react-router-dom";
import { api } from "@/services/api";
import { Button, Card, Input } from "@/components/ui";

export function ForgotPasswordPage() {
  const [email, setEmail] = useState("");
  const [msg, setMsg] = useState("");
  const [devToken, setDevToken] = useState("");
  const [loading, setLoading] = useState(false);

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    try {
      const { data } = await api.post("/auth/forgot-password/", { email });
      setMsg(data.detail);
      if (data.dev_reset_token) setDevToken(data.dev_reset_token);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-slate-50 px-4 dark:bg-slate-950">
      <Card className="w-full max-w-md p-6 space-y-4">
        <h2 className="text-xl font-bold">Reset Password</h2>
        <p className="text-sm text-slate-500">Enter your account email to generate a reset token.</p>
        <form onSubmit={submit} className="space-y-4">
          <Input label="Email" type="email" required value={email} onChange={(e) => setEmail(e.target.value)} />
          <Button type="submit" loading={loading} className="w-full">Send Reset Token</Button>
        </form>
        {msg && <div className="rounded-lg bg-emerald-50 p-3 text-sm text-emerald-800">{msg}</div>}
        {devToken && (
          <div className="rounded-lg bg-amber-50 p-3 text-xs text-amber-900">
            Dev Reset Token: <code className="font-mono font-bold">{devToken}</code> —{" "}
            <Link to={`/reset-password?email=${encodeURIComponent(email)}&token=${encodeURIComponent(devToken)}`} className="underline">
              Proceed to Reset
            </Link>
          </div>
        )}
        <Link to="/login" className="block text-center text-xs text-indigo-600 hover:underline">Back to Login</Link>
      </Card>
    </div>
  );
}
