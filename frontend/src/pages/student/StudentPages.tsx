import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { BookOpen, Download, MapPin, Plus } from "lucide-react";
import { api, downloadWithAuth } from "@/services/api";
import { useToast } from "@/contexts/ToastContext";
import { Badge, Button, Card, Input, Modal, Select } from "@/components/ui";
import { DataTable } from "@/components/ui/DataTable";

export function StudentTimetablePage() {
  const { data, isLoading } = useQuery({
    queryKey: ["student-sessions"],
    queryFn: async () => (await api.get("/exam-sessions/?page_size=50")).data,
  });
  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold">My Examination Timetable</h1>
      <Card className="p-5">
        <DataTable
          loading={isLoading}
          data={data?.results || []}
          columns={[
            { key: "code", header: "Session", render: (r: any) => <span className="font-mono font-bold">{r.session_code}</span> },
            { key: "subj", header: "Subject", render: (r: any) => r.subject_name || r.title },
            { key: "date", header: "Date", render: (r: any) => r.exam_date },
            { key: "time", header: "Time", render: (r: any) => `${r.start_time.slice(0, 5)} - ${r.end_time.slice(0, 5)}` },
            { key: "dur", header: "Duration", render: (r: any) => `${r.duration_minutes} min` },
            { key: "st", header: "Status", render: (r: any) => <Badge tone="indigo">{r.status}</Badge> },
          ]}
        />
      </Card>
    </div>
  );
}

export function StudentHallTicketPage() {
  const { data, isLoading } = useQuery({
    queryKey: ["student-tickets"],
    queryFn: async () => (await api.get("/hall-tickets/?page_size=20")).data,
  });
  const tickets = data?.results || [];
  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold">Digital Hall Tickets</h1>
      {isLoading ? (
        <Card className="p-6">Loading hall tickets...</Card>
      ) : tickets.length === 0 ? (
        <Card className="p-6 text-sm text-slate-500">No hall tickets have been issued for your registrations yet.</Card>
      ) : (
        <div className="grid gap-6 md:grid-cols-2">
          {tickets.map((t: any) => (
            <Card key={t.id} className="p-6 space-y-4">
              <div className="flex items-start justify-between">
                <div>
                  <p className="text-xs font-semibold text-indigo-600">{t.institution_name}</p>
                  <h2 className="text-lg font-bold">{t.examination_name}</h2>
                  <p className="font-mono text-xs text-slate-500 mt-1">Ticket: {t.ticket_number}</p>
                </div>
                <Badge tone={t.status === "ACTIVE" ? "success" : "danger"}>{t.status}</Badge>
              </div>
              <div className="flex items-center gap-5 rounded-xl bg-slate-50 p-4 dark:bg-slate-800/60">
                <img src={t.qr_image_base64} alt="Signed Verification QR" className="h-28 w-28 rounded-lg border bg-white p-1" />
                <div className="text-sm space-y-1">
                  <p className="font-bold">{t.student_name}</p>
                  <p className="font-mono text-xs">{t.registration_number}</p>
                  <p className="text-xs text-slate-500">{t.department_code} · Semester {t.semester_number}</p>
                </div>
              </div>
              {t.status === "ACTIVE" && (
                <Button className="w-full" onClick={() => downloadWithAuth(`/hall-tickets/${t.id}/download-pdf/`, `${t.ticket_number}.pdf`)}>
                  <Download className="h-4 w-4" /> Download Official PDF Hall Ticket
                </Button>
              )}
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}

export function StudentSeatLocatorPage() {
  const { data, isLoading } = useQuery({
    queryKey: ["student-allocs"],
    queryFn: async () => (await api.get("/seating/?page_size=30")).data,
  });
  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold flex items-center gap-2"><MapPin className="h-6 w-6 text-indigo-600" /> Examination Seat Locator</h1>
      <Card className="p-5">
        <DataTable
          loading={isLoading}
          data={data?.results || []}
          columns={[
            { key: "subj", header: "Subject", render: (r: any) => <span className="font-bold">{r.subject_code || "Exam"}</span> },
            { key: "hall", header: "Hall", render: (r: any) => `${r.hall_id_code} (${r.hall_name})` },
            { key: "room", header: "Room", render: (r: any) => r.room_number },
            { key: "bench", header: "Bench", render: (r: any) => <Badge tone="blue">{r.bench_label}</Badge> },
            { key: "seat", header: "Seat Number", render: (r: any) => <Badge tone="indigo">{r.seat_number}</Badge> },
            { key: "type", header: "Seat Type", render: (r: any) => r.seat_type },
          ]}
        />
      </Card>
    </div>
  );
}

export function StudentInstructionsPage() {
  const { data } = useQuery({
    queryKey: ["examinations"],
    queryFn: async () => (await api.get("/examinations/?page_size=10")).data,
  });
  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold flex items-center gap-2"><BookOpen className="h-6 w-6 text-indigo-600" /> Examination Instructions</h1>
      {(data?.results || []).map((ex: any) => (
        <Card key={ex.id} className="p-6 space-y-2">
          <h2 className="font-bold text-lg">{ex.name} ({ex.code})</h2>
          <pre className="whitespace-pre-wrap font-sans text-sm text-slate-600 dark:text-slate-300 leading-relaxed">{ex.instructions}</pre>
        </Card>
      ))}
    </div>
  );
}

export function StudentGrievancesPage() {
  const { toast } = useToast();
  const qc = useQueryClient();
  const [open, setOpen] = useState(false);
  const [form, setForm] = useState({ category: "SEATING", subject_title: "", description: "", priority: "MEDIUM" });

  const { data, isLoading } = useQuery({
    queryKey: ["my-grievances"],
    queryFn: async () => (await api.get("/grievances/?page_size=50")).data,
  });

  const submitMut = useMutation({
    mutationFn: (p: any) => api.post("/grievances/", p),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["my-grievances"] });
      setOpen(false);
      setForm({ category: "SEATING", subject_title: "", description: "", priority: "MEDIUM" });
      toast("Grievance submitted for review", "success");
    },
    onError: (e: any) => toast(e.response?.data?.message || "Failed to submit", "error"),
  });

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold">My Examination Grievances</h1>
          <p className="text-sm text-slate-500">Report discrepancies in hall tickets, seating, accessibility, or schedules</p>
        </div>
        <Button onClick={() => setOpen(true)}><Plus className="h-4 w-4" /> Submit Grievance</Button>
      </div>

      <Card className="p-5">
        <DataTable
          loading={isLoading}
          data={data?.results || []}
          columns={[
            { key: "tid", header: "Ticket", render: (r: any) => <span className="font-mono font-bold">{r.ticket_id}</span> },
            { key: "cat", header: "Category", render: (r: any) => <Badge tone="indigo">{r.category}</Badge> },
            { key: "title", header: "Subject", render: (r: any) => r.subject_title },
            { key: "st", header: "Status", render: (r: any) => <Badge tone={r.status === "RESOLVED" ? "success" : "warning"}>{r.status}</Badge> },
            { key: "rem", header: "Resolution Remarks", render: (r: any) => r.resolution_remarks || "-" },
          ]}
        />
      </Card>

      <Modal open={open} onClose={() => setOpen(false)} title="Submit Examination Grievance">
        <form onSubmit={(e) => { e.preventDefault(); submitMut.mutate(form); }} className="space-y-3">
          <Select
            label="Category"
            value={form.category}
            onChange={(e) => setForm({ ...form, category: e.target.value })}
            options={[
              { value: "HALL_TICKET", label: "Incorrect Hall Ticket Details" },
              { value: "MISSING_SUBJECT", label: "Missing Examination Subject" },
              { value: "SEATING", label: "Incorrect Seating Allocation" },
              { value: "ACCESSIBILITY", label: "Accessibility Requirement" },
              { value: "SCHEDULE_CONFLICT", label: "Schedule Conflict" },
              { value: "ATTENDANCE", label: "Attendance Discrepancy" },
            ]}
          />
          <Select
            label="Priority"
            value={form.priority}
            onChange={(e) => setForm({ ...form, priority: e.target.value })}
            options={[
              { value: "LOW", label: "Low" },
              { value: "MEDIUM", label: "Medium" },
              { value: "HIGH", label: "High" },
              { value: "URGENT", label: "Urgent" },
            ]}
          />
          <Input label="Summary Title" required value={form.subject_title} onChange={(e) => setForm({ ...form, subject_title: e.target.value })} />
          <div>
            <label className="block text-xs font-semibold uppercase tracking-wide text-slate-600 mb-1">Description</label>
            <textarea
              required
              rows={4}
              value={form.description}
              onChange={(e) => setForm({ ...form, description: e.target.value })}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-950"
            />
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <Button type="button" variant="outline" onClick={() => setOpen(false)}>Cancel</Button>
            <Button type="submit" loading={submitMut.isPending}>Submit Ticket</Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
