import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Ban, Download, Ticket } from "lucide-react";
import { api, downloadWithAuth } from "@/services/api";
import { useToast } from "@/contexts/ToastContext";
import { Badge, Button, Card, Select } from "@/components/ui";
import { DataTable } from "@/components/ui/DataTable";

export function HallTicketsPage() {
  const { toast } = useToast();
  const qc = useQueryClient();
  const [examId, setExamId] = useState("");
  const [search, setSearch] = useState("");
  const [page, setPage] = useState(1);

  const { data: examsData } = useQuery({
    queryKey: ["examinations"],
    queryFn: async () => (await api.get("/examinations/?page_size=50")).data,
  });
  const exams = examsData?.results || [];
  const activeExam = examId || exams[0]?.id || "";

  const { data: ticketsData, isLoading } = useQuery({
    queryKey: ["hall-tickets", activeExam, page, search],
    queryFn: async () =>
      (await api.get(`/hall-tickets/?examination=${activeExam}&page=${page}&search=${encodeURIComponent(search)}`)).data,
  });

  const generateBulk = useMutation({
    mutationFn: () => api.post("/hall-tickets/generate-bulk/", { examination_id: activeExam }),
    onSuccess: (res) => {
      qc.invalidateQueries({ queryKey: ["hall-tickets"] });
      toast(`Issued ${res.data.issued} new hall tickets (${res.data.total_eligible} eligible total)`, "success");
    },
  });

  const revokeTicket = useMutation({
    mutationFn: (id: string) => api.post(`/hall-tickets/${id}/revoke/`, { reason: "Revoked by Exam Admin" }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["hall-tickets"] });
      toast("Hall ticket revoked", "info");
    },
  });

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold">Digital Hall Ticket Management</h1>
          <p className="text-sm text-slate-500">Issue signed QR hall tickets for eligible students and download PDF packets</p>
        </div>
        <div className="flex gap-2">
          <Button variant="outline" disabled={!activeExam} onClick={() => downloadWithAuth(`/hall-tickets/bulk-pdf/?examination=${activeExam}`, "hall_tickets_bulk.pdf")}>
            <Download className="h-4 w-4" /> Bulk PDF
          </Button>
          <Button loading={generateBulk.isPending} disabled={!activeExam} onClick={() => generateBulk.mutate()}>
            <Ticket className="h-4 w-4" /> Generate Hall Tickets
          </Button>
        </div>
      </div>

      <Card className="p-5">
        <DataTable
          loading={isLoading}
          data={ticketsData?.results || []}
          totalCount={ticketsData?.count || 0}
          page={page}
          onPageChange={setPage}
          search={search}
          onSearchChange={(v) => { setSearch(v); setPage(1); }}
          searchPlaceholder="Search ticket no, reg no, student..."
          toolbarExtra={
            <Select
              value={activeExam}
              onChange={(e) => { setExamId(e.target.value); setPage(1); }}
              options={exams.map((ex: any) => ({ value: ex.id, label: `${ex.code} - ${ex.name}` }))}
            />
          }
          columns={[
            { key: "tno", header: "Ticket Number", render: (r: any) => <span className="font-mono font-bold">{r.ticket_number}</span> },
            { key: "reg", header: "Reg No", render: (r: any) => r.registration_number },
            { key: "stu", header: "Student Name", render: (r: any) => r.student_name },
            { key: "dept", header: "Dept / Sem", render: (r: any) => `${r.department_code} · Sem ${r.semester_number}` },
            { key: "st", header: "Status", render: (r: any) => <Badge tone={r.status === "ACTIVE" ? "success" : "danger"}>{r.status}</Badge> },
            {
              key: "act",
              header: "Actions",
              render: (r: any) => (
                <div className="flex gap-1.5">
                  {r.status === "ACTIVE" && (
                    <>
                      <Button size="sm" variant="outline" onClick={() => downloadWithAuth(`/hall-tickets/${r.id}/download-pdf/`, `${r.ticket_number}.pdf`)}>
                        <Download className="h-3.5 w-3.5" /> PDF
                      </Button>
                      <Button size="sm" variant="danger" onClick={() => revokeTicket.mutate(r.id)}>
                        <Ban className="h-3.5 w-3.5" />
                      </Button>
                    </>
                  )}
                </div>
              ),
            },
          ]}
        />
      </Card>
    </div>
  );
}
