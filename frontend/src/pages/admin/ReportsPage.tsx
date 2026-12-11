import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Download, Eye, FileSpreadsheet, FileText } from "lucide-react";
import { api, downloadWithAuth } from "@/services/api";
import { Button, Card, Modal, Select } from "@/components/ui";

export function ReportsPage() {
  const [department, setDepartment] = useState("");
  const [examSession, setExamSession] = useState("");
  const [previewData, setPreviewData] = useState<any>(null);

  const { data: catalogData } = useQuery({
    queryKey: ["reports-catalog"],
    queryFn: async () => (await api.get("/reports/")).data,
  });
  const { data: deptsData } = useQuery({
    queryKey: ["departments"],
    queryFn: async () => (await api.get("/departments/?page_size=50")).data,
  });
  const { data: sessionsData } = useQuery({
    queryKey: ["exam-sessions"],
    queryFn: async () => (await api.get("/exam-sessions/?page_size=50")).data,
  });

  const buildQuery = (fmt: string) => {
    const p = new URLSearchParams({ format: fmt });
    if (department) p.set("department", department);
    if (examSession) p.set("exam_session", examSession);
    return p.toString();
  };

  const openPreview = async (id: string) => {
    const { data } = await api.get(`/reports/${id}/?${buildQuery("json")}`);
    setPreviewData(data);
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Reports & Export Center (15 Standard Reports)</h1>
        <p className="text-sm text-slate-500">Generate institution-branded PDF, Excel (XLSX), and CSV reports with live filters</p>
      </div>

      <Card className="p-4">
        <div className="grid gap-4 md:grid-cols-2 max-w-2xl">
          <Select
            label="Filter by Department"
            value={department}
            onChange={(e) => setDepartment(e.target.value)}
            options={[{ value: "", label: "All Departments" }, ...(deptsData?.results || []).map((d: any) => ({ value: d.id, label: `${d.code} - ${d.name}` }))]}
          />
          <Select
            label="Filter by Exam Session"
            value={examSession}
            onChange={(e) => setExamSession(e.target.value)}
            options={[{ value: "", label: "All Sessions" }, ...(sessionsData?.results || []).map((s: any) => ({ value: s.id, label: s.session_code }))]}
          />
        </div>
      </Card>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {(catalogData?.reports || []).map((rep: any) => (
          <Card key={rep.id} className="p-4 flex flex-col justify-between gap-4">
            <div>
              <h3 className="font-bold text-sm text-slate-900 dark:text-white">{rep.name}</h3>
              <p className="mt-1 text-xs text-slate-500">{rep.description}</p>
            </div>
            <div className="flex flex-wrap gap-1.5">
              <Button size="sm" variant="outline" onClick={() => openPreview(rep.id)}>
                <Eye className="h-3.5 w-3.5" /> Preview
              </Button>
              <Button size="sm" onClick={() => downloadWithAuth(`/reports/${rep.id}/?${buildQuery("pdf")}`, `${rep.id}.pdf`)}>
                <FileText className="h-3.5 w-3.5" /> PDF
              </Button>
              <Button size="sm" variant="secondary" onClick={() => downloadWithAuth(`/reports/${rep.id}/?${buildQuery("xlsx")}`, `${rep.id}.xlsx`)}>
                <FileSpreadsheet className="h-3.5 w-3.5" /> Excel
              </Button>
              <Button size="sm" variant="outline" onClick={() => downloadWithAuth(`/reports/${rep.id}/?${buildQuery("csv")}`, `${rep.id}.csv`)}>
                <Download className="h-3.5 w-3.5" /> CSV
              </Button>
            </div>
          </Card>
        ))}
      </div>

      <Modal open={Boolean(previewData)} onClose={() => setPreviewData(null)} title={previewData?.title || "Report Preview"} maxWidth="max-w-4xl">
        {previewData && (
          <div className="space-y-3">
            <p className="text-xs text-slate-500">
              {previewData.institution} · {previewData.generated_at} · Showing {previewData.rows.length} of {previewData.total_rows} rows
            </p>
            <div className="overflow-x-auto max-h-96 border rounded-lg dark:border-slate-800">
              <table className="w-full text-left text-xs">
                <thead className="bg-slate-100 dark:bg-slate-800">
                  <tr>
                    {previewData.headers.map((h: string) => (
                      <th key={h} className="px-3 py-2 font-bold">{h}</th>
                    ))}
                  </tr>
                </thead>
                <tbody className="divide-y dark:divide-slate-800">
                  {previewData.rows.map((row: any[], i: number) => (
                    <tr key={i}>
                      {row.map((cell, j) => (
                        <td key={j} className="px-3 py-2">{String(cell)}</td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}
      </Modal>
    </div>
  );
}
