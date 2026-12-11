import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api } from "@/services/api";
import { useToast } from "@/contexts/ToastContext";
import { Badge, Button, Card, Input, Modal, Select } from "@/components/ui";
import { DataTable } from "@/components/ui/DataTable";

export function IncidentsPage() {
  const { toast } = useToast();
  const qc = useQueryClient();
  const [selected, setSelected] = useState<any>(null);
  const [newStatus, setNewStatus] = useState("UNDER_REVIEW");
  const [remarks, setRemarks] = useState("");

  const { data, isLoading } = useQuery({
    queryKey: ["incidents"],
    queryFn: async () => (await api.get("/incidents/?page_size=50")).data,
  });

  const transition = useMutation({
    mutationFn: () => api.post(`/incidents/${selected.id}/transition/`, { status: newStatus, admin_remarks: remarks }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["incidents"] });
      setSelected(null);
      toast("Incident status updated", "success");
    },
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Malpractice & Incident Review</h1>
        <p className="text-sm text-slate-500">Human-reviewed disciplinary workflow: Reported → Under Review → Investigation → Resolved / Dismissed</p>
      </div>

      <Card className="p-5">
        <DataTable
          loading={isLoading}
          data={data?.results || []}
          columns={[
            { key: "sess", header: "Session", render: (r: any) => <span className="font-mono font-bold">{r.session_code}</span> },
            { key: "stu", header: "Student", render: (r: any) => `${r.student_name} (${r.registration_number})` },
            { key: "type", header: "Incident Type", render: (r: any) => r.incident_type },
            { key: "hall", header: "Hall", render: (r: any) => r.hall_id_code || "-" },
            { key: "rep", header: "Reported By", render: (r: any) => r.reported_by_name || "-" },
            { key: "st", header: "Status", render: (r: any) => <Badge tone={r.status === "RESOLVED" ? "success" : r.status === "DISMISSED" ? "neutral" : "warning"}>{r.status}</Badge> },
            {
              key: "act",
              header: "Review",
              render: (r: any) => (
                <Button
                  size="sm"
                  variant="outline"
                  onClick={() => {
                    setSelected(r);
                    setNewStatus(r.status);
                    setRemarks(r.admin_remarks || "");
                  }}
                >
                  Review
                </Button>
              ),
            },
          ]}
        />
      </Card>

      <Modal open={Boolean(selected)} onClose={() => setSelected(null)} title="Review Malpractice Incident">
        {selected && (
          <div className="space-y-4">
            <div className="rounded-lg bg-slate-50 p-3 text-sm dark:bg-slate-800 space-y-1">
              <p className="font-bold">{selected.student_name} ({selected.registration_number})</p>
              <p className="text-xs text-slate-500">{selected.incident_type} — {selected.description}</p>
            </div>
            <Select
              label="Review Status"
              value={newStatus}
              onChange={(e) => setNewStatus(e.target.value)}
              options={[
                { value: "REPORTED", label: "Reported" },
                { value: "UNDER_REVIEW", label: "Under Review" },
                { value: "INVESTIGATION", label: "Investigation" },
                { value: "RESOLVED", label: "Resolved" },
                { value: "DISMISSED", label: "Dismissed" },
              ]}
            />
            <Input label="Administrator Remarks" value={remarks} onChange={(e) => setRemarks(e.target.value)} />
            <div className="flex justify-end gap-2">
              <Button variant="outline" onClick={() => setSelected(null)}>Cancel</Button>
              <Button loading={transition.isPending} onClick={() => transition.mutate()}>Save Decision</Button>
            </div>
          </div>
        )}
      </Modal>
    </div>
  );
}
