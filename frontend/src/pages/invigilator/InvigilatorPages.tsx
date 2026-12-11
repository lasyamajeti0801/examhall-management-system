import React, { useEffect, useRef, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Html5QrcodeScanner } from "html5-qrcode";
import { AlertTriangle, Camera, CheckCircle2, ClipboardCheck, QrCode, ShieldAlert, XCircle } from "lucide-react";
import { api } from "@/services/api";
import { useAuth } from "@/contexts/AuthContext";
import { useToast } from "@/contexts/ToastContext";
import { Badge, Button, Card, Input, Select } from "@/components/ui";
import { DataTable } from "@/components/ui/DataTable";

export function InvigilatorDashboardPage() {
  const { user } = useAuth();
  const qc = useQueryClient();
  const { toast } = useToast();
  const { data: dutiesData } = useQuery({
    queryKey: ["my-duties"],
    queryFn: async () => (await api.get("/invigilation/?page_size=30")).data,
  });

  const acceptMut = useMutation({
    mutationFn: (id: string) => api.post(`/invigilation/${id}/accept/`),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["my-duties"] });
      toast("Duty accepted and acknowledged", "success");
    },
  });

  const duties = dutiesData?.results || [];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Invigilator Dashboard</h1>
        <p className="text-sm text-slate-500">Welcome, {user?.full_name}. Review your assigned halls, verify hall tickets, and manage attendance.</p>
      </div>

      <div className="grid gap-4 sm:grid-cols-3">
        <Card className="p-4">
          <p className="text-xs text-slate-500">Assigned Duties</p>
          <p className="text-2xl font-extrabold">{duties.length}</p>
        </Card>
        <Card className="p-4">
          <p className="text-xs text-slate-500">Accepted Duties</p>
          <p className="text-2xl font-extrabold text-emerald-600">{duties.filter((d: any) => d.status === "ACCEPTED" || d.status === "COMPLETED").length}</p>
        </Card>
        <Card className="p-4">
          <p className="text-xs text-slate-500">Pending Acknowledgement</p>
          <p className="text-2xl font-extrabold text-amber-600">{duties.filter((d: any) => d.status === "ASSIGNED").length}</p>
        </Card>
      </div>

      <Card className="p-5">
        <h2 className="text-base font-bold mb-4">My Duty Schedule</h2>
        <DataTable
          data={duties}
          columns={[
            { key: "date", header: "Date & Time", render: (r: any) => `${r.exam_date} · ${r.start_time?.slice(0, 5)}-${r.end_time?.slice(0, 5)}` },
            { key: "sess", header: "Session", render: (r: any) => <span className="font-mono font-bold">{r.session_code}</span> },
            { key: "hall", header: "Hall", render: (r: any) => `${r.hall_id_code} (${r.room_number})` },
            { key: "role", header: "Role", render: (r: any) => <Badge tone="indigo">{r.role}</Badge> },
            { key: "st", header: "Status", render: (r: any) => <Badge tone={r.status === "ACCEPTED" ? "success" : "warning"}>{r.status}</Badge> },
            {
              key: "act",
              header: "Acknowledge",
              render: (r: any) =>
                r.status === "ASSIGNED" ? (
                  <Button size="sm" onClick={() => acceptMut.mutate(r.id)}>Accept Duty</Button>
                ) : (
                  <span className="text-xs text-emerald-600 font-semibold">Confirmed</span>
                ),
            },
          ]}
        />
      </Card>
    </div>
  );
}

export function QRScannerPage() {
  const { toast } = useToast();
  const [sessionId, setSessionId] = useState("");
  const [hallId, setHallId] = useState("");
  const [regNo, setRegNo] = useState("");
  const [qrInput, setQrInput] = useState("");
  const [cameraActive, setCameraActive] = useState(false);
  const [scanResult, setScanResult] = useState<any>(null);
  const scannerRef = useRef<Html5QrcodeScanner | null>(null);

  const { data: sessionsData } = useQuery({
    queryKey: ["exam-sessions"],
    queryFn: async () => (await api.get("/exam-sessions/?page_size=50")).data,
  });
  const { data: hallsData } = useQuery({
    queryKey: ["halls"],
    queryFn: async () => (await api.get("/halls/?page_size=100")).data,
  });

  const sessions = sessionsData?.results || [];
  const halls = hallsData?.results || [];
  const activeSession = sessionId || sessions[0]?.id || "";
  const activeHall = hallId || halls[0]?.id || "";

  const verifyMut = useMutation({
    mutationFn: (payload: { qr_token?: string; registration_number?: string }) =>
      api.post("/verification/scan/", {
        ...payload,
        exam_session_id: activeSession,
        hall_id: activeHall,
        mark_attendance: true,
      }),
    onSuccess: (res) => {
      setScanResult(res.data);
      toast(res.data.message, res.data.valid ? "success" : "error");
    },
    onError: (e: any) => toast(e.response?.data?.detail || "Verification failed", "error"),
  });

  useEffect(() => {
    if (!cameraActive) return;
    const scanner = new Html5QrcodeScanner("qr-reader", { fps: 10, qrbox: 220 }, false);
    scanner.render(
      (decodedText) => {
        verifyMut.mutate({ qr_token: decodedText });
        scanner.clear().catch(() => {});
        setCameraActive(false);
      },
      () => {}
    );
    scannerRef.current = scanner;
    return () => {
      scanner.clear().catch(() => {});
    };
  }, [cameraActive]);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold flex items-center gap-2">
          <QrCode className="h-6 w-6 text-indigo-600" /> Hall Ticket QR Verification & Check-In
        </h1>
        <p className="text-sm text-slate-500">Scan signed student hall ticket QR codes or use manual registration-number fallback</p>
      </div>

      <Card className="p-5 space-y-4">
        <div className="grid gap-4 md:grid-cols-2">
          <Select label="Active Exam Session" value={activeSession} onChange={(e) => setSessionId(e.target.value)} options={sessions.map((s: any) => ({ value: s.id, label: `${s.session_code} (${s.exam_date})` }))} />
          <Select label="Assigned Hall" value={activeHall} onChange={(e) => setHallId(e.target.value)} options={halls.map((h: any) => ({ value: h.id, label: `${h.hall_id} - ${h.name}` }))} />
        </div>

        <div className="grid gap-6 lg:grid-cols-2 pt-2">
          <div className="space-y-3 rounded-xl border border-slate-200 p-4 dark:border-slate-800">
            <h3 className="font-bold text-sm flex items-center gap-2"><Camera className="h-4 w-4 text-indigo-600" /> Browser Camera Scanner</h3>
            {!cameraActive ? (
              <Button onClick={() => setCameraActive(true)} variant="secondary">Start Camera QR Scanner</Button>
            ) : (
              <div>
                <div id="qr-reader" className="w-full" />
                <Button variant="outline" size="sm" className="mt-2" onClick={() => setCameraActive(false)}>Stop Camera</Button>
              </div>
            )}
            <div className="pt-2 border-t dark:border-slate-800 space-y-2">
              <Input label="Or Paste QR Token String" value={qrInput} onChange={(e) => setQrInput(e.target.value)} placeholder="Signed QR payload..." />
              <Button size="sm" disabled={!qrInput.trim()} onClick={() => verifyMut.mutate({ qr_token: qrInput })}>Verify Token</Button>
            </div>
          </div>

          <div className="space-y-3 rounded-xl border border-slate-200 p-4 dark:border-slate-800">
            <h3 className="font-bold text-sm">Manual Registration Number Fallback</h3>
            <form
              onSubmit={(e) => {
                e.preventDefault();
                verifyMut.mutate({ registration_number: regNo });
              }}
              className="space-y-3"
            >
              <Input label="Student Registration Number" required value={regNo} onChange={(e) => setRegNo(e.target.value)} placeholder="e.g., REG20260001" />
              <Button type="submit" loading={verifyMut.isPending}>Verify & Mark Present</Button>
            </form>

            {scanResult && (
              <div className={`mt-4 rounded-xl border p-4 ${scanResult.valid ? "border-emerald-300 bg-emerald-50 text-emerald-900" : "border-rose-300 bg-rose-50 text-rose-900"}`}>
                <div className="flex items-center gap-2 font-bold">
                  {scanResult.valid ? <CheckCircle2 className="h-5 w-5 text-emerald-600" /> : <XCircle className="h-5 w-5 text-rose-600" />}
                  <span>{scanResult.status}: {scanResult.message}</span>
                </div>
                {scanResult.student && (
                  <div className="mt-2 text-xs space-y-0.5">
                    <p>Student: <strong>{scanResult.student.full_name}</strong> ({scanResult.student.registration_number})</p>
                    {scanResult.allocated_hall && (
                      <p>Allocated: <strong>{scanResult.allocated_hall}</strong> · Bench {scanResult.allocated_bench} · Seat {scanResult.allocated_seat}</p>
                    )}
                  </div>
                )}
              </div>
            )}
          </div>
        </div>
      </Card>
    </div>
  );
}

export function InvigilatorAttendancePage() {
  const { toast } = useToast();
  const qc = useQueryClient();
  const [sessionId, setSessionId] = useState("");
  const [hallId, setHallId] = useState("");

  const { data: sessionsData } = useQuery({ queryKey: ["exam-sessions"], queryFn: async () => (await api.get("/exam-sessions/?page_size=50")).data });
  const { data: hallsData } = useQuery({ queryKey: ["halls"], queryFn: async () => (await api.get("/halls/?page_size=50")).data });
  const activeSession = sessionId || sessionsData?.results?.[0]?.id || "";
  const activeHall = hallId || hallsData?.results?.[0]?.id || "";

  const { data: allocsData, isLoading } = useQuery({
    queryKey: ["hall-students", activeSession, activeHall],
    enabled: Boolean(activeSession && activeHall),
    queryFn: async () => (await api.get(`/seating/?exam_session=${activeSession}&hall=${activeHall}&page_size=200`)).data,
  });

  const markStatus = useMutation({
    mutationFn: ({ studentId, status }: { studentId: string; status: string }) =>
      api.post("/attendance/mark-bulk/", {
        exam_session_id: activeSession,
        hall_id: activeHall,
        records: [{ student_id: studentId, status }],
      }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["attendance-list"] });
      toast("Attendance saved", "success");
    },
  });

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold">Hall Student List & Manual Attendance</h1>
      <Card className="p-4 grid gap-4 md:grid-cols-2">
        <Select label="Session" value={activeSession} onChange={(e) => setSessionId(e.target.value)} options={(sessionsData?.results || []).map((s: any) => ({ value: s.id, label: s.session_code }))} />
        <Select label="Hall" value={activeHall} onChange={(e) => setHallId(e.target.value)} options={(hallsData?.results || []).map((h: any) => ({ value: h.id, label: `${h.hall_id} - ${h.name}` }))} />
      </Card>
      <Card className="p-5">
        <DataTable
          loading={isLoading}
          data={allocsData?.results || []}
          columns={[
            { key: "seat", header: "Seat", render: (r: any) => <span className="font-mono font-bold">{r.seat_number}</span> },
            { key: "reg", header: "Reg No", render: (r: any) => r.registration_number },
            { key: "name", header: "Student", render: (r: any) => r.student_name },
            { key: "dept", header: "Dept / Subj", render: (r: any) => `${r.department_code} · ${r.subject_code}` },
            {
              key: "mark",
              header: "Mark Attendance",
              render: (r: any) => (
                <div className="flex gap-1.5">
                  <Button size="sm" onClick={() => markStatus.mutate({ studentId: r.student, status: "PRESENT" })}>Present</Button>
                  <Button size="sm" variant="danger" onClick={() => markStatus.mutate({ studentId: r.student, status: "ABSENT" })}>Absent</Button>
                  <Button size="sm" variant="outline" onClick={() => markStatus.mutate({ studentId: r.student, status: "LATE" })}>Late</Button>
                </div>
              ),
            },
          ]}
        />
      </Card>
    </div>
  );
}

export function InvigilatorIncidentPage() {
  const { toast } = useToast();
  const [sessionId, setSessionId] = useState("");
  const [hallId, setHallId] = useState("");
  const [regNo, setRegNo] = useState("");
  const [incidentType, setIncidentType] = useState("Unauthorized Notes");
  const [desc, setDesc] = useState("");

  const { data: sessionsData } = useQuery({ queryKey: ["exam-sessions"], queryFn: async () => (await api.get("/exam-sessions/?page_size=50")).data });
  const { data: hallsData } = useQuery({ queryKey: ["halls"], queryFn: async () => (await api.get("/halls/?page_size=50")).data });

  const submitMut = useMutation({
    mutationFn: async () => {
      const stuRes = await api.get(`/students/?search=${encodeURIComponent(regNo)}`);
      const stu = stuRes.data?.results?.find((s: any) => s.registration_number === regNo.trim()) || stuRes.data?.results?.[0];
      if (!stu) throw new Error("Student not found");
      return api.post("/incidents/", {
        exam_session: sessionId || sessionsData?.results?.[0]?.id,
        hall: hallId || hallsData?.results?.[0]?.id,
        student: stu.id,
        incident_type: incidentType,
        description: desc,
      });
    },
    onSuccess: () => {
      setRegNo("");
      setDesc("");
      toast("Malpractice incident reported to Examination Administrator", "success");
    },
    onError: (e: any) => toast(e.message || "Failed to report incident", "error"),
  });

  return (
    <div className="space-y-6 max-w-2xl">
      <h1 className="text-2xl font-bold flex items-center gap-2"><AlertTriangle className="h-6 w-6 text-amber-600" /> Report Malpractice Incident</h1>
      <Card className="p-6">
        <form onSubmit={(e) => { e.preventDefault(); submitMut.mutate(); }} className="space-y-4">
          <Select label="Exam Session" value={sessionId || sessionsData?.results?.[0]?.id || ""} onChange={(e) => setSessionId(e.target.value)} options={(sessionsData?.results || []).map((s: any) => ({ value: s.id, label: s.session_code }))} />
          <Select label="Hall" value={hallId || hallsData?.results?.[0]?.id || ""} onChange={(e) => setHallId(e.target.value)} options={(hallsData?.results || []).map((h: any) => ({ value: h.id, label: h.hall_id }))} />
          <Input label="Student Registration Number" required value={regNo} onChange={(e) => setRegNo(e.target.value)} placeholder="REG20260001" />
          <Input label="Incident Type" required value={incidentType} onChange={(e) => setIncidentType(e.target.value)} />
          <div>
            <label className="block text-xs font-semibold uppercase text-slate-600 mb-1">Detailed Description</label>
            <textarea required rows={4} value={desc} onChange={(e) => setDesc(e.target.value)} className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-950" />
          </div>
          <Button type="submit" variant="danger" loading={submitMut.isPending}>Submit Incident Report</Button>
        </form>
      </Card>
    </div>
  );
}

export function InvigilatorCompletionPage() {
  const { toast } = useToast();
  const [form, setForm] = useState({
    exam_session: "", hall: "", total_expected: "40", total_present: "38",
    total_absent: "2", answer_scripts_collected: "38", incidents_count: "0",
    remarks: "", emergency_assistance_requested: false, emergency_notes: "",
  });
  const { data: sessionsData } = useQuery({ queryKey: ["exam-sessions"], queryFn: async () => (await api.get("/exam-sessions/?page_size=50")).data });
  const { data: hallsData } = useQuery({ queryKey: ["halls"], queryFn: async () => (await api.get("/halls/?page_size=50")).data });

  const submitMut = useMutation({
    mutationFn: () =>
      api.post("/incidents/completion-reports/", {
        ...form,
        exam_session: form.exam_session || sessionsData?.results?.[0]?.id,
        hall: form.hall || hallsData?.results?.[0]?.id,
        total_expected: Number(form.total_expected),
        total_present: Number(form.total_present),
        total_absent: Number(form.total_absent),
        answer_scripts_collected: Number(form.answer_scripts_collected),
        incidents_count: Number(form.incidents_count),
      }),
    onSuccess: () => toast("Examination completion report submitted", "success"),
    onError: (e: any) => toast(e.response?.data?.message || "Report already submitted or invalid", "error"),
  });

  return (
    <div className="space-y-6 max-w-2xl">
      <h1 className="text-2xl font-bold flex items-center gap-2"><ClipboardCheck className="h-6 w-6 text-emerald-600" /> Examination Completion & Emergency Request</h1>
      <Card className="p-6">
        <form onSubmit={(e) => { e.preventDefault(); submitMut.mutate(); }} className="space-y-4">
          <div className="grid grid-cols-2 gap-3">
            <Select label="Session" value={form.exam_session || sessionsData?.results?.[0]?.id || ""} onChange={(e) => setForm({ ...form, exam_session: e.target.value })} options={(sessionsData?.results || []).map((s: any) => ({ value: s.id, label: s.session_code }))} />
            <Select label="Hall" value={form.hall || hallsData?.results?.[0]?.id || ""} onChange={(e) => setForm({ ...form, hall: e.target.value })} options={(hallsData?.results || []).map((h: any) => ({ value: h.id, label: h.hall_id }))} />
          </div>
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
            <Input label="Expected" type="number" value={form.total_expected} onChange={(e) => setForm({ ...form, total_expected: e.target.value })} />
            <Input label="Present" type="number" value={form.total_present} onChange={(e) => setForm({ ...form, total_present: e.target.value })} />
            <Input label="Absent" type="number" value={form.total_absent} onChange={(e) => setForm({ ...form, total_absent: e.target.value })} />
            <Input label="Scripts" type="number" value={form.answer_scripts_collected} onChange={(e) => setForm({ ...form, answer_scripts_collected: e.target.value })} />
          </div>
          <Input label="Remarks" value={form.remarks} onChange={(e) => setForm({ ...form, remarks: e.target.value })} />
          <label className="flex items-center gap-2 text-sm font-semibold text-rose-700">
            <input type="checkbox" checked={form.emergency_assistance_requested} onChange={(e) => setForm({ ...form, emergency_assistance_requested: e.target.checked })} />
            <ShieldAlert className="h-4 w-4" /> Request Immediate Emergency Assistance
          </label>
          {form.emergency_assistance_requested && (
            <Input label="Emergency Details" required value={form.emergency_notes} onChange={(e) => setForm({ ...form, emergency_notes: e.target.value })} />
          )}
          <Button type="submit" loading={submitMut.isPending}>Submit Hall Completion Report</Button>
        </form>
      </Card>
    </div>
  );
}
