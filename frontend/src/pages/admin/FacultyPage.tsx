import React, { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Check, Plus, Upload, X } from "lucide-react";
import { api } from "@/services/api";
import { useAuth } from "@/contexts/AuthContext";
import { useToast } from "@/contexts/ToastContext";
import { Badge, Button, Card, Input, Modal, Select } from "@/components/ui";
import { DataTable } from "@/components/ui/DataTable";

export function FacultyPage() {
  const { user } = useAuth();
  const { toast } = useToast();
  const qc = useQueryClient();
  const [tab, setTab] = useState<"faculty" | "leaves">("faculty");
  const [search, setSearch] = useState("");
  const [page, setPage] = useState(1);
  const [addOpen, setAddOpen] = useState(false);
  const [importOpen, setImportOpen] = useState(false);
  const [file, setFile] = useState<File | null>(null);
  const [form, setForm] = useState({
    faculty_id: "", full_name: "", department: "", designation: "Assistant Professor",
    email: "", phone: "", max_daily_workload: "2", max_weekly_workload: "6",
  });

  const { data: deptsData } = useQuery({
    queryKey: ["departments"],
    queryFn: async () => (await api.get("/departments/?page_size=100")).data,
  });
  const { data: facultyData, isLoading } = useQuery({
    queryKey: ["faculty", page, search],
    queryFn: async () => (await api.get(`/faculty/?page=${page}&search=${encodeURIComponent(search)}`)).data,
  });
  const { data: leavesData, isLoading: loadingLeaves } = useQuery({
    queryKey: ["faculty-leaves"],
    queryFn: async () => (await api.get("/faculty/leaves/?page_size=50")).data,
  });
  const { data: instsData } = useQuery({
    queryKey: ["institutions-list"],
    queryFn: async () => (await api.get("/institutions/?page_size=50")).data,
  });
  const depts = deptsData?.results || [];
  const institutions = instsData?.results || [];

  const createFaculty = useMutation({
    mutationFn: (p: any) =>
      api.post("/faculty/", {
        ...p,
        institution: user?.institution || institutions[0]?.id,
        department: p.department || depts[0]?.id,
        max_daily_workload: Number(p.max_daily_workload),
        max_weekly_workload: Number(p.max_weekly_workload),
      }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["faculty"] });
      setAddOpen(false);
      toast("Faculty member added", "success");
    },
    onError: (e: any) => toast(e.response?.data?.message || e.response?.data?.detail || "Failed to add faculty", "error"),
  });

  const leaveAction = useMutation({
    mutationFn: ({ id, act }: { id: string; act: "approve" | "reject" }) =>
      api.post(`/faculty/leaves/${id}/${act}/`),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["faculty-leaves"] });
      toast("Leave status updated", "success");
    },
  });

  const uploadBulk = useMutation({
    mutationFn: async (f: File) => {
      const fd = new FormData();
      fd.append("file", f);
      return (await api.post("/faculty/bulk-import/", fd, { headers: { "Content-Type": "multipart/form-data" } })).data;
    },
    onSuccess: (res) => {
      qc.invalidateQueries({ queryKey: ["faculty"] });
      setImportOpen(false);
      toast(`Imported ${res.created} faculty (${res.errors?.length || 0} errors)`, "success");
    },
  });

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold">Faculty & Invigilator Pool</h1>
          <p className="text-sm text-slate-500">Manage faculty profiles, workload limits, availability, and leave requests</p>
        </div>
        <div className="flex gap-2">
          <Button variant="secondary" onClick={() => setImportOpen(true)}>
            <Upload className="h-4 w-4" /> Bulk Import
          </Button>
          <Button onClick={() => { setForm((f) => ({ ...f, department: depts[0]?.id || "" })); setAddOpen(true); }}>
            <Plus className="h-4 w-4" /> Add Faculty
          </Button>
        </div>
      </div>

      <div className="flex gap-2 border-b border-slate-200 dark:border-slate-800 pb-2">
        <button
          onClick={() => setTab("faculty")}
          className={`rounded-lg px-4 py-2 text-sm font-semibold ${tab === "faculty" ? "bg-blue-900 text-white" : "text-slate-600"}`}
        >
          Faculty Directory
        </button>
        <button
          onClick={() => setTab("leaves")}
          className={`rounded-lg px-4 py-2 text-sm font-semibold ${tab === "leaves" ? "bg-blue-900 text-white" : "text-slate-600"}`}
        >
          Leave Requests
        </button>
      </div>

      {tab === "faculty" ? (
        <Card className="p-5">
          <DataTable
            loading={isLoading}
            data={facultyData?.results || []}
            totalCount={facultyData?.count || 0}
            page={page}
            onPageChange={setPage}
            search={search}
            onSearchChange={(v) => { setSearch(v); setPage(1); }}
            searchPlaceholder="Search faculty ID, name, department..."
            columns={[
              { key: "id", header: "Faculty ID", render: (r: any) => <span className="font-mono font-semibold">{r.faculty_id}</span> },
              { key: "name", header: "Full Name", render: (r: any) => r.full_name },
              { key: "dept", header: "Department", render: (r: any) => <Badge tone="blue">{r.department_code}</Badge> },
              { key: "desig", header: "Designation", render: (r: any) => r.designation },
              { key: "duties", header: "Duties / Cap", render: (r: any) => `${r.assigned_duties_count} (max ${r.max_weekly_workload}/wk)` },
              { key: "avail", header: "Availability", render: (r: any) => <Badge tone={r.is_available ? "success" : "danger"}>{r.is_available ? "Available" : "Unavailable"}</Badge> },
            ]}
          />
        </Card>
      ) : (
        <Card className="p-5">
          <DataTable
            loading={loadingLeaves}
            data={leavesData?.results || []}
            columns={[
              { key: "fac", header: "Faculty", render: (r: any) => r.faculty_name },
              { key: "dates", header: "Dates", render: (r: any) => `${r.start_date} → ${r.end_date}` },
              { key: "reason", header: "Reason", render: (r: any) => r.reason },
              { key: "status", header: "Status", render: (r: any) => <Badge tone={r.status === "APPROVED" ? "success" : r.status === "REJECTED" ? "danger" : "warning"}>{r.status}</Badge> },
              {
                key: "act",
                header: "Actions",
                render: (r: any) =>
                  r.status === "PENDING" ? (
                    <div className="flex gap-1">
                      <Button size="sm" onClick={() => leaveAction.mutate({ id: r.id, act: "approve" })}><Check className="h-3 w-3" /></Button>
                      <Button size="sm" variant="danger" onClick={() => leaveAction.mutate({ id: r.id, act: "reject" })}><X className="h-3 w-3" /></Button>
                    </div>
                  ) : (
                    "-"
                  ),
              },
            ]}
          />
        </Card>
      )}

      <Modal open={addOpen} onClose={() => setAddOpen(false)} title="Add Faculty Member">
        <form onSubmit={(e) => { e.preventDefault(); createFaculty.mutate(form); }} className="space-y-3">
          <div className="grid grid-cols-2 gap-3">
            <Input label="Faculty ID" required value={form.faculty_id} onChange={(e) => setForm({ ...form, faculty_id: e.target.value })} />
            <Input label="Designation" value={form.designation} onChange={(e) => setForm({ ...form, designation: e.target.value })} />
          </div>
          <Input label="Full Name" required value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} />
          <Select
            label="Department"
            value={form.department}
            onChange={(e) => setForm({ ...form, department: e.target.value })}
            options={depts.map((d: any) => ({ value: d.id, label: `${d.code} - ${d.name}` }))}
          />
          <div className="grid grid-cols-2 gap-3">
            <Input label="Email" type="email" required value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} />
            <Input label="Phone" value={form.phone} onChange={(e) => setForm({ ...form, phone: e.target.value })} />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <Input label="Max Daily Duties" type="number" value={form.max_daily_workload} onChange={(e) => setForm({ ...form, max_daily_workload: e.target.value })} />
            <Input label="Max Weekly Duties" type="number" value={form.max_weekly_workload} onChange={(e) => setForm({ ...form, max_weekly_workload: e.target.value })} />
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <Button type="button" variant="outline" onClick={() => setAddOpen(false)}>Cancel</Button>
            <Button type="submit" loading={createFaculty.isPending}>Save Faculty</Button>
          </div>
        </form>
      </Modal>

      <Modal open={importOpen} onClose={() => setImportOpen(false)} title="Bulk Import Faculty">
        <div className="space-y-4">
          <p className="text-xs text-slate-500">CSV/XLSX columns: faculty_id, full_name, department_code, designation, email, phone, max_daily_workload, max_weekly_workload</p>
          <input type="file" accept=".csv,.xlsx" onChange={(e) => setFile(e.target.files?.[0] || null)} className="block w-full text-sm" />
          <div className="flex justify-end gap-2">
            <Button variant="outline" onClick={() => setImportOpen(false)}>Cancel</Button>
            <Button disabled={!file} loading={uploadBulk.isPending} onClick={() => file && uploadBulk.mutate(file)}>Upload</Button>
          </div>
        </div>
      </Modal>
    </div>
  );
}
