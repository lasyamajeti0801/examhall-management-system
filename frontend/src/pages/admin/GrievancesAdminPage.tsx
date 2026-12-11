import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api } from "@/services/api";
import { useToast } from "@/contexts/ToastContext";
import { Badge, Button, Card, Input, Modal, Select } from "@/components/ui";
import { DataTable } from "@/components/ui/DataTable";

export function GrievancesAdminPage() {
  const { toast } = useToast();
  const qc = useQueryClient();
  const [selected, setSelected] = useState<any>(null);
  const [statusVal, setStatusVal] = useState("RESOLVED");
  const [remarks, setRemarks] = useState("");

  const { data, isLoading } = useQuery({
    queryKey: ["grievances"],
    queryFn: async () => (await api.get("/grievances/?page_size=50")).data,
  });

  const resolveMut = useMutation({
    mutationFn: () => api.post(`/grievances/${selected.id}/resolve/`, { status: statusVal, resolution_remarks: remarks }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["grievances"] });
      setSelected(null);
      toast("Grievance updated & student notified", "success");
    },
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Student Grievance Resolution</h1>
        <p className="text-sm text-slate-500">Track and resolve hall ticket, seating, accessibility, and schedule conflict tickets</p>
      </div>

      <Card className="p-5">
        <DataTable
          loading={isLoading}
          data={data?.results || []}
          columns={[
            { key: "tid", header: "Ticket ID", render: (r: any) => <span className="font-mono font-bold">{r.ticket_id}</span> },
            { key: "stu", header: "Student", render: (r: any) => `${r.student_name} (${r.registration_number})` },
            { key: "cat", header: "Category", render: (r: any) => <Badge tone="indigo">{r.category}</Badge> },
            { key: "sub", header: "Subject", render: (r: any) => r.subject_title },
            { key: "prio", header: "Priority", render: (r: any) => <Badge tone={r.priority === "URGENT" || r.priority === "HIGH" ? "danger" : "neutral"}>{r.priority}</Badge> },
            { key: "st", header: "Status", render: (r: any) => <Badge tone={r.status === "RESOLVED" ? "success" : "warning"}>{r.status}</Badge> },
            {
              key: "act",
              header: "Action",
              render: (r: any) => (
                <Button size="sm" variant="outline" onClick={() => { setSelected(r); setStatusVal("RESOLVED"); setRemarks(r.resolution_remarks || ""); }}>
                  Resolve
                </Button>
              ),
            },
          ]}
        />
      </Card>

      <Modal open={Boolean(selected)} onClose={() => setSelected(null)} title={`Manage Grievance ${selected?.ticket_id || ""}`}>
        {selected && (
          <div className="space-y-4">
            <div className="rounded-lg bg-slate-50 p-3 text-sm dark:bg-slate-800">
              <p className="font-bold">{selected.subject_title}</p>
              <p className="mt-1 text-xs text-slate-500">{selected.description}</p>
            </div>
            <Select
              label="Status"
              value={statusVal}
              onChange={(e) => setStatusVal(e.target.value)}
              options={[
                { value: "IN_PROGRESS", label: "In Progress" },
                { value: "RESOLVED", label: "Resolved" },
                { value: "REJECTED", label: "Rejected" },
              ]}
            />
            <Input label="Resolution Remarks" value={remarks} onChange={(e) => setRemarks(e.target.value)} />
            <div className="flex justify-end gap-2">
              <Button variant="outline" onClick={() => setSelected(null)}>Cancel</Button>
              <Button loading={resolveMut.isPending} onClick={() => resolveMut.mutate()}>Submit</Button>
            </div>
          </div>
        )}
      </Modal>
    </div>
  );
}
