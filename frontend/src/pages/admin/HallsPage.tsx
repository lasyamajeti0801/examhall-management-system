import React, { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Accessibility, Ban, CheckCircle2, DoorOpen, Lock, Plus, RefreshCw, Wrench } from "lucide-react";
import { api } from "@/services/api";
import { useAuth } from "@/contexts/AuthContext";
import { useToast } from "@/contexts/ToastContext";
import { Badge, Button, Card, Input, Modal, Select } from "@/components/ui";
import { DataTable } from "@/components/ui/DataTable";

export function HallsPage() {
  const { user } = useAuth();
  const { toast } = useToast();
  const qc = useQueryClient();
  const [selectedHallId, setSelectedHallId] = useState<string>("");
  const [addOpen, setAddOpen] = useState(false);
  const [paintMode, setPaintMode] = useState<"AVAILABLE" | "BLOCKED" | "DAMAGED" | "RESERVED" | "ACCESSIBLE">("BLOCKED");
  const [form, setForm] = useState({
    campus: "", building: "", hall_id: "", name: "", room_number: "",
    floor: "Ground", rows: "5", columns: "5", seats_per_bench: "2",
  });

  const { data: hallsData, isLoading } = useQuery({
    queryKey: ["halls"],
    queryFn: async () => (await api.get("/halls/?page_size=100")).data,
  });
  const { data: buildingsData } = useQuery({
    queryKey: ["buildings"],
    queryFn: async () => (await api.get("/halls/buildings/?page_size=50")).data,
  });
  const { data: campusesData } = useQuery({
    queryKey: ["campuses"],
    queryFn: async () => (await api.get("/campuses/?page_size=50")).data,
  });
  const { data: instsData } = useQuery({
    queryKey: ["institutions-list"],
    queryFn: async () => (await api.get("/institutions/?page_size=50")).data,
  });
  const halls = hallsData?.results || [];
  const buildings = buildingsData?.results || [];
  const campuses = campusesData?.results || [];
  const institutions = instsData?.results || [];

  const activeHallId = selectedHallId || hallsData?.results?.[0]?.id || "";
  const { data: layoutDetail, refetch: refetchLayout } = useQuery({
    queryKey: ["hall-layout", activeHallId],
    enabled: Boolean(activeHallId),
    queryFn: async () => (await api.get(`/halls/${activeHallId}/layout-detail/`)).data,
  });

  const createHall = useMutation({
    mutationFn: (p: any) =>
      api.post("/halls/", {
        ...p,
        institution: user?.institution || institutions[0]?.id,
        campus: p.campus || campuses[0]?.id,
        building: p.building || buildings[0]?.id,
        rows: Number(p.rows),
        columns: Number(p.columns),
        seats_per_bench: Number(p.seats_per_bench),
      }),
    onSuccess: (res) => {
      qc.invalidateQueries({ queryKey: ["halls"] });
      setSelectedHallId(res.data.id);
      setAddOpen(false);
      toast("Hall and seat grid generated", "success");
    },
    onError: (e: any) => toast(e.response?.data?.message || e.response?.data?.detail || "Failed to create hall", "error"),
  });

  const updateSeat = useMutation({
    mutationFn: async (seat: any) => {
      const payload: any = { seat_id: seat.id };
      if (paintMode === "ACCESSIBLE") {
        payload.seat_type = seat.seat_type === "ACCESSIBLE" ? "REGULAR" : "ACCESSIBLE";
        payload.status = "AVAILABLE";
      } else if (paintMode === "RESERVED") {
        payload.seat_type = "RESERVED";
        payload.status = "RESERVED";
      } else {
        payload.seat_type = "REGULAR";
        payload.status = paintMode;
      }
      return api.patch(`/halls/${activeHallId}/update-seat/`, payload);
    },
    onSuccess: () => {
      refetchLayout();
      qc.invalidateQueries({ queryKey: ["halls"] });
    },
  });

  const regenerateGrid = useMutation({
    mutationFn: (dims: { rows: number; columns: number; seats_per_bench: number }) =>
      api.post(`/halls/${activeHallId}/regenerate-seats/`, dims),
    onSuccess: () => {
      refetchLayout();
      qc.invalidateQueries({ queryKey: ["halls"] });
      toast("Hall layout grid regenerated", "success");
    },
  });

  const seatColorClass = (seat: any) => {
    if (seat.status === "DAMAGED" || seat.status === "BLOCKED") return "bg-rose-100 border-rose-400 text-rose-800 dark:bg-rose-950/60 dark:text-rose-200";
    if (seat.seat_type === "ACCESSIBLE") return "bg-purple-100 border-purple-400 text-purple-800 dark:bg-purple-950/60 dark:text-purple-200";
    if (seat.status === "RESERVED" || seat.seat_type === "RESERVED") return "bg-amber-100 border-amber-400 text-amber-800 dark:bg-amber-950/60 dark:text-amber-200";
    if (seat.status === "INACTIVE") return "bg-slate-200 border-slate-400 text-slate-600";
    return "bg-emerald-100 border-emerald-400 text-emerald-800 dark:bg-emerald-950/60 dark:text-emerald-200";
  };

  const seatIcon = (seat: any) => {
    if (seat.status === "DAMAGED") return <Wrench className="h-3 w-3" />;
    if (seat.status === "BLOCKED") return <Ban className="h-3 w-3" />;
    if (seat.seat_type === "ACCESSIBLE") return <Accessibility className="h-3 w-3" />;
    if (seat.status === "RESERVED" || seat.seat_type === "RESERVED") return <Lock className="h-3 w-3" />;
    return <CheckCircle2 className="h-3 w-3" />;
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold">Examination Halls & Interactive Layout Designer</h1>
          <p className="text-sm text-slate-500">Configure hall infrastructure, aisles, damaged/blocked seats, and accessible seating</p>
        </div>
        <Button
          onClick={() => {
            setForm((f) => ({ ...f, campus: campuses[0]?.id || "", building: buildings[0]?.id || "" }));
            setAddOpen(true);
          }}
        >
          <Plus className="h-4 w-4" /> Add Exam Hall
        </Button>
      </div>

      <div className="grid gap-6 lg:grid-cols-12">
        {/* Hall List */}
        <Card className="p-4 lg:col-span-5">
          <h2 className="text-sm font-bold mb-3">Halls ({halls.length})</h2>
          <DataTable
            loading={isLoading}
            data={halls}
            columns={[
              {
                key: "id",
                header: "Hall",
                render: (r: any) => (
                  <button
                    onClick={() => setSelectedHallId(r.id)}
                    className={`text-left font-semibold hover:underline ${r.id === activeHallId ? "text-indigo-600" : ""}`}
                  >
                    {r.hall_id} <span className="block text-xs font-normal text-slate-500">{r.building_code} · {r.floor}</span>
                  </button>
                ),
              },
              { key: "cap", header: "Avail / Max", render: (r: any) => `${r.available_capacity} / ${r.max_capacity}` },
              { key: "acc", header: "Accessible", render: (r: any) => <Badge tone="indigo">{r.accessible_seats_count}</Badge> },
              { key: "st", header: "Status", render: (r: any) => <Badge tone={r.status === "ACTIVE" ? "success" : "warning"}>{r.status}</Badge> },
            ]}
          />
        </Card>

        {/* Interactive Hall Layout Designer */}
        <Card className="p-5 lg:col-span-7 space-y-4">
          {layoutDetail ? (
            <>
              <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 pb-3 dark:border-slate-800">
                <div>
                  <h2 className="text-base font-bold flex items-center gap-2">
                    <DoorOpen className="h-4 w-4 text-indigo-600" />
                    {layoutDetail.hall.hall_id} — {layoutDetail.hall.name}
                  </h2>
                  <p className="text-xs text-slate-500">
                    {layoutDetail.hall.rows} Rows × {layoutDetail.hall.columns} Cols · {layoutDetail.hall.available_capacity} Available / {layoutDetail.hall.accessible_seats_count} Accessible
                  </p>
                </div>
                <Button
                  size="sm"
                  variant="outline"
                  onClick={() =>
                    regenerateGrid.mutate({
                      rows: layoutDetail.hall.rows,
                      columns: layoutDetail.hall.columns,
                      seats_per_bench: layoutDetail.hall.seats_per_bench,
                    })
                  }
                >
                  <RefreshCw className="h-3.5 w-3.5" /> Reset Grid
                </Button>
              </div>

              {/* Paint Brush Selector */}
              <div className="flex flex-wrap items-center gap-2 text-xs">
                <span className="font-semibold text-slate-500 mr-1">Click Seat to Paint:</span>
                {(
                  [
                    { key: "AVAILABLE", label: "Available", cls: "bg-emerald-100 text-emerald-800 border-emerald-400" },
                    { key: "BLOCKED", label: "Blocked", cls: "bg-rose-100 text-rose-800 border-rose-400" },
                    { key: "DAMAGED", label: "Damaged", cls: "bg-rose-100 text-rose-800 border-rose-400" },
                    { key: "RESERVED", label: "Reserved", cls: "bg-amber-100 text-amber-800 border-amber-400" },
                    { key: "ACCESSIBLE", label: "Accessible", cls: "bg-purple-100 text-purple-800 border-purple-400" },
                  ] as const
                ).map((mode) => (
                  <button
                    key={mode.key}
                    onClick={() => setPaintMode(mode.key)}
                    className={`rounded-lg border px-2.5 py-1 font-semibold transition-all ${mode.cls} ${
                      paintMode === mode.key ? "ring-2 ring-indigo-600 ring-offset-1" : "opacity-75"
                    }`}
                  >
                    {mode.label}
                  </button>
                ))}
              </div>

              <div className="rounded-lg bg-slate-100 py-1.5 text-center text-xs font-bold tracking-widest text-slate-600 dark:bg-slate-800 dark:text-slate-300">
                EXAMINER DESK / ENTRANCE (FRONT)
              </div>

              {/* Benches Grid */}
              <div className="grid gap-3" style={{ gridTemplateColumns: `repeat(${Math.max(1, layoutDetail.hall.columns - 1)}, minmax(0, 1fr))` }}>
                {layoutDetail.benches.map((bench: any) => (
                  <div key={bench.id} className="rounded-xl border border-slate-200 bg-slate-50/70 p-2 dark:border-slate-700 dark:bg-slate-800/40">
                    <div className="mb-1.5 flex items-center justify-between text-[10px] font-bold text-slate-500">
                      <span>{bench.label}</span>
                      <span>R{bench.row_index}C{bench.col_index}</span>
                    </div>
                    <div className="flex gap-1.5">
                      {bench.seats.map((seat: any) => (
                        <button
                          key={seat.id}
                          onClick={() => updateSeat.mutate(seat)}
                          title={`${seat.seat_number} (${seat.status}, ${seat.seat_type}) — Click to apply ${paintMode}`}
                          className={`flex-1 flex flex-col items-center justify-center rounded-lg border py-1.5 px-1 text-[10px] font-semibold transition-transform hover:scale-105 ${seatColorClass(seat)}`}
                        >
                          {seatIcon(seat)}
                          <span className="mt-0.5 truncate">{seat.seat_number.split("-").pop()}</span>
                        </button>
                      ))}
                    </div>
                  </div>
                ))}
              </div>
            </>
          ) : (
            <p className="text-sm text-slate-500">Select a hall to inspect or customize its seating layout.</p>
          )}
        </Card>
      </div>

      <Modal open={addOpen} onClose={() => setAddOpen(false)} title="Create Examination Hall">
        <form onSubmit={(e) => { e.preventDefault(); createHall.mutate(form); }} className="space-y-3">
          <div className="grid grid-cols-2 gap-3">
            <Select label="Campus" value={form.campus} onChange={(e) => setForm({ ...form, campus: e.target.value })} options={campuses.map((c: any) => ({ value: c.id, label: c.name }))} />
            <Select label="Building" value={form.building} onChange={(e) => setForm({ ...form, building: e.target.value })} options={buildings.map((b: any) => ({ value: b.id, label: b.name }))} />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <Input label="Hall ID" required value={form.hall_id} onChange={(e) => setForm({ ...form, hall_id: e.target.value })} placeholder="HALL-AB-201" />
            <Input label="Room Number" required value={form.room_number} onChange={(e) => setForm({ ...form, room_number: e.target.value })} placeholder="AB201" />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <Input label="Hall Name" required value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} />
            <Input label="Floor" value={form.floor} onChange={(e) => setForm({ ...form, floor: e.target.value })} />
          </div>
          <div className="grid grid-cols-3 gap-2">
            <Input label="Rows" type="number" value={form.rows} onChange={(e) => setForm({ ...form, rows: e.target.value })} />
            <Input label="Columns" type="number" value={form.columns} onChange={(e) => setForm({ ...form, columns: e.target.value })} />
            <Input label="Seats/Bench" type="number" value={form.seats_per_bench} onChange={(e) => setForm({ ...form, seats_per_bench: e.target.value })} />
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <Button type="button" variant="outline" onClick={() => setAddOpen(false)}>Cancel</Button>
            <Button type="submit" loading={createHall.isPending}>Create Hall</Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
