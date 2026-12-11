import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Plus, Power } from "lucide-react";
import { api } from "@/services/api";
import { useAuth } from "@/contexts/AuthContext";
import { useToast } from "@/contexts/ToastContext";
import { Badge, Button, Card, Input, Modal, Select } from "@/components/ui";
import { DataTable } from "@/components/ui/DataTable";

export function SettingsPage() {
  const { user } = useAuth();
  const { toast } = useToast();
  const qc = useQueryClient();
  const [userOpen, setUserOpen] = useState(false);
  const [form, setForm] = useState({ email: "", full_name: "", password: "", role: "EXAM_ADMIN" });

  const { data: usersData, isLoading } = useQuery({
    queryKey: ["users"],
    queryFn: async () => (await api.get("/users/?page_size=50")).data,
  });
  const { data: instsData } = useQuery({
    queryKey: ["institutions-list"],
    queryFn: async () => (await api.get("/institutions/?page_size=50")).data,
  });
  const institutions = instsData?.results || [];

  const createUser = useMutation({
    mutationFn: (p: any) => api.post("/users/", { ...p, institution: user?.institution || institutions[0]?.id }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["users"] });
      setUserOpen(false);
      toast("User created", "success");
    },
    onError: (e: any) => toast(e.response?.data?.message || e.response?.data?.detail || "Failed to create user", "error"),
  });

  const toggleActive = useMutation({
    mutationFn: (id: string) => api.post(`/users/${id}/toggle-active/`),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["users"] });
      toast("Account status updated", "info");
    },
  });

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold">User Access Control & System Settings</h1>
          <p className="text-sm text-slate-500">Manage institutional accounts, RBAC roles, and account activation</p>
        </div>
        <Button onClick={() => setUserOpen(true)}>
          <Plus className="h-4 w-4" /> Create User
        </Button>
      </div>

      <Card className="p-5">
        <DataTable
          loading={isLoading}
          data={usersData?.results || []}
          columns={[
            { key: "name", header: "Full Name", render: (r: any) => r.full_name },
            { key: "email", header: "Email", render: (r: any) => r.email },
            { key: "role", header: "Role", render: (r: any) => <Badge tone="indigo">{r.role}</Badge> },
            { key: "2fa", header: "2FA", render: (r: any) => <Badge tone={r.is_2fa_enabled ? "success" : "neutral"}>{r.is_2fa_enabled ? "Enabled" : "Off"}</Badge> },
            { key: "st", header: "Status", render: (r: any) => <Badge tone={r.is_active ? "success" : "danger"}>{r.is_active ? "Active" : "Disabled"}</Badge> },
            {
              key: "act",
              header: "Toggle",
              render: (r: any) =>
                r.id !== user?.id ? (
                  <Button size="sm" variant="outline" onClick={() => toggleActive.mutate(r.id)}>
                    <Power className="h-3.5 w-3.5" /> {r.is_active ? "Disable" : "Enable"}
                  </Button>
                ) : (
                  "-"
                ),
            },
          ]}
        />
      </Card>

      <Modal open={userOpen} onClose={() => setUserOpen(false)} title="Create User Account">
        <form onSubmit={(e) => { e.preventDefault(); createUser.mutate(form); }} className="space-y-3">
          <Input label="Full Name" required value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} />
          <Input label="Email" type="email" required value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} />
          <Input label="Password" type="password" required value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} />
          <Select
            label="Role"
            value={form.role}
            onChange={(e) => setForm({ ...form, role: e.target.value })}
            options={[
              { value: "EXAM_ADMIN", label: "Examination Administrator" },
              { value: "HOD", label: "Head of Department" },
              { value: "INVIGILATOR", label: "Invigilator" },
              { value: "STUDENT", label: "Student" },
            ]}
          />
          <div className="flex justify-end gap-2 pt-2">
            <Button type="button" variant="outline" onClick={() => setUserOpen(false)}>Cancel</Button>
            <Button type="submit" loading={createUser.isPending}>Create Account</Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
