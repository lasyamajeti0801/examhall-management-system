import React from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { AuthProvider, getDashboardRouteForRole, useAuth } from "@/contexts/AuthContext";
import { ThemeProvider } from "@/contexts/ThemeContext";
import { ToastProvider } from "@/contexts/ToastContext";
import { DashboardLayout } from "@/layouts/DashboardLayout";
import { UserRole } from "@/types";

import { LandingPage } from "@/pages/public/LandingPage";
import { LoginPage } from "@/pages/public/LoginPage";
import { ForgotPasswordPage } from "@/pages/public/ForgotPasswordPage";
import { ResetPasswordPage } from "@/pages/public/ResetPasswordPage";
import { VerifyTicketPublicPage } from "@/pages/public/VerifyTicketPublicPage";

import { AdminDashboardPage } from "@/pages/admin/AdminDashboardPage";
import { InstitutionsPage } from "@/pages/admin/InstitutionsPage";
import { AcademicsPage } from "@/pages/admin/AcademicsPage";
import { StudentsPage } from "@/pages/admin/StudentsPage";
import { FacultyPage } from "@/pages/admin/FacultyPage";
import { HallsPage } from "@/pages/admin/HallsPage";
import { ExaminationsPage } from "@/pages/admin/ExaminationsPage";
import { OptimizationPage } from "@/pages/admin/OptimizationPage";
import { SeatingChartPage } from "@/pages/admin/SeatingChartPage";
import { InvigilationPage } from "@/pages/admin/InvigilationPage";
import { HallTicketsPage } from "@/pages/admin/HallTicketsPage";
import { AttendanceAdminPage } from "@/pages/admin/AttendanceAdminPage";
import { IncidentsPage } from "@/pages/admin/IncidentsPage";
import { GrievancesAdminPage } from "@/pages/admin/GrievancesAdminPage";
import { EmergencyPage } from "@/pages/admin/EmergencyPage";
import { AnalyticsPage } from "@/pages/admin/AnalyticsPage";
import { ReportsPage } from "@/pages/admin/ReportsPage";
import { AuditLogsPage } from "@/pages/admin/AuditLogsPage";
import { SettingsPage } from "@/pages/admin/SettingsPage";

import { StudentDashboardPage } from "@/pages/student/StudentDashboardPage";
import {
  StudentGrievancesPage,
  StudentHallTicketPage,
  StudentInstructionsPage,
  StudentSeatLocatorPage,
  StudentTimetablePage,
} from "@/pages/student/StudentPages";

import {
  InvigilatorAttendancePage,
  InvigilatorCompletionPage,
  InvigilatorDashboardPage,
  InvigilatorIncidentPage,
  QRScannerPage,
} from "@/pages/invigilator/InvigilatorPages";

import { NotificationsPage, ProfilePage } from "@/pages/SharedPages";

const queryClient = new QueryClient({
  defaultOptions: { queries: { retry: 1, staleTime: 15000 } },
});

function ProtectedRoute({ children, allowedRoles }: { children: React.ReactNode; allowedRoles?: UserRole[] }) {
  const { user, loading } = useAuth();
  if (loading) return <div className="p-8 text-center text-sm">Loading ExamSphere...</div>;
  if (!user) return <Navigate to="/login" replace />;
  if (allowedRoles && !allowedRoles.includes(user.role)) {
    return <Navigate to={getDashboardRouteForRole(user.role)} replace />;
  }
  return <>{children}</>;
}

export default function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <ThemeProvider>
        <ToastProvider>
          <AuthProvider>
            <BrowserRouter>
              <Routes>
                {/* Public Routes */}
                <Route path="/" element={<LandingPage />} />
                <Route path="/login" element={<LoginPage />} />
                <Route path="/forgot-password" element={<ForgotPasswordPage />} />
                <Route path="/reset-password" element={<ResetPasswordPage />} />
                <Route path="/verify-ticket" element={<VerifyTicketPublicPage />} />

                {/* Protected Authenticated Routes */}
                <Route
                  element={
                    <ProtectedRoute>
                      <DashboardLayout />
                    </ProtectedRoute>
                  }
                >
                  {/* Admin / HOD */}
                  <Route path="/admin/dashboard" element={<ProtectedRoute allowedRoles={["SUPER_ADMIN", "EXAM_ADMIN", "HOD"]}><AdminDashboardPage /></ProtectedRoute>} />
                  <Route path="/admin/institutions" element={<ProtectedRoute allowedRoles={["SUPER_ADMIN", "EXAM_ADMIN"]}><InstitutionsPage /></ProtectedRoute>} />
                  <Route path="/admin/academics" element={<ProtectedRoute allowedRoles={["SUPER_ADMIN", "EXAM_ADMIN", "HOD"]}><AcademicsPage /></ProtectedRoute>} />
                  <Route path="/admin/students" element={<ProtectedRoute allowedRoles={["SUPER_ADMIN", "EXAM_ADMIN", "HOD"]}><StudentsPage /></ProtectedRoute>} />
                  <Route path="/admin/faculty" element={<ProtectedRoute allowedRoles={["SUPER_ADMIN", "EXAM_ADMIN", "HOD"]}><FacultyPage /></ProtectedRoute>} />
                  <Route path="/admin/halls" element={<ProtectedRoute allowedRoles={["SUPER_ADMIN", "EXAM_ADMIN"]}><HallsPage /></ProtectedRoute>} />
                  <Route path="/admin/examinations" element={<ProtectedRoute allowedRoles={["SUPER_ADMIN", "EXAM_ADMIN", "HOD"]}><ExaminationsPage /></ProtectedRoute>} />
                  <Route path="/admin/optimization" element={<ProtectedRoute allowedRoles={["SUPER_ADMIN", "EXAM_ADMIN"]}><OptimizationPage /></ProtectedRoute>} />
                  <Route path="/admin/seating-chart" element={<ProtectedRoute allowedRoles={["SUPER_ADMIN", "EXAM_ADMIN", "HOD"]}><SeatingChartPage /></ProtectedRoute>} />
                  <Route path="/admin/invigilation" element={<ProtectedRoute allowedRoles={["SUPER_ADMIN", "EXAM_ADMIN", "HOD"]}><InvigilationPage /></ProtectedRoute>} />
                  <Route path="/admin/hall-tickets" element={<ProtectedRoute allowedRoles={["SUPER_ADMIN", "EXAM_ADMIN"]}><HallTicketsPage /></ProtectedRoute>} />
                  <Route path="/admin/attendance" element={<ProtectedRoute allowedRoles={["SUPER_ADMIN", "EXAM_ADMIN", "HOD"]}><AttendanceAdminPage /></ProtectedRoute>} />
                  <Route path="/admin/incidents" element={<ProtectedRoute allowedRoles={["SUPER_ADMIN", "EXAM_ADMIN", "HOD"]}><IncidentsPage /></ProtectedRoute>} />
                  <Route path="/admin/grievances" element={<ProtectedRoute allowedRoles={["SUPER_ADMIN", "EXAM_ADMIN"]}><GrievancesAdminPage /></ProtectedRoute>} />
                  <Route path="/admin/emergency" element={<ProtectedRoute allowedRoles={["SUPER_ADMIN", "EXAM_ADMIN"]}><EmergencyPage /></ProtectedRoute>} />
                  <Route path="/admin/analytics" element={<ProtectedRoute allowedRoles={["SUPER_ADMIN", "EXAM_ADMIN", "HOD"]}><AnalyticsPage /></ProtectedRoute>} />
                  <Route path="/admin/reports" element={<ProtectedRoute allowedRoles={["SUPER_ADMIN", "EXAM_ADMIN", "HOD"]}><ReportsPage /></ProtectedRoute>} />
                  <Route path="/admin/audit-logs" element={<ProtectedRoute allowedRoles={["SUPER_ADMIN", "EXAM_ADMIN"]}><AuditLogsPage /></ProtectedRoute>} />
                  <Route path="/admin/settings" element={<ProtectedRoute allowedRoles={["SUPER_ADMIN", "EXAM_ADMIN"]}><SettingsPage /></ProtectedRoute>} />

                  {/* Invigilator */}
                  <Route path="/invigilator/dashboard" element={<ProtectedRoute allowedRoles={["INVIGILATOR", "SUPER_ADMIN", "EXAM_ADMIN"]}><InvigilatorDashboardPage /></ProtectedRoute>} />
                  <Route path="/invigilator/duties" element={<ProtectedRoute allowedRoles={["INVIGILATOR", "SUPER_ADMIN", "EXAM_ADMIN"]}><InvigilatorDashboardPage /></ProtectedRoute>} />
                  <Route path="/invigilator/qr-scanner" element={<ProtectedRoute allowedRoles={["INVIGILATOR", "SUPER_ADMIN", "EXAM_ADMIN"]}><QRScannerPage /></ProtectedRoute>} />
                  <Route path="/invigilator/attendance" element={<ProtectedRoute allowedRoles={["INVIGILATOR", "SUPER_ADMIN", "EXAM_ADMIN"]}><InvigilatorAttendancePage /></ProtectedRoute>} />
                  <Route path="/invigilator/incidents" element={<ProtectedRoute allowedRoles={["INVIGILATOR", "SUPER_ADMIN", "EXAM_ADMIN"]}><InvigilatorIncidentPage /></ProtectedRoute>} />
                  <Route path="/invigilator/completion" element={<ProtectedRoute allowedRoles={["INVIGILATOR", "SUPER_ADMIN", "EXAM_ADMIN"]}><InvigilatorCompletionPage /></ProtectedRoute>} />

                  {/* Student */}
                  <Route path="/student/dashboard" element={<ProtectedRoute allowedRoles={["STUDENT"]}><StudentDashboardPage /></ProtectedRoute>} />
                  <Route path="/student/timetable" element={<ProtectedRoute allowedRoles={["STUDENT"]}><StudentTimetablePage /></ProtectedRoute>} />
                  <Route path="/student/hall-ticket" element={<ProtectedRoute allowedRoles={["STUDENT"]}><StudentHallTicketPage /></ProtectedRoute>} />
                  <Route path="/student/seat-locator" element={<ProtectedRoute allowedRoles={["STUDENT"]}><StudentSeatLocatorPage /></ProtectedRoute>} />
                  <Route path="/student/instructions" element={<ProtectedRoute allowedRoles={["STUDENT"]}><StudentInstructionsPage /></ProtectedRoute>} />
                  <Route path="/student/grievances" element={<ProtectedRoute allowedRoles={["STUDENT"]}><StudentGrievancesPage /></ProtectedRoute>} />

                  {/* Shared */}
                  <Route path="/notifications" element={<NotificationsPage />} />
                  <Route path="/profile" element={<ProfilePage />} />
                </Route>

                <Route path="*" element={<Navigate to="/" replace />} />
              </Routes>
            </BrowserRouter>
          </AuthProvider>
        </ToastProvider>
      </ThemeProvider>
    </QueryClientProvider>
  );
}
