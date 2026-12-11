import { useQuery } from "@tanstack/react-query";
import { Bar, BarChart, CartesianGrid, Legend, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { Info, TrendingUp } from "lucide-react";
import { api } from "@/services/api";
import { Badge, Card, Skeleton } from "@/components/ui";

export function AnalyticsPage() {
  const { data, isLoading } = useQuery({
    queryKey: ["predictive-insights"],
    queryFn: async () => (await api.get("/analytics/predictive/")).data,
  });

  if (isLoading || !data) {
    return <Skeleton className="h-96" />;
  }

  const forecast = data.predictive_forecast;
  const hist = data.actual_historical;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Analytics & Predictive Insights</h1>
        <p className="text-sm text-slate-500">
          Historical attendance trends, department absentee rates, and aggregate resource demand forecasting
        </p>
      </div>

      {/* Forecast Card */}
      <Card className="p-5 border-indigo-200 dark:border-indigo-900">
        <div className="flex flex-wrap items-center justify-between gap-2 mb-3">
          <h2 className="text-base font-bold flex items-center gap-2">
            <TrendingUp className="h-5 w-5 text-indigo-600" /> Aggregate Resource Forecast (Statistical Projection)
          </h2>
          <Badge tone={forecast.model_available ? "indigo" : "warning"}>
            {forecast.model_available ? "Linear Trend Active" : "Insufficient Historical Data"}
          </Badge>
        </div>

        {forecast.model_available ? (
          <div className="space-y-4">
            <div className="grid gap-4 sm:grid-cols-4">
              <div className="rounded-xl bg-slate-50 p-3 dark:bg-slate-800">
                <p className="text-xs text-slate-500">Avg Historical Attendance</p>
                <p className="text-xl font-extrabold">{forecast.average_attendance_rate_pct}%</p>
              </div>
              <div className="rounded-xl bg-slate-50 p-3 dark:bg-slate-800">
                <p className="text-xs text-slate-500">Projected Next Session Demand</p>
                <p className="text-xl font-extrabold">{forecast.projected_registered_demand} students</p>
              </div>
              <div className="rounded-xl bg-slate-50 p-3 dark:bg-slate-800">
                <p className="text-xs text-slate-500">Forecast Halls Needed</p>
                <p className="text-xl font-extrabold">{forecast.projected_halls_needed} halls</p>
              </div>
              <div className="rounded-xl bg-slate-50 p-3 dark:bg-slate-800">
                <p className="text-xs text-slate-500">Forecast Invigilators Needed</p>
                <p className="text-xl font-extrabold">{forecast.projected_invigilators_needed} faculty</p>
              </div>
            </div>
            <p className="flex items-center gap-2 text-xs text-slate-500">
              <Info className="h-4 w-4 text-indigo-500 shrink-0" />
              {forecast.method}: {forecast.disclaimer}
            </p>
          </div>
        ) : (
          <p className="text-sm text-slate-500">{forecast.note}</p>
        )}
      </Card>

      <div className="grid gap-6 lg:grid-cols-2">
        <Card className="p-5">
          <h3 className="text-sm font-bold mb-4">Actual Historical Session Attendance Rate (%)</h3>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={hist.sessions.filter((s: any) => s.attendance_rate_pct !== null)}>
                <CartesianGrid strokeDasharray="3 3" strokeOpacity={0.2} />
                <XAxis dataKey="session_code" fontSize={11} />
                <YAxis domain={[0, 100]} fontSize={11} />
                <Tooltip />
                <Legend />
                <Line type="monotone" dataKey="attendance_rate_pct" name="Attendance %" stroke="#10b981" strokeWidth={2.5} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </Card>

        <Card className="p-5">
          <h3 className="text-sm font-bold mb-4">Department-wise Absentee Rate (%)</h3>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={hist.department_absentee_rates}>
                <CartesianGrid strokeDasharray="3 3" strokeOpacity={0.2} />
                <XAxis dataKey="code" fontSize={12} />
                <YAxis fontSize={11} />
                <Tooltip />
                <Bar dataKey="absentee_rate_pct" name="Absentee %" fill="#ef4444" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>
      </div>
    </div>
  );
}
