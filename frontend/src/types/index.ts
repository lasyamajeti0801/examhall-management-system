export type UserRole = "SUPER_ADMIN" | "EXAM_ADMIN" | "HOD" | "INVIGILATOR" | "STUDENT";

export interface User {
  id: string;
  email: string;
  full_name: string;
  role: UserRole;
  institution: string | null;
  institution_name?: string;
  campus: string | null;
  campus_name?: string;
  department: string | null;
  department_name?: string;
  phone: string;
  is_active: boolean;
  is_email_verified: boolean;
  is_2fa_enabled: boolean;
  last_login?: string;
}

export interface PaginatedResponse<T> {
  count: number;
  next: string | null;
  previous: string | null;
  results: T[];
}

export interface DashboardKPIs {
  total_students: number;
  total_faculty: number;
  total_departments: number;
  total_halls: number;
  total_available_seats: number;
  upcoming_exams: number;
  ongoing_exams: number;
  completed_exams: number;
  allocated_students: number;
  unallocated_students: number;
  available_invigilators: number;
  assigned_invigilators: number;
  present_students: number;
  absent_students: number;
  hall_utilization_percentage: number;
  seating_conflicts: number;
  examination_incidents: number;
  open_grievances: number;
}

export interface DashboardData {
  kpis: DashboardKPIs;
  charts: {
    department_distribution: Array<{ code: string; name: string; students_count: number }>;
    hall_occupancy: Array<{ hall_id: string; name: string; available_capacity: number; allocated: number }>;
    attendance_breakdown: Array<{ status: string; count: number }>;
    faculty_workload: Array<{ full_name: string; department__code: string; duties: number; max_weekly_workload: number }>;
    daily_activity: Array<{ exam_date: string; sessions_count: number; total_capacity: number }>;
    optimization_performance: Array<{
      strategy: string;
      utilization_percentage: number;
      same_subject_adjacency_violations: number;
      execution_time_ms: number;
      created_at: string;
    }>;
    completion_trends: Array<{ status: string; count: number }>;
  };
  recent_activities: Array<{
    id: string;
    action: string;
    resource_type: string;
    resource_id: string;
    actor__full_name: string;
    created_at: string;
  }>;
  upcoming_deadlines: Array<{
    id: string;
    session_code: string;
    title: string;
    exam_date: string;
    start_time: string;
    status: string;
  }>;
}

export interface AllocationRun {
  id: string;
  exam_session: string;
  session_code: string;
  strategy: string;
  status: string;
  solver_status: string;
  total_students: number;
  allocated_count: number;
  unallocated_count: number;
  halls_utilized: number;
  total_available_seats: number;
  vacant_seats: number;
  utilization_percentage: number;
  same_subject_adjacency_violations: number;
  constraint_violations: number;
  objective_score: number;
  execution_time_ms: number;
  diagnostics_json: Record<string, any>;
  created_at: string;
}

export interface SeatingAllocation {
  id: string;
  exam_session: string;
  student: string;
  student_name: string;
  registration_number: string;
  department_code: string;
  department_name: string;
  section_name: string;
  requires_accessible_seat: boolean;
  hall: string;
  hall_id_code: string;
  hall_name: string;
  room_number: string;
  bench: string;
  bench_label: string;
  seat: string;
  seat_number: string;
  seat_label: string;
  seat_type: string;
  row_index: number;
  col_index: number;
  position_in_bench: number;
  subject_code: string;
  is_manual_override: boolean;
  override_reason: string;
}
