import React, { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { BookOpen, Plus } from "lucide-react";
import { api } from "@/services/api";
import { useAuth } from "@/contexts/AuthContext";
import { useToast } from "@/contexts/ToastContext";
import { Badge, Button, Card, Input, Modal, Select } from "@/components/ui";
import { DataTable } from "@/components/ui/DataTable";

export function AcademicsPage() {
  const { user } = useAuth();
  const { toast } = useToast();
  const qc = useQueryClient();
  const [tab, setTab] = useState<"departments" | "subjects" | "years">("departments");
  const [deptOpen, setDeptOpen] = useState(false);
  const [subjOpen, setSubjOpen] = useState(false);
  const [deptForm, setDeptForm] = useState({ name: "", code: "", hod_name: "", hod_email: "" });
  const [subjForm, setSubjForm] = useState({ department: "", code: "", name: "", semester_number: "5", credits: "4", exam_duration_minutes: "180" });
  const [search, setSearch] = useState("");

  const { data: deptsData, isLoading: loadingDepts } = useQuery({
    queryKey: ["departments"],
    queryFn: async () => (await api.get("/departments/?page_size=100")).data,
  });
  const { data: subjsData, isLoading: loadingSubjs } = useQuery({
    queryKey: ["subjects", search],
    queryFn: async () => (await api.get(`/subjects/?page_size=100&search=${encodeURIComponent(search)}`)).data,
  });
  const { data: yearsData, isLoading: loadingYears } = useQuery({
    queryKey: ["academic-years"],
    queryFn: async () => (await api.get("/academics/academic-years/?page_size=50")).data,
  });
  const { data: instsData } = useQuery({
    queryKey: ["institutions-list"],
    queryFn: async () => (await api.get("/institutions/?page_size=50")).data,
  });
  const institutions = instsData?.results || [];
  const depts = deptsData?.results || [];
  const subjs = subjsData?.results || [];
  const years = yearsData?.results || [];

  const createDept = useMutation({
    mutationFn: (p: any) =>
      api.post("/departments/", { ...p, institution: user?.institution || institutions[0]?.id }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["departments"] });
      setDeptOpen(false);
      setDeptForm({ name: "", code: "", hod_name: "", hod_email: "" });
      toast("Department created", "success");
    },
    onError: (e: any) => toast(e.response?.data?.message || e.response?.data?.detail || "Failed to create department", "error"),
  });

  const createSubj = useMutation({
    mutationFn: (p: any) =>
      api.post("/subjects/", {
        ...p,
        institution: user?.institution || institutions[0]?.id,
        department: p.department || depts[0]?.id,
        semester_number: Number(p.semester_number),
        credits: Number(p.credits),
        exam_duration_minutes: Number(p.exam_duration_minutes),
      }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["subjects"] });
      setSubjOpen(false);
      setSubjForm({ department: depts[0]?.id || "", code: "", name: "", semester_number: "5", credits: "4", exam_duration_minutes: "180" });
      toast("Subject created", "success");
    },
    onError: (e: any) => toast(e.response?.data?.message || e.response?.data?.detail || "Failed to create subject", "error"),
  });

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold">Departments, Subjects & Academic Structure</h1>
          <p className="text-sm text-slate-500">Manage institutional departments, subject codes, and academic years</p>
        </div>
        <div className="flex gap-2">
          <Button onClick={() => setDeptOpen(true)}><Plus className="h-4 w-4" /> Add Department</Button>
          <Button
            variant="secondary"
            onClick={() => {
              setSubjForm((f) => ({ ...f, department: depts[0]?.id || "" }));
              setSubjOpen(true);
            }}
          >
            <BookOpen className="h-4 w-4" /> Add Subject
          </Button>
        </div>
      </div>

      <div className="flex gap-2 border-b border-slate-200 dark:border-slate-800 pb-2">
        {(["departments", "subjects", "years"] as const).map((t) => (
          <button
            key={t}
            onClick={() => setTab(t)}
            className={`rounded-lg px-4 py-2 text-sm font-semibold capitalize ${
              tab === t ? "bg-blue-900 text-white" : "text-slate-600 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-slate-800"
            }`}
          >
            {t === "years" ? "Academic Years" : t}
          </button>
        ))}
      </div>

      {tab === "departments" && (
        <Card className="p-5">
          <DataTable
            loading={loadingDepts}
            data={depts}
            columns={[
              { key: "code", header: "Code", render: (r: any) => <span className="font-mono font-bold">{r.code}</span> },
              { key: "name", header: "Department Name", render: (r: any) => r.name },
              { key: "hod", header: "HOD", render: (r: any) => r.hod_name || "-" },
              { key: "students", header: "Students", render: (r: any) => <Badge tone="blue">{r.students_count}</Badge> },
              { key: "faculty", header: "Faculty", render: (r: any) => <Badge tone="indigo">{r.faculty_count}</Badge> },
            ]}
          />
        </Card>
      )}

      {tab === "subjects" && (
        <Card className="p-5">
          <DataTable
            loading={loadingSubjs}
            data={subjs}
            search={search}
            onSearchChange={setSearch}
            searchPlaceholder="Search subject code or title..."
            columns={[
              { key: "code", header: "Code", render: (r: any) => <span className="font-mono font-bold">{r.code}</span> },
              { key: "name", header: "Subject Title", render: (r: any) => r.name },
              { key: "dept", header: "Department", render: (r: any) => <Badge tone="neutral">{r.department_code}</Badge> },
              { key: "sem", header: "Semester", render: (r: any) => `Sem ${r.semester_number}` },
              { key: "credits", header: "Credits", render: (r: any) => r.credits },
              { key: "dur", header: "Duration", render: (r: any) => `${r.exam_duration_minutes} min` },
            ]}
          />
        </Card>
      )}

      {tab === "years" && (
        <Card className="p-5">
          <DataTable
            loading={loadingYears}
            data={years}
            columns={[
              { key: "name", header: "Academic Year", render: (r: any) => <span className="font-bold">{r.name}</span> },
              { key: "start", header: "Start Date", render: (r: any) => r.start_date },
              { key: "end", header: "End Date", render: (r: any) => r.end_date },
              { key: "curr", header: "Current", render: (r: any) => <Badge tone={r.is_current ? "success" : "neutral"}>{r.is_current ? "Current" : "Archive"}</Badge> },
            ]}
          />
        </Card>
      )}

      <Modal open={deptOpen} onClose={() => setDeptOpen(false)} title="Create Department">
        <form onSubmit={(e) => { e.preventDefault(); createDept.mutate(deptForm); }} className="space-y-3">
          <Input label="Department Name" required value={deptForm.name} onChange={(e) => setDeptForm({ ...deptForm, name: e.target.value })} />
          <Input label="Department Code" required value={deptForm.code} onChange={(e) => setDeptForm({ ...deptForm, code: e.target.value })} />
          <Input label="HOD Name" value={deptForm.hod_name} onChange={(e) => setDeptForm({ ...deptForm, hod_name: e.target.value })} />
          <Input label="HOD Email" type="email" value={deptForm.hod_email} onChange={(e) => setDeptForm({ ...deptForm, hod_email: e.target.value })} />
          <div className="flex justify-end gap-2 pt-2">
            <Button type="button" variant="outline" onClick={() => setDeptOpen(false)}>Cancel</Button>
            <Button type="submit" loading={createDept.isPending}>Save Department</Button>
          </div>
        </form>
      </Modal>

      <Modal open={subjOpen} onClose={() => setSubjOpen(false)} title="Create Subject">
        <form onSubmit={(e) => { e.preventDefault(); createSubj.mutate(subjForm); }} className="space-y-3">
          <Select
            label="Department"
            value={subjForm.department}
            onChange={(e) => setSubjForm({ ...subjForm, department: e.target.value })}
            options={depts.map((d: any) => ({ value: d.id, label: `${d.code} - ${d.name}` }))}
          />
          <Input label="Subject Code" required value={subjForm.code} onChange={(e) => setSubjForm({ ...subjForm, code: e.target.value })} />
          <Input label="Subject Name" required value={subjForm.name} onChange={(e) => setSubjForm({ ...subjForm, name: e.target.value })} />
          <div className="grid grid-cols-3 gap-2">
            <Input label="Semester" type="number" value={subjForm.semester_number} onChange={(e) => setSubjForm({ ...subjForm, semester_number: e.target.value })} />
            <Input label="Credits" type="number" value={subjForm.credits} onChange={(e) => setSubjForm({ ...subjForm, credits: e.target.value })} />
            <Input label="Duration (min)" type="number" value={subjForm.exam_duration_minutes} onChange={(e) => setSubjForm({ ...subjForm, exam_duration_minutes: e.target.value })} />
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <Button type="button" variant="outline" onClick={() => setSubjOpen(false)}>Cancel</Button>
            <Button type="submit" loading={createSubj.isPending}>Save Subject</Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
