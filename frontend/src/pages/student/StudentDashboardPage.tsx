import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { Calendar, Grid3X3, Ticket, MessageSquareWarning, BookOpen, Bell } from "lucide-react";
import { api } from "@/services/api";
import { useAuth } from "@/contexts/AuthContext";
import { Badge, Card, Skeleton } from "@/components/ui";

export function StudentDashboardPage() {
  const { user } = useAuth();
  const { data: sessionsData, isLoading: l1 } = useQuery({
    queryKey: ["student-sessions"],
    queryFn: async () => (await api.get("/exam-sessions/?page_size=20")).data,
  });
  const { data: allocsData } = useQuery({
    queryKey: ["student-allocs"],
    queryFn: async () => (await api.get("/seating/?page_size=20")).data,
  });
  const { data: ticketsData } = useQuery({
    queryKey: ["student-tickets"],
    queryFn: async () => (await api.get("/hall-tickets/?page_size=10")).data,
  });
  const { data: announcementsData } = useQuery({
    queryKey: ["announcements"],
    queryFn: async () => (await api.get("/notifications/announcements/?page_size=5")).data,
  });

  if (l1) return <Skeleton className="h-72" />;

  const sessions = sessionsData?.results || [];
  const allocs = allocsData?.results || [];
  const tickets = ticketsData?.results || [];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Welcome, {user?.full_name}</h1>
        <p className="text-sm text-slate-500">Your personalized examination timetable, allocated halls, and digital hall tickets</p>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Link to="/student/timetable">
          <Card className="p-4 hover:border-indigo-400 transition-colors">
            <Calendar className="h-5 w-5 text-blue-900 dark:text-indigo-400 mb-2" />
            <p className="text-xs text-slate-500">Scheduled Exams</p>
            <p className="text-2xl font-extrabold">{sessions.length}</p>
          </Card>
        </Link>
        <Link to="/student/seat-locator">
          <Card className="p-4 hover:border-indigo-400 transition-colors">
            <Grid3X3 className="h-5 w-5 text-indigo-600 mb-2" />
            <p className="text-xs text-slate-500">Allocated Seats</p>
            <p className="text-2xl font-extrabold">{allocs.length}</p>
          </Card>
        </Link>
        <Link to="/student/hall-ticket">
          <Card className="p-4 hover:border-indigo-400 transition-colors">
            <Ticket className="h-5 w-5 text-emerald-600 mb-2" />
            <p className="text-xs text-slate-500">Active Hall Tickets</p>
            <p className="text-2xl font-extrabold">{tickets.filter((t: any) => t.status === "ACTIVE").length}</p>
          </Card>
        </Link>
        <Link to="/student/grievances">
          <Card className="p-4 hover:border-indigo-400 transition-colors">
            <MessageSquareWarning className="h-5 w-5 text-amber-600 mb-2" />
            <p className="text-xs text-slate-500">Support & Grievances</p>
            <p className="text-sm font-bold mt-2 text-indigo-600">Submit / Track →</p>
          </Card>
        </Link>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <Card className="p-5">
          <h2 className="text-base font-bold mb-3 flex items-center gap-2">
            <Grid3X3 className="h-4 w-4 text-indigo-600" /> Upcoming Seat Allocations
          </h2>
          <div className="space-y-2.5 text-sm">
            {allocs.length === 0 && <p className="text-slate-500">No seat allocations published yet.</p>}
            {allocs.slice(0, 5).map((a: any) => (
              <div key={a.id} className="flex items-center justify-between rounded-xl border border-slate-100 p-3 dark:border-slate-800">
                <div>
                  <p className="font-bold">{a.subject_code || "Exam Session"}</p>
                  <p className="text-xs text-slate-500">
                    Hall <strong>{a.hall_id_code}</strong> ({a.room_number}) · Bench <strong>{a.bench_label}</strong>
                  </p>
                </div>
                <Badge tone="indigo">Seat {a.seat_number}</Badge>
              </div>
            ))}
          </div>
        </Card>

        <Card className="p-5">
          <h2 className="text-base font-bold mb-3 flex items-center gap-2">
            <Bell className="h-4 w-4 text-blue-800" /> Institutional Announcements
          </h2>
          <div className="space-y-3 text-sm">
            {(announcementsData?.results || []).map((ann: any) => (
              <div key={ann.id} className="rounded-xl bg-slate-50 p-3 dark:bg-slate-800/60">
                <p className="font-bold">{ann.title}</p>
                <p className="mt-1 text-xs text-slate-600 dark:text-slate-300">{ann.message}</p>
              </div>
            ))}
            <Link to="/student/instructions" className="inline-flex items-center gap-1.5 text-xs font-semibold text-indigo-600 hover:underline">
              <BookOpen className="h-3.5 w-3.5" /> Read Examination Rules & Instructions →
            </Link>
          </div>
        </Card>
      </div>
    </div>
  );
}
