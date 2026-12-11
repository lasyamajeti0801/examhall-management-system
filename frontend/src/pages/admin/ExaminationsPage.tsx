import React, { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Calendar, CheckCircle2, Cpu, Plus, Sparkles, UserPlus } from "lucide-react";
import { api } from "@/services/api";
import { useAuth } from "@/contexts/AuthContext";
import { useToast } from "@/contexts/ToastContext";
import { Badge, Button, Card, Input, Modal, Select } from "@/components/ui";
import { DataTable } from "@/components/ui/DataTable";

export function ExaminationsPage() {
  const { user } = useAuth();
  const { toast } = useToast();
  const qc = useQueryClient();
  const [examOpen, setExamOpen] = useState(false);
  const [ttOpen, setTtOpen] = useState(false);
  const [examForm, setExamForm] = useState({ name: "", code: "", exam_type: "", academic_year: "", start_date: "", end_date: "" });
  const [ttForm, setTtForm] = useState({ examination_id: "", start_date: "", end_date: "", required_invigilators: "2" });

  const { data: examsData } = useQuery({
    queryKey: ["examinations"],
    queryFn: async () => (await api.get("/examinations/?page_size=50")).data,
  });
  const { data: sessionsData, isLoading } = useQuery({
    queryKey: ["exam-sessions"],
    queryFn: async () => (await api.get("/exam-sessions/?page_size=100")).data,
  });
  const { data: typesData } = useQuery({
    queryKey: ["exam-types"],
    queryFn: async () => (await api.get("/examinations/types/?page_size=50")).data,
  });
  const { data: yearsData } = useQuery({
    queryKey: ["academic-years"],
    queryFn: async () => (await api.get("/academics/academic-years/?page_size=50")).data,
  });
  const { data: instsData } = useQuery({
    queryKey: ["institutions-list"],
    queryFn: async () => (await api.get("/institutions/?page_size=50")).data,
  });

  const exams = examsData?.results || [];
  const sessions = sessionsData?.results || [];
  const types = typesData?.results || [];
  const years = yearsData?.results || [];
  const institutions = instsData?.results || [];

  const createExam = useMutation({
    mutationFn: (p: any) =>
      api.post("/examinations/", {
        ...p,
        institution: p.institution || user?.institution || institutions[0]?.id,
        exam_type: p.exam_type || types[0]?.id,
        academic_year: p.academic_year || years[0]?.id,
      }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["examinations"] });
      qc.invalidateQueries({ queryKey: ["admin-dashboard"] });
      setExamOpen(false);
      toast("Examination created", "success");
    },
    onError: (e: any) => toast(e.response?.data?.message || e.response?.data?.detail || "Failed to create examination", "error"),
  });

  const publishExam = useMutation({
    mutationFn: (id: string) => api.post(`/examinations/${id}/publish/`),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["examinations"] });
      qc.invalidateQueries({ queryKey: ["exam-sessions"] });
      toast("Examination schedule published", "success");
    },
  });

  const generateTimetable = useMutation({
    mutationFn: (p: any) =>
      api.post("/scheduling/generate-timetable/", {
        examination_id: p.examination_id,
        start_date: p.start_date,
        end_date: p.end_date,
        required_invigilators: Number(p.required_invigilators),
      }),
    onSuccess: (res) => {
      qc.invalidateQueries({ queryKey: ["exam-sessions"] });
      setTtOpen(false);
      toast(`Conflict-free timetable generated: ${res.data.sessions_created} sessions across ${res.data.slots_used} slots`, "success");
    },
    onError: (e: any) => toast(e.response?.data?.error || "Timetable generation failed", "error"),
  });

  const autoRegister = useMutation({
    mutationFn: (sessionId: string) => api.post(`/exam-sessions/${sessionId}/auto-register-students/`),
    onSuccess: (res) => {
      qc.invalidateQueries({ queryKey: ["exam-sessions"] });
      toast(`Registered ${res.data.total_registered} eligible students`, "success");
    },
  });

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold">Examinations & Graph-Coloring Timetable</h1>
          <p className="text-sm text-slate-500">Create exam cycles, generate conflict-free schedules, and manage sessions</p>
        </div>
        <div className="flex gap-2">
          <Button
            variant="secondary"
            onClick={() => {
              const ex = exams[0];
              setTtForm({
                examination_id: ex?.id || "",
                start_date: ex?.start_date || "",
                end_date: ex?.end_date || "",
                required_invigilators: "2",
              });
              setTtOpen(true);
            }}
          >
            <Sparkles className="h-4 w-4" /> AI Timetable Generator
          </Button>
          <Button
            onClick={() => {
              setExamForm({
                name: "", code: "", exam_type: types[0]?.id || "", academic_year: years[0]?.id || "",
                start_date: new Date().toISOString().slice(0, 10), end_date: new Date().toISOString().slice(0, 10),
              });
              setExamOpen(true);
            }}
          >
            <Plus className="h-4 w-4" /> New Examination
          </Button>
        </div>
      </div>

      {/* Examinations Summary Cards */}
      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
        {exams.map((ex: any) => (
          <Card key={ex.id} className="p-4 flex flex-col justify-between gap-3">
            <div>
              <div className="flex items-center justify-between">
                <span className="font-mono text-xs font-bold text-indigo-600">{ex.code}</span>
                <Badge tone={ex.status === "PUBLISHED" ? "success" : "warning"}>{ex.status}</Badge>
              </div>
              <h3 className="mt-1 font-bold text-base">{ex.name}</h3>
              <p className="text-xs text-slate-500">{ex.exam_type_name} · {ex.start_date} to {ex.end_date}</p>
              <p className="mt-1 text-xs font-medium">{ex.sessions_count} scheduled sessions</p>
            </div>
            {ex.status !== "PUBLISHED" && (
              <Button size="sm" variant="outline" onClick={() => publishExam.mutate(ex.id)}>
                <CheckCircle2 className="h-3.5 w-3.5" /> Publish Examination
              </Button>
            )}
          </Card>
        ))}
      </div>

      {/* Exam Sessions Table */}
      <Card className="p-5">
        <h2 className="text-base font-bold mb-4 flex items-center gap-2">
          <Calendar className="h-4 w-4 text-indigo-600" /> Scheduled Exam Sessions
        </h2>
        <DataTable
          loading={isLoading}
          data={sessions}
          columns={[
            { key: "code", header: "Session Code", render: (r: any) => <span className="font-mono font-bold">{r.session_code}</span> },
            { key: "title", header: "Subject / Title", render: (r: any) => r.subject_name || r.title },
            { key: "date", header: "Date & Time", render: (r: any) => `${r.exam_date} · ${r.start_time.slice(0, 5)}-${r.end_time.slice(0, 5)}` },
            { key: "reg", header: "Registered", render: (r: any) => <Badge tone="blue">{r.registered_count}</Badge> },
            { key: "alloc", header: "Seated", render: (r: any) => <Badge tone="indigo">{r.allocated_count}</Badge> },
            { key: "st", header: "Status", render: (r: any) => <Badge tone={r.status === "ONGOING" || r.status === "PUBLISHED" ? "success" : "neutral"}>{r.status}</Badge> },
            {
              key: "act",
              header: "Actions",
              render: (r: any) => (
                <Button size="sm" variant="outline" onClick={() => autoRegister.mutate(r.id)}>
                  <UserPlus className="h-3.5 w-3.5" /> Sync Students
                </Button>
              ),
            },
          ]}
        />
      </Card>

      <Modal open={examOpen} onClose={() => setExamOpen(false)} title="Create Examination">
        <form onSubmit={(e) => { e.preventDefault(); createExam.mutate(examForm); }} className="space-y-3">
          <Input label="Examination Name" required value={examForm.name} onChange={(e) => setExamForm({ ...examForm, name: e.target.value })} />
          <Input label="Examination Code" required value={examForm.code} onChange={(e) => setExamForm({ ...examForm, code: e.target.value })} />
          <div className="grid grid-cols-2 gap-3">
            <Select label="Exam Type" value={examForm.exam_type} onChange={(e) => setExamForm({ ...examForm, exam_type: e.target.value })} options={types.map((t: any) => ({ value: t.id, label: t.name }))} />
            <Select label="Academic Year" value={examForm.academic_year} onChange={(e) => setExamForm({ ...examForm, academic_year: e.target.value })} options={years.map((y: any) => ({ value: y.id, label: y.name }))} />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <Input label="Start Date" type="date" required value={examForm.start_date} onChange={(e) => setExamForm({ ...examForm, start_date: e.target.value })} />
            <Input label="End Date" type="date" required value={examForm.end_date} onChange={(e) => setExamForm({ ...examForm, end_date: e.target.value })} />
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <Button type="button" variant="outline" onClick={() => setExamOpen(false)}>Cancel</Button>
            <Button type="submit" loading={createExam.isPending}>Create</Button>
          </div>
        </form>
      </Modal>

      <Modal open={ttOpen} onClose={() => setTtOpen(false)} title="AI Conflict-Free Timetable Generator (DSATUR Graph Coloring)">
        <form onSubmit={(e) => { e.preventDefault(); generateTimetable.mutate(ttForm); }} className="space-y-3">
          <p className="text-xs text-slate-500">
            Builds a subject-enrollment conflict graph and colors sessions into non-overlapping slots respecting total hall capacity and excluding Sundays.
          </p>
          <Select label="Examination" value={ttForm.examination_id} onChange={(e) => setTtForm({ ...ttForm, examination_id: e.target.value })} options={exams.map((e: any) => ({ value: e.id, label: `${e.code} - ${e.name}` }))} />
          <div className="grid grid-cols-2 gap-3">
            <Input label="Start Date" type="date" required value={ttForm.start_date} onChange={(e) => setTtForm({ ...ttForm, start_date: e.target.value })} />
            <Input label="End Date" type="date" required value={ttForm.end_date} onChange={(e) => setTtForm({ ...ttForm, end_date: e.target.value })} />
          </div>
          <Input label="Invigilators per Hall" type="number" value={ttForm.required_invigilators} onChange={(e) => setTtForm({ ...ttForm, required_invigilators: e.target.value })} />
          <div className="flex justify-end gap-2 pt-2">
            <Button type="button" variant="outline" onClick={() => setTtOpen(false)}>Cancel</Button>
            <Button type="submit" loading={generateTimetable.isPending}>
              <Cpu className="h-4 w-4" /> Generate Timetable
            </Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
