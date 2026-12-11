import React, { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Download, Plus, Upload } from "lucide-react";
import { api, downloadWithAuth } from "@/services/api";
import { useAuth } from "@/contexts/AuthContext";
import { useToast } from "@/contexts/ToastContext";
import { Badge, Button, Card, Input, Modal, Select } from "@/components/ui";
import { DataTable } from "@/components/ui/DataTable";

export function StudentsPage() {
  const { user } = useAuth();
  const { toast } = useToast();
  const qc = useQueryClient();
  const [search, setSearch] = useState("");
  const [deptFilter, setDeptFilter] = useState("");
  const [page, setPage] = useState(1);
  const [addOpen, setAddOpen] = useState(false);
  const [importOpen, setImportOpen] = useState(false);
  const [importResult, setImportResult] = useState<any>(null);
  const [file, setFile] = useState<File | null>(null);
  const [form, setForm] = useState({
    student_id: "", registration_number: "", roll_number: "", full_name: "",
    department: "", semester_number: "5", section_name: "A", email: "", phone: "",
    is_eligible: true, requires_accessible_seat: false,
  });

  const { data: deptsData } = useQuery({
    queryKey: ["departments"],
    queryFn: async () => (await api.get("/departments/?page_size=100")).data,
  });
  const { data: instsData } = useQuery({
    queryKey: ["institutions-list"],
    queryFn: async () => (await api.get("/institutions/?page_size=50")).data,
  });
  const depts = deptsData?.results || [];
  const institutions = instsData?.results || [];

  const { data: studentsData, isLoading } = useQuery({
    queryKey: ["students", page, search, deptFilter],
    queryFn: async () =>
      (await api.get(`/students/?page=${page}&search=${encodeURIComponent(search)}&department=${deptFilter}`)).data,
  });

  const createStudent = useMutation({
    mutationFn: (payload: any) =>
      api.post("/students/", {
        ...payload,
        institution: user?.institution || institutions[0]?.id,
        department: payload.department || depts[0]?.id,
        semester_number: Number(payload.semester_number),
      }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["students"] });
      setAddOpen(false);
      toast("Student added successfully", "success");
    },
    onError: (e: any) => toast(e.response?.data?.message || e.response?.data?.detail || "Failed to add student", "error"),
  });

  const uploadBulk = useMutation({
    mutationFn: async (f: File) => {
      const fd = new FormData();
      fd.append("file", f);
      return (await api.post("/students/bulk-import/", fd, { headers: { "Content-Type": "multipart/form-data" } })).data;
    },
    onSuccess: (res) => {
      setImportResult(res);
      qc.invalidateQueries({ queryKey: ["students"] });
      toast(`Imported ${res.created} students (${res.errors?.length || 0} row errors)`, res.errors?.length ? "info" : "success");
    },
    onError: (e: any) => toast(e.response?.data?.detail || "Import failed", "error"),
  });

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold">Student Management</h1>
          <p className="text-sm text-slate-500">Manage student records, eligibility, accessibility needs, and bulk CSV/Excel imports</p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Button variant="outline" onClick={() => downloadWithAuth("/students/import-template/", "students_template.xlsx")}>
            <Download className="h-4 w-4" /> Template
          </Button>
          <Button variant="outline" onClick={() => downloadWithAuth("/students/export/?format=xlsx", "students_export.xlsx")}>
            <Download className="h-4 w-4" /> Export Excel
          </Button>
          <Button variant="secondary" onClick={() => { setImportResult(null); setImportOpen(true); }}>
            <Upload className="h-4 w-4" /> Bulk Import
          </Button>
          <Button onClick={() => { setForm((f) => ({ ...f, department: depts[0]?.id || "" })); setAddOpen(true); }}>
            <Plus className="h-4 w-4" /> Add Student
          </Button>
        </div>
      </div>

      <Card className="p-5">
        <DataTable
          loading={isLoading}
          data={studentsData?.results || []}
          totalCount={studentsData?.count || 0}
          page={page}
          onPageChange={setPage}
          search={search}
          onSearchChange={(v) => { setSearch(v); setPage(1); }}
          searchPlaceholder="Search reg no, name, email..."
          toolbarExtra={
            <select
              value={deptFilter}
              onChange={(e) => { setDeptFilter(e.target.value); setPage(1); }}
              className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-900"
            >
              <option value="">All Departments</option>
              {depts.map((d: any) => (
                <option key={d.id} value={d.id}>{d.code} - {d.name}</option>
              ))}
            </select>
          }
          columns={[
            { key: "reg", header: "Reg No", render: (r: any) => <span className="font-mono font-semibold">{r.registration_number}</span> },
            { key: "name", header: "Full Name", render: (r: any) => r.full_name },
            { key: "dept", header: "Dept / Sem", render: (r: any) => `${r.department_code} · S${r.semester_number}-${r.section_name}` },
            { key: "email", header: "Email", render: (r: any) => <span className="text-xs">{r.email}</span> },
            { key: "elig", header: "Eligibility", render: (r: any) => <Badge tone={r.is_eligible ? "success" : "danger"}>{r.is_eligible ? "Eligible" : "Ineligible"}</Badge> },
            { key: "acc", header: "Accessibility", render: (r: any) => r.requires_accessible_seat ? <Badge tone="indigo">Accessible Seat</Badge> : <span className="text-xs text-slate-400">Standard</span> },
          ]}
        />
      </Card>

      <Modal open={addOpen} onClose={() => setAddOpen(false)} title="Add Student">
        <form onSubmit={(e) => { e.preventDefault(); createStudent.mutate(form); }} className="space-y-3">
          <div className="grid grid-cols-2 gap-3">
            <Input label="Student ID" required value={form.student_id} onChange={(e) => setForm({ ...form, student_id: e.target.value })} />
            <Input label="Registration No" required value={form.registration_number} onChange={(e) => setForm({ ...form, registration_number: e.target.value })} />
          </div>
          <Input label="Full Name" required value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} />
          <div className="grid grid-cols-2 gap-3">
            <Select
              label="Department"
              value={form.department}
              onChange={(e) => setForm({ ...form, department: e.target.value })}
              options={depts.map((d: any) => ({ value: d.id, label: `${d.code} - ${d.name}` }))}
            />
            <Input label="Semester" type="number" value={form.semester_number} onChange={(e) => setForm({ ...form, semester_number: e.target.value })} />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <Input label="Email" type="email" required value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} />
            <Input label="Section" value={form.section_name} onChange={(e) => setForm({ ...form, section_name: e.target.value })} />
          </div>
          <div className="flex gap-6 pt-1 text-sm">
            <label className="flex items-center gap-2">
              <input type="checkbox" checked={form.is_eligible} onChange={(e) => setForm({ ...form, is_eligible: e.target.checked })} />
              Exam Eligible
            </label>
            <label className="flex items-center gap-2">
              <input type="checkbox" checked={form.requires_accessible_seat} onChange={(e) => setForm({ ...form, requires_accessible_seat: e.target.checked })} />
              Requires Accessible Seat
            </label>
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <Button type="button" variant="outline" onClick={() => setAddOpen(false)}>Cancel</Button>
            <Button type="submit" loading={createStudent.isPending}>Create Student</Button>
          </div>
        </form>
      </Modal>

      <Modal open={importOpen} onClose={() => setImportOpen(false)} title="Bulk Import Students (CSV / XLSX)">
        <div className="space-y-4">
          <p className="text-sm text-slate-500">
            Upload a `.csv` or `.xlsx` file matching the import template. Duplicate registration numbers and invalid rows are reported with exact row numbers.
          </p>
          <input
            type="file"
            accept=".csv,.xlsx"
            onChange={(e) => setFile(e.target.files?.[0] || null)}
            className="block w-full text-sm file:mr-4 file:rounded-lg file:border-0 file:bg-indigo-50 file:px-4 file:py-2 file:font-semibold file:text-indigo-700"
          />
          <div className="flex justify-end gap-2">
            <Button variant="outline" onClick={() => setImportOpen(false)}>Close</Button>
            <Button disabled={!file} loading={uploadBulk.isPending} onClick={() => file && uploadBulk.mutate(file)}>
              Upload & Validate
            </Button>
          </div>

          {importResult && (
            <div className="rounded-xl border border-slate-200 p-3 text-xs space-y-2 dark:border-slate-700">
              <p className="font-bold text-emerald-700">Created: {importResult.created} / {importResult.total_rows} rows</p>
              {importResult.errors?.length > 0 && (
                <div className="max-h-40 overflow-y-auto space-y-1 text-rose-600">
                  {importResult.errors.map((err: any, i: number) => (
                    <p key={i}>Row {err.row}: {err.error}</p>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>
      </Modal>
    </div>
  );
}
