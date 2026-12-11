import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { CheckCircle2, ShieldAlert } from "lucide-react";
import { api } from "@/services/api";
import { useToast } from "@/contexts/ToastContext";
import { Badge, Button, Card, Input, Select } from "@/components/ui";
import { DataTable } from "@/components/ui/DataTable";

export function EmergencyPage() {
  const { toast } = useToast();
  const qc = useQueryClient();
  const [sessionId, setSessionId] = useState("");
  const [hallId, setHallId] = useState("");
  const [reason, setReason] = useState("");
  const [autoApprove, setAutoApprove] = useState(false);

  const { data: sessionsData } = useQuery({
    queryKey: ["exam-sessions"],
    queryFn: async () => (await api.get("/exam-sessions/?page_size=50")).data,
  });
  const { data: hallsData } = useQuery({
    queryKey: ["halls"],
    queryFn: async () => (await api.get("/halls/?page_size=100")).data,
  });
  const { data: versionsData, isLoading } = useQuery({
    queryKey: ["allocation-versions"],
    queryFn: async () => (await api.get("/seating/versions/?page_size=50")).data,
  });

  const sessions = sessionsData?.results || [];
  const halls = hallsData?.results || [];
  const activeSession = sessionId || sessions[0]?.id || "";
  const activeHall = hallId || halls[0]?.id || "";

  const runEmergency = useMutation({
    mutationFn: () =>
      api.post("/optimization/emergency-reallocate/", {
        exam_session_id: activeSession,
        unavailable_hall_id: activeHall,
        reason,
        auto_approve: autoApprove,
      }),
    onSuccess: (res) => {
      qc.invalidateQueries({ queryKey: ["allocation-versions"] });
      qc.invalidateQueries({ queryKey: ["seating-allocations"] });
      toast(
        `Emergency v${res.data.version_number} created: ${res.data.affected_students} relocated, ${res.data.preserved_students} unaffected preserved`,
        "success"
      );
      setReason("");
    },
    onError: (e: any) => toast(e.response?.data?.error || e.response?.data?.detail || "Emergency reallocation failed", "error"),
  });

  const approveVersion = useMutation({
    mutationFn: (id: string) => api.post(`/seating/versions/${id}/approve-publish/`),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["allocation-versions"] });
      qc.invalidateQueries({ queryKey: ["seating-allocations"] });
      toast("Emergency allocation version approved & published", "success");
    },
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold flex items-center gap-2 text-rose-700 dark:text-rose-400">
          <ShieldAlert className="h-6 w-6" /> Emergency Hall Reallocation
        </h1>
        <p className="text-sm text-slate-500">
          Relocates only students from an unavailable/damaged hall while preserving all unaffected seating assignments and version history.
        </p>
      </div>

      <Card className="p-5 space-y-4 border-rose-200 dark:border-rose-900">
        <div className="grid gap-4 md:grid-cols-3">
          <Select
            label="Exam Session"
            value={activeSession}
            onChange={(e) => setSessionId(e.target.value)}
            options={sessions.map((s: any) => ({ value: s.id, label: `${s.session_code} (${s.exam_date})` }))}
          />
          <Select
            label="Unavailable / Affected Hall"
            value={activeHall}
            onChange={(e) => setHallId(e.target.value)}
            options={halls.map((h: any) => ({ value: h.id, label: `${h.hall_id} - ${h.name}` }))}
          />
          <Input
            label="Emergency Reason"
            value={reason}
            onChange={(e) => setReason(e.target.value)}
            placeholder="e.g., Electrical outage in Block A"
          />
        </div>
        <div className="flex flex-wrap items-center justify-between gap-3">
          <label className="flex items-center gap-2 text-xs">
            <input type="checkbox" checked={autoApprove} onChange={(e) => setAutoApprove(e.target.checked)} />
            Approve & publish immediately (otherwise creates pending draft version for review)
          </label>
          <Button
            variant="danger"
            disabled={!activeSession || !activeHall || !reason.trim()}
            loading={runEmergency.isPending}
            onClick={() => runEmergency.mutate()}
          >
            Execute Emergency Reallocation
          </Button>
        </div>
      </Card>

      <Card className="p-5">
        <h2 className="text-base font-bold mb-4">Allocation Versions & Emergency History</h2>
        <DataTable
          loading={isLoading}
          data={versionsData?.results || []}
          columns={[
            { key: "sess", header: "Session", render: (r: any) => <span className="font-mono font-bold">{r.session_code}</span> },
            { key: "ver", header: "Version", render: (r: any) => `v${r.version_number} · ${r.label}` },
            { key: "emerg", header: "Type", render: (r: any) => r.is_emergency_version ? <Badge tone="danger">Emergency</Badge> : <Badge tone="blue">Standard</Badge> },
            { key: "reason", header: "Reason", render: (r: any) => r.emergency_reason || "-" },
            { key: "pub", header: "State", render: (r: any) => <Badge tone={r.is_active ? "success" : "neutral"}>{r.is_active ? (r.is_published ? "Active & Published" : "Active Draft") : "Archived"}</Badge> },
            {
              key: "act",
              header: "Approval",
              render: (r: any) =>
                !r.is_published ? (
                  <Button size="sm" onClick={() => approveVersion.mutate(r.id)}>
                    <CheckCircle2 className="h-3.5 w-3.5" /> Approve & Publish
                  </Button>
                ) : (
                  <span className="text-xs text-emerald-600 font-semibold">Published</span>
                ),
            },
          ]}
        />
      </Card>
    </div>
  );
}
