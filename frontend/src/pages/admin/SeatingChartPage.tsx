import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Download, Maximize2, Printer, Search, ZoomIn, ZoomOut } from "lucide-react";
import { api, downloadWithAuth } from "@/services/api";
import { useToast } from "@/contexts/ToastContext";
import { SeatingAllocation } from "@/types";
import { Badge, Button, Card, Input, Modal, Select } from "@/components/ui";

const DEPT_COLORS: Record<string, string> = {
  CSE: "bg-blue-100 border-blue-400 text-blue-900",
  ECE: "bg-indigo-100 border-indigo-400 text-indigo-900",
  MECH: "bg-amber-100 border-amber-400 text-amber-900",
  CIVIL: "bg-emerald-100 border-emerald-400 text-emerald-900",
  IT: "bg-cyan-100 border-cyan-400 text-cyan-900",
  AI: "bg-purple-100 border-purple-400 text-purple-900",
};

export function SeatingChartPage() {
  const { toast } = useToast();
  const qc = useQueryClient();
  const [sessionId, setSessionId] = useState("");
  const [hallId, setHallId] = useState("");
  const [studentQuery, setStudentQuery] = useState("");
  const [zoom, setZoom] = useState(1);
  const [selectedAlloc, setSelectedAlloc] = useState<SeatingAllocation | null>(null);
  const [targetSeatId, setTargetSeatId] = useState("");
  const [overrideReason, setOverrideReason] = useState("");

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

  const { data: allocsData } = useQuery({
    queryKey: ["seating-allocations", activeSession, activeHall],
    enabled: Boolean(activeSession && activeHall),
    queryFn: async () =>
      (await api.get(`/seating/?exam_session=${activeSession}&hall=${activeHall}&page_size=200`)).data,
  });

  const { data: hallLayout } = useQuery({
    queryKey: ["hall-layout", activeHall],
    enabled: Boolean(activeHall),
    queryFn: async () => (await api.get(`/halls/${activeHall}/layout-detail/`)).data,
  });

  const reassignMut = useMutation({
    mutationFn: () =>
      api.post(`/seating/${selectedAlloc?.id}/manual-reassign/`, {
        seat_id: targetSeatId,
        reason: overrideReason,
      }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["seating-allocations"] });
      setSelectedAlloc(null);
      setOverrideReason("");
      toast("Seat reassigned and audit logged", "success");
    },
    onError: (e: any) => toast(e.response?.data?.detail || "Reassignment conflict", "error"),
  });

  const allocations: SeatingAllocation[] = allocsData?.results || [];
  const allocBySeatId = new Map(allocations.map((a) => [a.seat, a]));
  const allSeatsInHall = (hallLayout?.benches || []).flatMap((b: any) => b.seats);
  const freeSeats = allSeatsInHall.filter(
    (s: any) => !allocBySeatId.has(s.id) && s.status !== "BLOCKED" && s.status !== "DAMAGED"
  );

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3 no-print">
        <div>
          <h1 className="text-2xl font-bold">Interactive Seating Chart</h1>
          <p className="text-sm text-slate-500">Department color coding, student search, manual override with audit logs, and PDF/Excel export</p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Button variant="outline" onClick={() => window.print()}>
            <Printer className="h-4 w-4" /> Print
          </Button>
          <Button
            variant="outline"
            onClick={() => downloadWithAuth(`/seating/export-pdf/?exam_session=${activeSession}`, "seating_chart.pdf")}
          >
            <Download className="h-4 w-4" /> PDF
          </Button>
          <Button
            variant="secondary"
            onClick={() => downloadWithAuth(`/seating/export-excel/?exam_session=${activeSession}`, "seating_chart.xlsx")}
          >
            <Download className="h-4 w-4" /> Excel
          </Button>
        </div>
      </div>

      <Card className="p-4 no-print">
        <div className="grid gap-3 md:grid-cols-4 items-end">
          <Select
            label="Exam Session"
            value={activeSession}
            onChange={(e) => setSessionId(e.target.value)}
            options={sessions.map((s: any) => ({ value: s.id, label: `${s.session_code} (${s.exam_date})` }))}
          />
          <Select
            label="Examination Hall"
            value={activeHall}
            onChange={(e) => setHallId(e.target.value)}
            options={halls.map((h: any) => ({ value: h.id, label: `${h.hall_id} - ${h.name}` }))}
          />
          <div className="relative">
            <Search className="absolute left-3 top-8 h-4 w-4 text-slate-400" />
            <Input
              label="Find Student"
              value={studentQuery}
              onChange={(e) => setStudentQuery(e.target.value)}
              placeholder="Reg No or Name..."
              className="pl-9"
            />
          </div>
          <div className="flex items-center gap-2 justify-end">
            <Button variant="outline" size="sm" onClick={() => setZoom((z) => Math.max(0.7, z - 0.1))}><ZoomOut className="h-4 w-4" /></Button>
            <span className="text-xs font-mono">{Math.round(zoom * 100)}%</span>
            <Button variant="outline" size="sm" onClick={() => setZoom((z) => Math.min(1.4, z + 0.1))}><ZoomIn className="h-4 w-4" /></Button>
            <Button variant="outline" size="sm" onClick={() => document.documentElement.requestFullscreen?.()}><Maximize2 className="h-4 w-4" /></Button>
          </div>
        </div>
      </Card>

      <Card className="p-5 overflow-auto">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
          <div className="flex flex-wrap gap-2 text-xs">
            {Object.entries(DEPT_COLORS).map(([dept, cls]) => (
              <span key={dept} className={`rounded-md border px-2 py-0.5 font-semibold ${cls}`}>{dept}</span>
            ))}
          </div>
          <Badge tone="blue">{allocations.length} Students Seated in Hall</Badge>
        </div>

        {hallLayout && (
          <div
            style={{
              transform: `scale(${zoom})`,
              transformOrigin: "top left",
              gridTemplateColumns: `repeat(${Math.max(1, hallLayout.hall.columns - 1)}, minmax(170px, 1fr))`,
            }}
            className="grid gap-3"
          >
            {hallLayout.benches.map((bench: any) => (
              <div key={bench.id} className="rounded-xl border border-slate-200 p-2 bg-slate-50 dark:border-slate-700 dark:bg-slate-800/40">
                <div className="text-[10px] font-bold text-slate-500 mb-1.5 flex justify-between">
                  <span>{bench.label}</span>
                  <span>R{bench.row_index}C{bench.col_index}</span>
                </div>
                <div className="grid grid-cols-2 gap-1.5">
                  {bench.seats.map((seat: any) => {
                    const alloc = allocBySeatId.get(seat.id);
                    const matched =
                      studentQuery.trim() &&
                      alloc &&
                      (alloc.registration_number.toLowerCase().includes(studentQuery.toLowerCase()) ||
                        alloc.student_name.toLowerCase().includes(studentQuery.toLowerCase()));
                    const colorCls = alloc
                      ? DEPT_COLORS[alloc.department_code] || "bg-indigo-100 border-indigo-400 text-indigo-900"
                      : seat.status === "BLOCKED" || seat.status === "DAMAGED"
                      ? "bg-rose-50 border-rose-300 text-rose-400"
                      : "bg-white border-slate-200 text-slate-400 dark:bg-slate-900 dark:border-slate-700";

                    return (
                      <button
                        key={seat.id}
                        disabled={!alloc}
                        onClick={() => {
                          if (alloc) {
                            setSelectedAlloc(alloc);
                            setTargetSeatId(freeSeats[0]?.id || "");
                          }
                        }}
                        className={`rounded-lg border p-1.5 text-left text-[10px] transition-all ${colorCls} ${
                          matched ? "ring-4 ring-amber-400 scale-105" : ""
                        }`}
                      >
                        <p className="font-mono font-bold truncate">{seat.seat_number.split("-").pop()}</p>
                        {alloc ? (
                          <>
                            <p className="font-bold truncate">{alloc.registration_number}</p>
                            <p className="truncate opacity-85">{alloc.department_code} · {alloc.subject_code}</p>
                          </>
                        ) : (
                          <p className="italic">{seat.status === "AVAILABLE" ? "Vacant" : seat.status}</p>
                        )}
                      </button>
                    );
                  })}
                </div>
              </div>
            ))}
          </div>
        )}
      </Card>

      <Modal open={Boolean(selectedAlloc)} onClose={() => setSelectedAlloc(null)} title="Manual Seat Override">
        {selectedAlloc && (
          <div className="space-y-4">
            <div className="rounded-lg bg-slate-50 p-3 text-sm dark:bg-slate-800">
              <p className="font-bold">{selectedAlloc.student_name} ({selectedAlloc.registration_number})</p>
              <p className="text-xs text-slate-500">Current: {selectedAlloc.hall_id_code} · Seat {selectedAlloc.seat_number}</p>
            </div>
            <Select
              label="Target Vacant Seat"
              value={targetSeatId}
              onChange={(e) => setTargetSeatId(e.target.value)}
              options={freeSeats.map((s: any) => ({ value: s.id, label: `${s.seat_number} (${s.seat_type})` }))}
            />
            <Input
              label="Override Reason (Audit Logged)"
              required
              value={overrideReason}
              onChange={(e) => setOverrideReason(e.target.value)}
              placeholder="e.g., Medical accommodation"
            />
            <div className="flex justify-end gap-2">
              <Button variant="outline" onClick={() => setSelectedAlloc(null)}>Cancel</Button>
              <Button disabled={!targetSeatId || !overrideReason.trim()} loading={reassignMut.isPending} onClick={() => reassignMut.mutate()}>
                Confirm Reassignment
              </Button>
            </div>
          </div>
        )}
      </Modal>
    </div>
  );
}
