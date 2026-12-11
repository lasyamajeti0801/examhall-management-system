import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Check, X } from "lucide-react";
import { api } from "@/services/api";
import { useToast } from "@/contexts/ToastContext";
import { Badge, Button, Card, Select } from "@/components/ui";
import { DataTable } from "@/components/ui/DataTable";

export function AttendanceAdminPage() {
  const { toast } = useToast();
  const qc = useQueryClient();
  const [sessionId, setSessionId] = useState("");
  const [page, setPage] = useState(1);

  const { data: sessionsData } = useQuery({
    queryKey: ["exam-sessions"],
    queryFn: async () => (await api.get("/exam-sessions/?page_size=50")).data,
  });
  const sessions = sessionsData?.results || [];

  const { data: statsData } = useQuery({
    queryKey: ["attendance-stats", sessionId],
    queryFn: async () => (await api.get(`/attendance/stats/?exam_session=${sessionId}`)).data,
  });

  const { data: attData, isLoading } = useQuery({
    queryKey: ["attendance-list", sessionId, page],
    queryFn: async () => (await api.get(`/attendance/?exam_session=${sessionId}&page=${page}`)).data,
  });

  const { data: corrData } = useQuery({
    queryKey: ["attendance-corrections"],
    queryFn: async () => (await api.get("/attendance/corrections/?page_size=30")).data,
  });

  const reviewCorrection = useMutation({
    mutationFn: ({ id, decision }: { id: string; decision: "APPROVED" | "REJECTED" }) =>
      api.post(`/attendance/corrections/${id}/review/`, { decision }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["attendance-corrections"] });
      qc.invalidateQueries({ queryKey: ["attendance-list"] });
      qc.invalidateQueries({ queryKey: ["attendance-stats"] });
      toast("Correction request reviewed", "success");
    },
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Live Attendance & Corrections</h1>
        <p className="text-sm text-slate-500">Real-time examination check-in monitoring and correction request approvals</p>
      </div>

      <div className="grid gap-4 sm:grid-cols-5">
        {[
          { label: "Total Marked", val: statsData?.total || 0, tone: "blue" },
          { label: "Present", val: statsData?.present || 0, tone: "success" },
          { label: "Absent", val: statsData?.absent || 0, tone: "danger" },
          { label: "Late", val: statsData?.late || 0, tone: "warning" },
          { label: "Malpractice", val: statsData?.malpractice || 0, tone: "danger" },
        ].map((s) => (
          <Card key={s.label} className="p-4">
            <p className="text-xs font-semibold uppercase text-slate-500">{s.label}</p>
            <p className="mt-1 text-2xl font-extrabold">{s.val}</p>
          </Card>
        ))}
      </div>

      <Card className="p-5">
        <DataTable
          loading={isLoading}
          data={attData?.results || []}
          totalCount={attData?.count || 0}
          page={page}
          onPageChange={setPage}
          toolbarExtra={
            <Select
              value={sessionId}
              onChange={(e) => { setSessionId(e.target.value); setPage(1); }}
              options={[{ value: "", label: "All Sessions" }, ...sessions.map((s: any) => ({ value: s.id, label: s.session_code }))]}
            />
          }
          columns={[
            { key: "sess", header: "Session", render: (r: any) => <span className="font-mono font-bold">{r.session_code}</span> },
            { key: "reg", header: "Reg No", render: (r: any) => r.registration_number },
            { key: "stu", header: "Student", render: (r: any) => r.student_name },
            { key: "hall", header: "Hall / Seat", render: (r: any) => `${r.hall_id_code || "-"} · ${r.seat_number || "-"}` },
            { key: "via", header: "Method", render: (r: any) => <Badge tone="indigo">{r.marked_via}</Badge> },
            { key: "st", header: "Status", render: (r: any) => <Badge tone={r.status === "PRESENT" ? "success" : r.status === "ABSENT" ? "danger" : "warning"}>{r.status}</Badge> },
          ]}
        />
      </Card>

      {(corrData?.results || []).length > 0 && (
        <Card className="p-5">
          <h3 className="text-base font-bold mb-3">Attendance Correction Requests</h3>
          <DataTable
            data={corrData.results}
            columns={[
              { key: "stu", header: "Student", render: (r: any) => `${r.student_name} (${r.registration_number})` },
              { key: "chg", header: "Change", render: (r: any) => `${r.current_status} → ${r.requested_status}` },
              { key: "reason", header: "Reason", render: (r: any) => r.reason },
              { key: "st", header: "Status", render: (r: any) => <Badge tone={r.status === "APPROVED" ? "success" : r.status === "REJECTED" ? "danger" : "warning"}>{r.status}</Badge> },
              {
                key: "act",
                header: "Review",
                render: (r: any) =>
                  r.status === "PENDING" ? (
                    <div className="flex gap-1">
                      <Button size="sm" onClick={() => reviewCorrection.mutate({ id: r.id, decision: "APPROVED" })}><Check className="h-3.5 w-3.5" /></Button>
                      <Button size="sm" variant="danger" onClick={() => reviewCorrection.mutate({ id: r.id, decision: "REJECTED" })}><X className="h-3.5 w-3.5" /></Button>
                    </div>
                  ) : (
                    "-"
                  ),
              },
            ]}
          />
        </Card>
      )}
    </div>
  );
}
