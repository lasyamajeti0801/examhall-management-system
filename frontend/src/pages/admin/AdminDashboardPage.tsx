import { useQuery } from "@tanstack/react-query";
import {
  Bar, BarChart, CartesianGrid, Cell, Legend, Line, LineChart, Pie, PieChart,
  ResponsiveContainer, Tooltip, XAxis, YAxis
} from "recharts";
import {
  Activity, AlertTriangle, Building2, Calendar, CheckCircle2, Clock,
  GraduationCap, Grid3X3, ShieldAlert, UserCheck, Users
} from "lucide-react";
import { api } from "@/services/api";
import { DashboardData } from "@/types";
import { Badge, Card, Skeleton } from "@/components/ui";

const COLORS = ["#1e3a8a", "#4f46e5", "#0ea5e9", "#10b981", "#f59e0b", "#ef4444"];

export function AdminDashboardPage() {
  const { data, isLoading } = useQuery<DashboardData>({
    queryKey: ["admin-dashboard"],
    queryFn: async () => (await api.get("/analytics/dashboard/")).data,
    refetchInterval: 30000,
  });

  if (isLoading || !data) {
    return (
      <div className="space-y-6">
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {Array.from({ length: 8 }).map((_, i) => (
            <Skeleton key={i} className="h-24" />
          ))}
        </div>
        <div className="grid gap-6 lg:grid-cols-2">
          <Skeleton className="h-72" />
          <Skeleton className="h-72" />
        </div>
      </div>
    );
  }

  const k = data.kpis;
  const kpiCards = [
    { label: "Total Students", value: k.total_students, sub: `${k.allocated_students} allocated / ${k.unallocated_students} pending`, icon: GraduationCap, tone: "blue" },
    { label: "Total Faculty", value: k.total_faculty, sub: `${k.assigned_invigilators} assigned / ${k.available_invigilators} available`, icon: Users, tone: "indigo" },
    { label: "Departments", value: k.total_departments, sub: "Active academic units", icon: Building2, tone: "blue" },
    { label: "Exam Halls", value: k.total_halls, sub: `${k.total_available_seats} active seats`, icon: Grid3X3, tone: "indigo" },
    { label: "Hall Utilization", value: `${k.hall_utilization_percentage}%`, sub: `${k.seating_conflicts} seating conflicts`, icon: Activity, tone: "success" },
    { label: "Exam Sessions", value: k.upcoming_exams + k.ongoing_exams + k.completed_exams, sub: `${k.ongoing_exams} ongoing · ${k.upcoming_exams} upcoming · ${k.completed_exams} done`, icon: Calendar, tone: "blue" },
    { label: "Attendance", value: `${k.present_students} / ${k.present_students + k.absent_students}`, sub: `${k.absent_students} marked absent`, icon: UserCheck, tone: "success" },
    { label: "Incidents & Grievances", value: k.examination_incidents, sub: `${k.open_grievances} open grievances`, icon: AlertTriangle, tone: k.examination_incidents > 0 ? "warning" : "neutral" },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-white">
            Examination Command Dashboard
          </h1>
          <p className="text-sm text-slate-500">Real-time institutional metrics computed directly from PostgreSQL records</p>
        </div>
        <Badge tone="indigo">Live Telemetry</Badge>
      </div>

      {/* KPI Grid */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {kpiCards.map((c) => {
          const Icon = c.icon;
          return (
            <Card key={c.label} className="p-4">
              <div className="flex items-start justify-between">
                <div>
                  <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">{c.label}</p>
                  <p className="mt-1.5 text-2xl font-extrabold text-slate-900 dark:text-white">{c.value}</p>
                  <p className="mt-1 text-xs text-slate-500">{c.sub}</p>
                </div>
                <div className="rounded-xl bg-indigo-50 p-2.5 text-indigo-700 dark:bg-indigo-950 dark:text-indigo-300">
                  <Icon className="h-5 w-5" />
                </div>
              </div>
            </Card>
          );
        })}
      </div>

      {/* Charts Row 1 */}
      <div className="grid gap-6 lg:grid-cols-2">
        <Card className="p-5">
          <h3 className="text-sm font-bold mb-4">Department-wise Student Distribution</h3>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.charts.department_distribution}>
                <CartesianGrid strokeDasharray="3 3" strokeOpacity={0.2} />
                <XAxis dataKey="code" fontSize={12} />
                <YAxis fontSize={12} />
                <Tooltip />
                <Bar dataKey="students_count" name="Students" fill="#1e3a8a" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>

        <Card className="p-5">
          <h3 className="text-sm font-bold mb-4">Hall Occupancy (Allocated vs Available Capacity)</h3>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.charts.hall_occupancy}>
                <CartesianGrid strokeDasharray="3 3" strokeOpacity={0.2} />
                <XAxis dataKey="hall_id" fontSize={10} />
                <YAxis fontSize={12} />
                <Tooltip />
                <Legend />
                <Bar dataKey="allocated" name="Allocated" fill="#4f46e5" radius={[4, 4, 0, 0]} />
                <Bar dataKey="available_capacity" name="Capacity" fill="#cbd5e1" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>
      </div>

      {/* Charts Row 2 */}
      <div className="grid gap-6 lg:grid-cols-3">
        <Card className="p-5">
          <h3 className="text-sm font-bold mb-4">Attendance Breakdown</h3>
          <div className="h-56">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie data={data.charts.attendance_breakdown} dataKey="count" nameKey="status" cx="50%" cy="50%" outerRadius={75} label>
                  {data.charts.attendance_breakdown.map((_, i) => (
                    <Cell key={i} fill={COLORS[i % COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip />
                <Legend />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </Card>

        <Card className="p-5">
          <h3 className="text-sm font-bold mb-4">Faculty Workload (Top Assigned)</h3>
          <div className="h-56">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.charts.faculty_workload} layout="vertical">
                <CartesianGrid strokeDasharray="3 3" strokeOpacity={0.2} />
                <XAxis type="number" fontSize={11} />
                <YAxis type="category" dataKey="full_name" width={110} fontSize={10} />
                <Tooltip />
                <Bar dataKey="duties" name="Duties" fill="#0ea5e9" radius={[0, 4, 4, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>

        <Card className="p-5">
          <h3 className="text-sm font-bold mb-4">Daily Exam Session Activity</h3>
          <div className="h-56">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={data.charts.daily_activity}>
                <CartesianGrid strokeDasharray="3 3" strokeOpacity={0.2} />
                <XAxis dataKey="exam_date" fontSize={10} />
                <YAxis fontSize={11} />
                <Tooltip />
                <Line type="monotone" dataKey="total_capacity" name="Examinees" stroke="#4f46e5" strokeWidth={2.5} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </Card>
      </div>

      {/* Charts Row 3 + Lists */}
      <div className="grid gap-6 lg:grid-cols-3">
        <Card className="p-5">
          <h3 className="text-sm font-bold mb-4">Optimization Performance History</h3>
          <div className="h-52">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.charts.optimization_performance}>
                <CartesianGrid strokeDasharray="3 3" strokeOpacity={0.2} />
                <XAxis dataKey="strategy" fontSize={10} />
                <YAxis fontSize={11} />
                <Tooltip />
                <Bar dataKey="utilization_percentage" name="Utilization %" fill="#10b981" />
                <Bar dataKey="same_subject_adjacency_violations" name="Adjacency Violations" fill="#ef4444" />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>

        <Card className="p-5">
          <h3 className="text-sm font-bold mb-3 flex items-center gap-2">
            <Clock className="h-4 w-4 text-indigo-600" /> Upcoming Sessions & Deadlines
          </h3>
          <div className="space-y-2.5 text-xs">
            {data.upcoming_deadlines.length === 0 && <p className="text-slate-400">No upcoming sessions.</p>}
            {data.upcoming_deadlines.map((s) => (
              <div key={s.id} className="flex items-center justify-between rounded-lg bg-slate-50 p-2.5 dark:bg-slate-800/60">
                <div>
                  <p className="font-semibold">{s.session_code}</p>
                  <p className="text-slate-500">{s.exam_date} · {s.start_time.slice(0, 5)}</p>
                </div>
                <Badge tone={s.status === "PUBLISHED" || s.status === "ONGOING" ? "success" : "warning"}>{s.status}</Badge>
              </div>
            ))}
          </div>
        </Card>

        <Card className="p-5">
          <h3 className="text-sm font-bold mb-3 flex items-center gap-2">
            <ShieldAlert className="h-4 w-4 text-blue-800" /> Recent Audit Activities
          </h3>
          <div className="space-y-2.5 text-xs">
            {data.recent_activities.length === 0 && <p className="text-slate-400">No recent audit logs.</p>}
            {data.recent_activities.map((a) => (
              <div key={a.id} className="flex items-center justify-between border-b border-slate-100 pb-2 dark:border-slate-800">
                <div>
                  <p className="font-semibold text-slate-800 dark:text-slate-200">{a.action}</p>
                  <p className="text-slate-500">{a.resource_type} · {a.actor__full_name || "System"}</p>
                </div>
                <CheckCircle2 className="h-4 w-4 text-emerald-500 shrink-0" />
              </div>
            ))}
          </div>
        </Card>
      </div>
    </div>
  );
}
