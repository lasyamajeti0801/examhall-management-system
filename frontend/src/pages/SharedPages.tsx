import React, { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Bell, CheckCheck, KeyRound, ShieldCheck } from "lucide-react";
import { api } from "@/services/api";
import { useAuth } from "@/contexts/AuthContext";
import { useToast } from "@/contexts/ToastContext";
import { Badge, Button, Card, Input } from "@/components/ui";

export function NotificationsPage() {
  const qc = useQueryClient();
  const { data } = useQuery({
    queryKey: ["notifications"],
    queryFn: async () => (await api.get("/notifications/?page_size=50")).data,
  });

  const markRead = useMutation({
    mutationFn: (id: string) => api.post(`/notifications/${id}/mark-read/`),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["notifications"] }),
  });

  const markAll = useMutation({
    mutationFn: () => api.post("/notifications/mark-all-read/"),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["notifications"] }),
  });

  const items = data?.results || [];

  return (
    <div className="space-y-6 max-w-3xl">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold flex items-center gap-2"><Bell className="h-6 w-6 text-indigo-600" /> Notification Center</h1>
        <Button variant="outline" size="sm" onClick={() => markAll.mutate()}>
          <CheckCheck className="h-4 w-4" /> Mark All Read
        </Button>
      </div>
      <div className="space-y-3">
        {items.length === 0 && <Card className="p-6 text-sm text-slate-500">You are all caught up.</Card>}
        {items.map((n: any) => (
          <Card key={n.id} className={`p-4 flex items-start justify-between gap-4 ${!n.is_read ? "border-indigo-300 bg-indigo-50/30 dark:bg-indigo-950/20" : ""}`}>
            <div>
              <div className="flex items-center gap-2">
                <Badge tone={n.category === "EMERGENCY" ? "danger" : "indigo"}>{n.category}</Badge>
                <span className="text-xs text-slate-400">{new Date(n.created_at).toLocaleString()}</span>
              </div>
              <h3 className="mt-1 font-bold text-sm">{n.title}</h3>
              <p className="text-xs text-slate-600 dark:text-slate-300 mt-0.5">{n.message}</p>
            </div>
            {!n.is_read && (
              <Button size="sm" variant="ghost" onClick={() => markRead.mutate(n.id)}>Mark read</Button>
            )}
          </Card>
        ))}
      </div>
    </div>
  );
}

export function ProfilePage() {
  const { user, refreshUser } = useAuth();
  const { toast } = useToast();
  const [oldPassword, setOldPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [secret, setSecret] = useState("");
  const [totpCode, setTotpCode] = useState("");

  const changePwd = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.post("/auth/change-password/", { old_password: oldPassword, new_password: newPassword });
      setOldPassword("");
      setNewPassword("");
      toast("Password changed successfully", "success");
    } catch (err: any) {
      toast(err.response?.data?.detail || "Password change failed", "error");
    }
  };

  const setup2fa = async () => {
    const { data } = await api.post("/auth/2fa/setup/");
    setSecret(data.secret);
  };

  const enable2fa = async () => {
    try {
      await api.post("/auth/2fa/enable/", { code: totpCode });
      await refreshUser();
      setSecret("");
      setTotpCode("");
      toast("2FA enabled successfully", "success");
    } catch {
      toast("Invalid 2FA code", "error");
    }
  };

  const disable2fa = async () => {
    await api.post("/auth/2fa/disable/");
    await refreshUser();
    toast("2FA disabled", "info");
  };

  return (
    <div className="space-y-6 max-w-2xl">
      <h1 className="text-2xl font-bold">Profile & Account Security</h1>
      <Card className="p-6 space-y-2 text-sm">
        <p><strong>Name:</strong> {user?.full_name}</p>
        <p><strong>Email:</strong> {user?.email}</p>
        <p><strong>Role:</strong> <Badge tone="indigo">{user?.role}</Badge></p>
        {user?.institution_name && <p><strong>Institution:</strong> {user.institution_name}</p>}
      </Card>

      <Card className="p-6">
        <h2 className="font-bold text-base mb-4 flex items-center gap-2"><KeyRound className="h-4 w-4 text-indigo-600" /> Change Password</h2>
        <form onSubmit={changePwd} className="space-y-3">
          <Input label="Current Password" type="password" required value={oldPassword} onChange={(e) => setOldPassword(e.target.value)} />
          <Input label="New Password" type="password" required value={newPassword} onChange={(e) => setNewPassword(e.target.value)} />
          <Button type="submit">Update Password</Button>
        </form>
      </Card>

      <Card className="p-6 space-y-3">
        <h2 className="font-bold text-base flex items-center gap-2"><ShieldCheck className="h-4 w-4 text-emerald-600" /> Two-Factor Authentication (TOTP)</h2>
        {user?.is_2fa_enabled ? (
          <div className="flex items-center justify-between">
            <Badge tone="success">2FA Enabled</Badge>
            <Button variant="danger" size="sm" onClick={disable2fa}>Disable 2FA</Button>
          </div>
        ) : (
          <div className="space-y-3">
            {!secret ? (
              <Button variant="secondary" onClick={setup2fa}>Configure 2FA Authenticator</Button>
            ) : (
              <div className="space-y-3 text-sm">
                <p className="text-xs text-slate-500">Add this secret key to Google Authenticator / Authy: <code className="font-mono font-bold text-slate-900 dark:text-white">{secret}</code></p>
                <Input label="Verify 6-digit Code" value={totpCode} onChange={(e) => setTotpCode(e.target.value)} />
                <Button onClick={enable2fa}>Verify & Enable 2FA</Button>
              </div>
            )}
          </div>
        )}
      </Card>
    </div>
  );
}
