import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { Cpu, GitCompare, Play } from "lucide-react";
import { api } from "@/services/api";
import { useToast } from "@/contexts/ToastContext";
import { AllocationRun } from "@/types";
import { Badge, Button, Card, Input, Select } from "@/components/ui";
import { DataTable } from "@/components/ui/DataTable";

export function OptimizationPage() {
  const { toast } = useToast();
  const qc = useQueryClient();
  const [sessionId, setSessionId] = useState("");
  const [strategy, setStrategy] = useState("ortools_cpsat");
  const [weightSubject, setWeightSubject] = useState("100");
  const [weightDept, setWeightDept] = useState("25");
  const [weightSection, setWeightSection] = useState("40");
  const [seed, setSeed] = useState("42");
  const [forceOverwrite, setForceOverwrite] = useState(true);
  const [comparison, setComparison] = useState<any[]>([]);

  const { data: sessionsData } = useQuery({
    queryKey: ["exam-sessions"],
    queryFn: async () => (await api.get("/exam-sessions/?page_size=100")).data,
  });
  const sessions = sessionsData?.results || [];
  const activeSessionId = sessionId || sessions[0]?.id || "";

  const { data: runsData, isLoading: loadingRuns } = useQuery({
    queryKey: ["allocation-runs"],
    queryFn: async () => (await api.get("/seating/runs/?page_size=30")).data,
  });

  const runOpt = useMutation({
    mutationFn: () =>
      api.post<AllocationRun>("/optimization/run/", {
        exam_session_id: activeSessionId,
        strategy,
        weight_same_subject_adj: Number(weightSubject),
        weight_same_dept_adj: Number(weightDept),
        weight_same_section_adj: Number(weightSection),
        random_seed: Number(seed),
        force_overwrite: forceOverwrite,
      }),
    onSuccess: (res) => {
      qc.invalidateQueries({ queryKey: ["allocation-runs"] });
      qc.invalidateQueries({ queryKey: ["seating-allocations"] });
      qc.invalidateQueries({ queryKey: ["admin-dashboard"] });
      const r = res.data;
      toast(
        `Allocation ${r.status}: ${r.allocated_count}/${r.total_students} seated (${r.same_subject_adjacency_violations} same-subject adj)`,
        r.status === "INFEASIBLE" ? "error" : "success"
      );
    },
    onError: (e: any) => toast(e.response?.data?.detail || "Optimization failed", "error"),
  });

  const compareAlgos = useMutation({
    mutationFn: () => api.post("/optimization/compare/", { exam_session_id: activeSessionId, random_seed: Number(seed) }),
    onSuccess: (res) => {
      setComparison(res.data.results || []);
      toast("Algorithm comparison completed on identical session dataset", "success");
    },
    onError: (e: any) => toast(e.response?.data?.detail || "Comparison failed", "error"),
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">AI Seating Optimization Engine</h1>
        <p className="text-sm text-slate-500">
          Google OR-Tools CP-SAT constraint solver with configurable soft weights & baseline algorithm benchmarking
        </p>
      </div>

      <Card className="p-5 space-y-4">
        <div className="grid gap-4 md:grid-cols-3 lg:grid-cols-6">
          <div className="lg:col-span-2">
            <Select
              label="Target Exam Session"
              value={activeSessionId}
              onChange={(e) => setSessionId(e.target.value)}
              options={sessions.map((s: any) => ({
                value: s.id,
                label: `${s.session_code} (${s.registered_count} students)`,
              }))}
            />
          </div>
          <Select
            label="Allocation Strategy"
            value={strategy}
            onChange={(e) => setStrategy(e.target.value)}
            options={[
              { value: "ortools_cpsat", label: "OR-Tools CP-SAT (Proposed)" },
              { value: "greedy", label: "Greedy Heuristic" },
              { value: "department_alternate", label: "Department Alternate" },
              { value: "round_robin", label: "Round Robin" },
              { value: "random", label: "Random (Seeded)" },
              { value: "sequential", label: "Sequential" },
            ]}
          />
          <Input label="Same-Subject Weight" type="number" value={weightSubject} onChange={(e) => setWeightSubject(e.target.value)} />
          <Input label="Same-Dept Weight" type="number" value={weightDept} onChange={(e) => setWeightDept(e.target.value)} />
          <Input label="Random Seed" type="number" value={seed} onChange={(e) => setSeed(e.target.value)} />
        </div>

        <div className="flex flex-wrap items-center justify-between gap-3 pt-2 border-t border-slate-100 dark:border-slate-800">
          <label className="flex items-center gap-2 text-xs text-slate-600 dark:text-slate-300">
            <input type="checkbox" checked={forceOverwrite} onChange={(e) => setForceOverwrite(e.target.checked)} />
            Allow creating a new draft version if an unpublished/published version exists
          </label>
          <div className="flex gap-2">
            <Button variant="secondary" loading={compareAlgos.isPending} disabled={!activeSessionId} onClick={() => compareAlgos.mutate()}>
              <GitCompare className="h-4 w-4" /> Benchmark All 6 Algorithms
            </Button>
            <Button loading={runOpt.isPending} disabled={!activeSessionId} onClick={() => runOpt.mutate()}>
              <Play className="h-4 w-4" /> Run Allocation Engine
            </Button>
          </div>
        </div>
      </Card>

      {comparison.length > 0 && (
        <div className="grid gap-6 lg:grid-cols-12">
          <Card className="p-5 lg:col-span-7">
            <h3 className="text-sm font-bold mb-4">Algorithm Benchmark: Same-Subject Adjacency Violations & Time (ms)</h3>
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={comparison}>
                  <CartesianGrid strokeDasharray="3 3" strokeOpacity={0.2} />
                  <XAxis dataKey="strategy" fontSize={11} />
                  <YAxis fontSize={11} />
                  <Tooltip />
                  <Legend />
                  <Bar dataKey="same_subject_adjacency_violations" name="Same-Subject Adjacency" fill="#ef4444" />
                  <Bar dataKey="execution_time_ms" name="Exec Time (ms)" fill="#4f46e5" />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </Card>
          <Card className="p-5 lg:col-span-5">
            <h3 className="text-sm font-bold mb-3">Comparative Metrics</h3>
            <div className="overflow-x-auto text-xs">
              <table className="w-full text-left">
                <thead>
                  <tr className="border-b dark:border-slate-800">
                    <th className="py-2">Strategy</th>
                    <th>Allocated</th>
                    <th>Subj Adj</th>
                    <th>Util %</th>
                    <th>Time</th>
                  </tr>
                </thead>
                <tbody className="divide-y dark:divide-slate-800">
                  {comparison.map((c) => (
                    <tr key={c.strategy}>
                      <td className="py-2 font-semibold">{c.strategy}</td>
                      <td>{c.allocated_count}/{c.total_students}</td>
                      <td className={c.same_subject_adjacency_violations === 0 ? "text-emerald-600 font-bold" : "text-rose-600"}>
                        {c.same_subject_adjacency_violations}
                      </td>
                      <td>{c.utilization_percentage}%</td>
                      <td>{c.execution_time_ms} ms</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Card>
        </div>
      )}

      <Card className="p-5">
        <h2 className="text-base font-bold mb-4 flex items-center gap-2">
          <Cpu className="h-4 w-4 text-indigo-600" /> Optimization Run History
        </h2>
        <DataTable
          loading={loadingRuns}
          data={runsData?.results || []}
          columns={[
            { key: "sess", header: "Session", render: (r: AllocationRun) => <span className="font-mono font-bold">{r.session_code}</span> },
            { key: "strat", header: "Strategy", render: (r: AllocationRun) => <Badge tone="indigo">{r.strategy}</Badge> },
            {
              key: "st",
              header: "Solver Status",
              render: (r: AllocationRun) => (
                <Badge tone={r.status === "OPTIMAL" ? "success" : r.status === "INFEASIBLE" ? "danger" : "warning"}>
                  {r.status}
                </Badge>
              ),
            },
            { key: "alloc", header: "Allocated", render: (r: AllocationRun) => `${r.allocated_count} / ${r.total_students}` },
            { key: "halls", header: "Halls / Util", render: (r: AllocationRun) => `${r.halls_utilized} halls (${r.utilization_percentage}%)` },
            { key: "adj", header: "Same-Subj Adj", render: (r: AllocationRun) => <span className="font-semibold">{r.same_subject_adjacency_violations}</span> },
            { key: "hard", header: "Hard Violations", render: (r: AllocationRun) => r.constraint_violations },
            { key: "time", header: "Time (ms)", render: (r: AllocationRun) => `${r.execution_time_ms} ms` },
          ]}
        />
      </Card>
    </div>
  );
}
