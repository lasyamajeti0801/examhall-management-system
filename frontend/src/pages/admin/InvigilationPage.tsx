import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Download, RefreshCw, Sparkles } from "lucide-react";
import { api, downloadWithAuth } from "@/services/api";
import { useToast } from "@/contexts/ToastContext";
import { Badge, Button, Card, Modal, Select } from "@/components/ui";
import { DataTable } from "@/components/ui/DataTable";

export function InvigilationPage() {
  const { toast } = useToast();
  const qc = useQueryClient();
  const [sessionId, setSessionId] = useState("");
  const [subItem, setSubItem] = useState<any>(null);
  const [subFacId, setSubFacId] = useState("");

  const { data: sessionsData } = useQuery({
    queryKey: ["exam-sessions"],
    queryFn: async () => (await api.get("/exam-sessions/?page_size=50")).data,
  });
  const { data: facultyData } = useQuery({
    queryKey: ["faculty-all"],
    queryFn: async () => (await api.get("/faculty/?page_size=200")).data,
  });

  const sessions = sessionsData?.results || [];
  const activeSession = sessionId || sessions[0]?.id || "";
  const faculty = facultyData?.results || [];

  const { data: dutiesData, isLoading } = useQuery({
    queryKey: ["invigilation", activeSession],
    queryFn: async () =>
      (await api.get(`/invigilation/?exam_session=${activeSession}&page_size=100`)).data,
  });

  const autoAssign = useMutation({
    mutationFn: () => api.post("/invigilation/auto-assign/", { exam_session_id: activeSession, prefer_cross_dept: true }),
    onSuccess: (res) => {
      qc.invalidateQueries({ queryKey: ["invigilation"] });
      toast(`Assigned ${res.data.assigned_count} invigilators across ${res.data.halls_covered} halls`, "success");
    },
    onError: (e: any) => toast(e.response?.data?.error || "Assignment failed", "error"),
  });

  const substituteMut = useMutation({
    mutationFn: () => api.post(`/invigilation/${subItem.id}/substitute/`, { faculty_id: subFacId, reason: "Admin substitution" }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["invigilation"] });
      setSubItem(null);
      toast("Substitute invigilator assigned", "success");
    },
  });

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold">Intelligent Invigilator Assignment</h1>
          <p className="text-sm text-slate-500">CP-SAT duty assignment honoring leaves, overlaps, daily/weekly caps, and workload balance</p>
        </div>
        <div className="flex gap-2">
          <Button variant="outline" onClick={() => downloadWithAuth(`/invigilation/export-pdf/?exam_session=${activeSession}`, "invigilation_roster.pdf")}>
            <Download className="h-4 w-4" /> Duty Roster PDF
          </Button>
          <Button loading={autoAssign.isPending} disabled={!activeSession} onClick={() => autoAssign.mutate()}>
            <Sparkles className="h-4 w-4" /> Auto-Assign Invigilators
          </Button>
        </div>
      </div>

      <Card className="p-4">
        <div className="max-w-md">
          <Select
            label="Filter by Exam Session"
            value={activeSession}
            onChange={(e) => setSessionId(e.target.value)}
            options={sessions.map((s: any) => ({ value: s.id, label: `${s.session_code} (${s.exam_date})` }))}
          />
        </div>
      </Card>

      <Card className="p-5">
        <DataTable
          loading={isLoading}
          data={dutiesData?.results || []}
          columns={[
            { key: "hall", header: "Hall", render: (r: any) => <span className="font-mono font-bold">{r.hall_id_code}</span> },
            { key: "fac", header: "Faculty", render: (r: any) => `${r.faculty_name} (${r.faculty_code})` },
            { key: "dept", header: "Dept", render: (r: any) => <Badge tone="blue">{r.department_code}</Badge> },
            { key: "role", header: "Role", render: (r: any) => <Badge tone="indigo">{r.role}</Badge> },
            { key: "st", header: "Status", render: (r: any) => <Badge tone={r.status === "ACCEPTED" || r.status === "COMPLETED" ? "success" : r.status === "REPLACED" ? "neutral" : "warning"}>{r.status}</Badge> },
            {
              key: "act",
              header: "Substitute",
              render: (r: any) =>
                r.status !== "REPLACED" ? (
                  <Button
                    size="sm"
                    variant="outline"
                    onClick={() => {
                      setSubItem(r);
                      setSubFacId(faculty[0]?.id || "");
                    }}
                  >
                    <RefreshCw className="h-3.5 w-3.5" /> Replace
                  </Button>
                ) : (
                  "-"
                ),
            },
          ]}
        />
      </Card>

      <Modal open={Boolean(subItem)} onClose={() => setSubItem(null)} title="Assign Substitute Invigilator">
        {subItem && (
          <div className="space-y-4">
            <p className="text-sm text-slate-500">Replacing <strong>{subItem.faculty_name}</strong> in <strong>{subItem.hall_id_code}</strong>.</p>
            <Select
              label="Select Substitute Faculty"
              value={subFacId}
              onChange={(e) => setSubFacId(e.target.value)}
              options={faculty.map((f: any) => ({ value: f.id, label: `${f.full_name} (${f.department_code})` }))}
            />
            <div className="flex justify-end gap-2">
              <Button variant="outline" onClick={() => setSubItem(null)}>Cancel</Button>
              <Button loading={substituteMut.isPending} onClick={() => substituteMut.mutate()}>Confirm Substitute</Button>
            </div>
          </div>
        )}
      </Modal>
    </div>
  );
}
