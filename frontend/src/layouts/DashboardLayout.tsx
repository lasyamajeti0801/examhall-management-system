import React, { useEffect, useState } from "react";
import { Link, Outlet, useLocation, useNavigate } from "react-router-dom";
import {
  Activity, AlertTriangle, BarChart3, Bell, BookOpen, Building2, Calendar,
  CheckSquare, ClipboardList, Cpu, FileSpreadsheet, GraduationCap, Grid3X3,
  LayoutDashboard, LogOut, Menu, MessageSquareWarning, Moon, QrCode, Search,
  Settings, ShieldAlert, ShieldCheck, Sun, Ticket, UserCheck, Users, Wrench, X, ChevronLeft
} from "lucide-react";
import { useAuth } from "@/contexts/AuthContext";
import { useTheme } from "@/contexts/ThemeContext";
import { useToast } from "@/contexts/ToastContext";
import { api } from "@/services/api";
import { AssistantWidget } from "@/components/AssistantWidget";

interface NavItem {
  label: string;
  to: string;
  icon: React.ComponentType<{ className?: string }>;
}

export function DashboardLayout() {
  const { user, logout } = useAuth();
  const { dark, toggleTheme } = useTheme();
  const { toast } = useToast();
  const location = useLocation();
  const navigate = useNavigate();
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const [unreadCount, setUnreadCount] = useState(0);
  const [globalSearch, setGlobalSearch] = useState("");

  useEffect(() => {
    api.get("/notifications/unread-count/").then((r) => setUnreadCount(r.data.unread_count || 0)).catch(() => {});
  }, [location.pathname]);

  // WebSocket real-time notification listener
  useEffect(() => {
    const token = localStorage.getItem("examsphere_access_token");
    if (!token) return;
    const protocol = window.location.protocol === "https:" ? "wss" : "ws";
    const wsBase = import.meta.env.VITE_WS_BASE_URL || `${protocol}://${window.location.host}/ws`;
    let ws: WebSocket | null = null;
    try {
      ws = new WebSocket(`${wsBase}/events/?token=${token}`);
      ws.onmessage = (evt) => {
        try {
          const msg = JSON.parse(evt.data);
          if (msg.event === "notification") {
            setUnreadCount((c) => c + 1);
            toast(msg.payload?.title || "New Notification", "info", msg.payload?.message);
          } else if (msg.event === "incident_alert") {
            toast("New Malpractice Incident Reported", "error", `${msg.payload?.incident_type} (${msg.payload?.student})`);
          }
        } catch {
          // ignore
        }
      };
    } catch {
      // ignore if ws unavailable
    }
    return () => ws?.close();
  }, [toast]);

  const role = user?.role;

  const adminNav: NavItem[] = [
    { label: "Dashboard", to: "/admin/dashboard", icon: LayoutDashboard },
    { label: "Institutions & Campuses", to: "/admin/institutions", icon: Building2 },
    { label: "Departments & Subjects", to: "/admin/academics", icon: BookOpen },
    { label: "Students", to: "/admin/students", icon: GraduationCap },
    { label: "Faculty", to: "/admin/faculty", icon: Users },
    { label: "Halls & Layout Designer", to: "/admin/halls", icon: Grid3X3 },
    { label: "Exams & Timetable", to: "/admin/examinations", icon: Calendar },
    { label: "AI Seating Optimization", to: "/admin/optimization", icon: Cpu },
    { label: "Interactive Seating Chart", to: "/admin/seating-chart", icon: CheckSquare },
    { label: "Invigilators & Workload", to: "/admin/invigilation", icon: UserCheck },
    { label: "Hall Tickets", to: "/admin/hall-tickets", icon: Ticket },
    { label: "Live Attendance", to: "/admin/attendance", icon: Activity },
    { label: "Incidents", to: "/admin/incidents", icon: AlertTriangle },
    { label: "Grievances", to: "/admin/grievances", icon: MessageSquareWarning },
    { label: "Emergency Reallocation", to: "/admin/emergency", icon: ShieldAlert },
    { label: "Analytics & Insights", to: "/admin/analytics", icon: BarChart3 },
    { label: "Reports Center", to: "/admin/reports", icon: FileSpreadsheet },
    { label: "Audit Logs", to: "/admin/audit-logs", icon: ShieldCheck },
    { label: "Users & Settings", to: "/admin/settings", icon: Settings },
  ];

  const invigNav: NavItem[] = [
    { label: "Invigilator Dashboard", to: "/invigilator/dashboard", icon: LayoutDashboard },
    { label: "Duty Schedule & Halls", to: "/invigilator/duties", icon: ClipboardList },
    { label: "QR Scanner & Verify", to: "/invigilator/qr-scanner", icon: QrCode },
    { label: "Attendance Marking", to: "/invigilator/attendance", icon: CheckSquare },
    { label: "Incident Reporting", to: "/invigilator/incidents", icon: AlertTriangle },
    { label: "Completion Report", to: "/invigilator/completion", icon: Wrench },
    { label: "Notifications", to: "/notifications", icon: Bell },
  ];

  const studentNav: NavItem[] = [
    { label: "Student Dashboard", to: "/student/dashboard", icon: LayoutDashboard },
    { label: "Exam Timetable", to: "/student/timetable", icon: Calendar },
    { label: "Hall Ticket & QR", to: "/student/hall-ticket", icon: Ticket },
    { label: "Seat Locator", to: "/student/seat-locator", icon: Grid3X3 },
    { label: "Exam Instructions", to: "/student/instructions", icon: BookOpen },
    { label: "Grievances", to: "/student/grievances", icon: MessageSquareWarning },
    { label: "Notifications", to: "/notifications", icon: Bell },
    { label: "Profile & Security", to: "/profile", icon: Settings },
  ];

  const navItems =
    role === "STUDENT" ? studentNav : role === "INVIGILATOR" ? invigNav : adminNav;

  const breadcrumbs = location.pathname.split("/").filter(Boolean);

  const handleGlobalSearch = (e: React.FormEvent) => {
    e.preventDefault();
    if (!globalSearch.trim()) return;
    if (role === "STUDENT") navigate("/student/timetable");
    else if (role === "INVIGILATOR") navigate(`/invigilator/qr-scanner?q=${encodeURIComponent(globalSearch)}`);
    else navigate(`/admin/students?search=${encodeURIComponent(globalSearch)}`);
  };

  return (
    <div className="min-h-screen flex bg-slate-50 dark:bg-slate-950 text-slate-900 dark:text-slate-100">
      {/* Sidebar */}
      <aside
        className={`fixed inset-y-0 left-0 z-40 flex flex-col border-r border-slate-200 bg-blue-950 text-slate-100 transition-all duration-200 dark:border-slate-800 lg:static ${
          collapsed ? "w-18" : "w-64"
        } ${mobileOpen ? "translate-x-0" : "-translate-x-full lg:translate-x-0"} no-print`}
      >
        <div className="flex h-16 items-center justify-between border-b border-blue-900 px-4">
          <Link to="/" className="flex items-center gap-2.5 font-bold tracking-tight text-white">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-indigo-500 text-white shadow">
              <GraduationCap className="h-5 w-5" />
            </div>
            {!collapsed && <span className="text-lg">ExamSphere</span>}
          </Link>
          <button
            onClick={() => setCollapsed((c) => !c)}
            className="hidden lg:flex rounded-lg p-1.5 text-blue-200 hover:bg-blue-900"
            title="Toggle sidebar"
          >
            <ChevronLeft className={`h-4 w-4 transition-transform ${collapsed ? "rotate-180" : ""}`} />
          </button>
          <button onClick={() => setMobileOpen(false)} className="lg:hidden rounded-lg p-1 text-blue-200">
            <X className="h-5 w-5" />
          </button>
        </div>

        <nav className="flex-1 overflow-y-auto px-2.5 py-4 space-y-1">
          {navItems.map((item) => {
            const Icon = item.icon;
            const active = location.pathname === item.to || location.pathname.startsWith(item.to + "/");
            return (
              <Link
                key={item.to}
                to={item.to}
                onClick={() => setMobileOpen(false)}
                title={item.label}
                className={`flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium transition-colors ${
                  active
                    ? "bg-indigo-600 text-white shadow-sm"
                    : "text-blue-100/80 hover:bg-blue-900/70 hover:text-white"
                }`}
              >
                <Icon className="h-4 w-4 shrink-0" />
                {!collapsed && <span className="truncate">{item.label}</span>}
              </Link>
            );
          })}
        </nav>

        <div className="border-t border-blue-900 p-3">
          {!collapsed && (
            <div className="mb-2 rounded-lg bg-blue-900/60 px-3 py-2 text-xs">
              <p className="font-semibold text-white truncate">{user?.full_name}</p>
              <p className="text-blue-300 truncate">{user?.role?.replace("_", " ")}</p>
            </div>
          )}
          <button
            onClick={async () => {
              await logout();
              navigate("/login");
            }}
            className="flex w-full items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium text-rose-200 hover:bg-rose-950/50"
          >
            <LogOut className="h-4 w-4 shrink-0" />
            {!collapsed && <span>Sign Out</span>}
          </button>
        </div>
      </aside>

      {/* Main Content */}
      <div className="flex-1 flex flex-col min-w-0">
        <header className="sticky top-0 z-30 flex h-16 items-center justify-between border-b border-slate-200 bg-white/95 px-4 backdrop-blur dark:border-slate-800 dark:bg-slate-900/95 lg:px-6 no-print">
          <div className="flex items-center gap-3">
            <button onClick={() => setMobileOpen(true)} className="lg:hidden rounded-lg p-2 hover:bg-slate-100 dark:hover:bg-slate-800">
              <Menu className="h-5 w-5" />
            </button>
            <div className="hidden sm:flex items-center gap-1.5 text-xs font-medium text-slate-500">
              <span>ExamSphere</span>
              {breadcrumbs.map((b, i) => (
                <React.Fragment key={i}>
                  <span>/</span>
                  <span className={i === breadcrumbs.length - 1 ? "text-slate-900 dark:text-white font-semibold capitalize" : "capitalize"}>
                    {b.replace(/-/g, " ")}
                  </span>
                </React.Fragment>
              ))}
            </div>
          </div>

          <div className="flex items-center gap-3">
            <form onSubmit={handleGlobalSearch} className="hidden md:flex relative">
              <Search className="absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
              <input
                value={globalSearch}
                onChange={(e) => setGlobalSearch(e.target.value)}
                placeholder="Quick search student, reg no..."
                className="w-60 rounded-lg border border-slate-200 bg-slate-50 pl-9 pr-3 py-1.5 text-sm focus:border-indigo-500 focus:bg-white focus:outline-none dark:border-slate-700 dark:bg-slate-800"
              />
            </form>

            <button
              onClick={toggleTheme}
              className="rounded-lg p-2 text-slate-600 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-slate-800"
              aria-label="Toggle dark mode"
            >
              {dark ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
            </button>

            <Link
              to="/notifications"
              className="relative rounded-lg p-2 text-slate-600 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-slate-800"
              aria-label="Notifications"
            >
              <Bell className="h-4 w-4" />
              {unreadCount > 0 && (
                <span className="absolute -top-0.5 -right-0.5 flex h-4 min-w-4 items-center justify-center rounded-full bg-rose-600 px-1 text-[10px] font-bold text-white">
                  {unreadCount}
                </span>
              )}
            </Link>

            <Link
              to="/profile"
              className="flex items-center gap-2 rounded-lg border border-slate-200 px-2.5 py-1.5 text-xs font-medium hover:bg-slate-50 dark:border-slate-700 dark:hover:bg-slate-800"
            >
              <div className="flex h-6 w-6 items-center justify-center rounded-full bg-blue-900 text-white font-bold">
                {user?.full_name?.[0] || "U"}
              </div>
              <span className="hidden sm:inline max-w-[130px] truncate">{user?.full_name}</span>
            </Link>
          </div>
        </header>

        <main className="flex-1 p-4 lg:p-6">
          <Outlet />
        </main>
      </div>

      <AssistantWidget />
    </div>
  );
}
