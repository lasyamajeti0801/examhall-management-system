import datetime
import numpy as np
from django.db.models import Count, Q, Sum
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.academics.models import Department
from apps.attendance.models import Attendance
from apps.audit.models import AuditLog
from apps.core.permissions import IsStaffMember, RoleChoices
from apps.examinations.models import Examination, ExaminationRegistration, ExamSession
from apps.faculty.models import Faculty
from apps.grievances.models import Grievance
from apps.halls.models import ExaminationHall
from apps.incidents.models import MalpracticeIncident
from apps.invigilation.models import InvigilatorAssignment
from apps.seating.models import AllocationRun, SeatingAllocation
from apps.students.models import Student


def _inst_filter(user, request):
    if user.role == RoleChoices.SUPER_ADMIN:
        inst_id = request.query_params.get("institution")
        return {"institution_id": inst_id} if inst_id else {}
    if not user.institution_id:
        return {"institution_id": None}
    return {"institution_id": user.institution_id}


class DashboardSummaryView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        f = _inst_filter(request.user, request)
        today = datetime.date.today()

        total_students = Student.objects.filter(**f).count()
        total_faculty = Faculty.objects.filter(**f).count()
        total_departments = Department.objects.filter(**f).count()
        halls_qs = ExaminationHall.objects.filter(**f)
        total_halls = halls_qs.count()
        total_available_seats = halls_qs.filter(status=ExaminationHall.HallStatus.ACTIVE).aggregate(
            s=Sum("available_capacity")
        )["s"] or 0

        sessions_qs = ExamSession.objects.filter(**f)
        upcoming_exams = sessions_qs.filter(exam_date__gt=today).exclude(status=ExamSession.Status.CANCELLED).count()
        ongoing_exams = sessions_qs.filter(
            Q(status=ExamSession.Status.ONGOING) | Q(exam_date=today, status=ExamSession.Status.PUBLISHED)
        ).count()
        completed_exams = sessions_qs.filter(status=ExamSession.Status.COMPLETED).count()

        registered_students = (
            ExaminationRegistration.objects.filter(**f, is_eligible=True, is_approved=True)
            .values("student_id")
            .distinct()
            .count()
        )
        allocated_students = (
            SeatingAllocation.objects.filter(**f, is_active=True).values("student_id").distinct().count()
        )
        unallocated_students = max(0, registered_students - allocated_students)

        assigned_invigilators = (
            InvigilatorAssignment.objects.filter(**f, status__in=["ASSIGNED", "ACCEPTED"])
            .values("faculty_id")
            .distinct()
            .count()
        )
        available_invigilators = Faculty.objects.filter(**f, is_available=True).count()

        att_agg = Attendance.objects.filter(**f).aggregate(
            present=Count("id", filter=Q(status__in=["PRESENT", "LATE"])),
            absent=Count("id", filter=Q(status="ABSENT")),
        )

        # Hall utilization across active seating allocations
        total_active_allocs = SeatingAllocation.objects.filter(**f, is_active=True).count()
        latest_run = AllocationRun.objects.filter(**f).order_by("-created_at").first()
        hall_util_pct = latest_run.utilization_percentage if latest_run else (
            round(total_active_allocs / total_available_seats * 100.0, 2) if total_available_seats else 0.0
        )

        incidents_count = MalpracticeIncident.objects.filter(**f).count()
        open_grievances = Grievance.objects.filter(**f, status__in=["OPEN", "IN_PROGRESS"]).count()
        seating_conflicts = latest_run.constraint_violations if latest_run else 0

        # Chart 1: Department-wise student distribution
        dept_dist = list(
            Department.objects.filter(**f)
            .annotate(students_count=Count("students"))
            .values("code", "name", "students_count")
            .order_by("-students_count")
        )

        # Chart 2: Hall occupancy
        hall_occ = list(
            halls_qs.annotate(
                allocated=Count("seating_allocations", filter=Q(seating_allocations__is_active=True))
            )
            .values("hall_id", "name", "available_capacity", "allocated")
            .order_by("hall_id")[:12]
        )

        # Chart 3: Attendance breakdown
        attendance_chart = list(
            Attendance.objects.filter(**f).values("status").annotate(count=Count("id")).order_by("status")
        )

        # Chart 4: Faculty workload distribution
        faculty_workload = list(
            Faculty.objects.filter(**f)
            .annotate(duties=Count("invigilation_assignments", filter=Q(invigilation_assignments__status__in=["ASSIGNED", "ACCEPTED", "COMPLETED"])))
            .values("full_name", "department__code", "duties", "max_weekly_workload")
            .order_by("-duties")[:10]
        )

        # Chart 5: Daily examination activity
        daily_activity = list(
            sessions_qs.values("exam_date")
            .annotate(sessions_count=Count("id"), total_capacity=Sum("required_capacity"))
            .order_by("exam_date")[:14]
        )

        # Chart 6: Optimization performance runs
        opt_perf = list(
            AllocationRun.objects.filter(**f)
            .values("strategy", "utilization_percentage", "same_subject_adjacency_violations", "execution_time_ms", "created_at")
            .order_by("-created_at")[:10]
        )

        # Chart 7: Exam status breakdown
        exam_status_trends = list(
            sessions_qs.values("status").annotate(count=Count("id")).order_by("status")
        )

        recent_activities = list(
            AuditLog.objects.filter(**({"institution_id": f["institution_id"]} if "institution_id" in f and f["institution_id"] else {}))
            .values("id", "action", "resource_type", "resource_id", "actor__full_name", "created_at")
            .order_by("-created_at")[:8]
        )

        upcoming_deadlines = list(
            sessions_qs.filter(exam_date__gte=today)
            .values("id", "session_code", "title", "exam_date", "start_time", "status")
            .order_by("exam_date", "start_time")[:6]
        )

        return Response({
            "kpis": {
                "total_students": total_students,
                "total_faculty": total_faculty,
                "total_departments": total_departments,
                "total_halls": total_halls,
                "total_available_seats": total_available_seats,
                "upcoming_exams": upcoming_exams,
                "ongoing_exams": ongoing_exams,
                "completed_exams": completed_exams,
                "allocated_students": allocated_students,
                "unallocated_students": unallocated_students,
                "available_invigilators": available_invigilators,
                "assigned_invigilators": assigned_invigilators,
                "present_students": att_agg["present"],
                "absent_students": att_agg["absent"],
                "hall_utilization_percentage": hall_util_pct,
                "seating_conflicts": seating_conflicts,
                "examination_incidents": incidents_count,
                "open_grievances": open_grievances,
            },
            "charts": {
                "department_distribution": dept_dist,
                "hall_occupancy": hall_occ,
                "attendance_breakdown": attendance_chart,
                "faculty_workload": faculty_workload,
                "daily_activity": daily_activity,
                "optimization_performance": opt_perf,
                "completion_trends": exam_status_trends,
            },
            "recent_activities": recent_activities,
            "upcoming_deadlines": upcoming_deadlines,
        })


class PredictiveInsightsView(APIView):
    """
    Aggregate historical analytics & linear demand forecasting.
    Strictly distinguishes actual historical statistics from model forecasts and never fabricates accuracy.
    """
    permission_classes = [IsStaffMember]

    def get(self, request):
        f = _inst_filter(request.user, request)
        sessions = list(
            ExamSession.objects.filter(**f)
            .annotate(
                reg_count=Count("registrations", distinct=True),
                present_count=Count("attendances", filter=Q(attendances__status__in=["PRESENT", "LATE"]), distinct=True),
                absent_count=Count("attendances", filter=Q(attendances__status="ABSENT"), distinct=True),
            )
            .order_by("exam_date")
        )

        dept_absentee = list(
            Department.objects.filter(**f)
            .annotate(
                total_att=Count("students__attendances"),
                absent_att=Count("students__attendances", filter=Q(students__attendances__status="ABSENT")),
            )
            .values("code", "name", "total_att", "absent_att")
        )
        for d in dept_absentee:
            d["absentee_rate_pct"] = round(d["absent_att"] / d["total_att"] * 100.0, 2) if d["total_att"] else 0.0

        historical_points = []
        for idx, s in enumerate(sessions):
            total_att = s.present_count + s.absent_count
            att_rate = round(s.present_count / total_att * 100.0, 2) if total_att else None
            historical_points.append({
                "index": idx + 1,
                "session_code": s.session_code,
                "exam_date": str(s.exam_date),
                "registered": s.reg_count,
                "present": s.present_count,
                "absent": s.absent_count,
                "attendance_rate_pct": att_rate,
            })

        forecast = {
            "model_available": False,
            "note": "Insufficient historical attendance sessions (minimum 3 sessions with recorded attendance required for linear trend forecasting).",
            "projected_next_demand": None,
            "projected_halls_needed": None,
            "projected_invigilators_needed": None,
        }

        att_sessions = [p for p in historical_points if p["attendance_rate_pct"] is not None]
        if len(att_sessions) >= 3:
            xs = np.array([p["index"] for p in att_sessions], dtype=float)
            ys = np.array([p["registered"] for p in att_sessions], dtype=float)
            rates = np.array([p["attendance_rate_pct"] for p in att_sessions], dtype=float)
            slope, intercept = np.polyfit(xs, ys, 1)
            next_idx = float(len(sessions) + 1)
            proj_reg = max(0, int(round(slope * next_idx + intercept)))
            avg_rate = round(float(rates.mean()), 2)
            avg_hall_cap = 60
            forecast = {
                "model_available": True,
                "method": "Ordinary Least Squares Linear Trend (Historical Aggregate Only)",
                "historical_sessions_used": len(att_sessions),
                "average_attendance_rate_pct": avg_rate,
                "projected_registered_demand": proj_reg,
                "projected_expected_attendees": int(round(proj_reg * (avg_rate / 100.0))),
                "projected_halls_needed": max(1, (proj_reg + avg_hall_cap - 1) // avg_hall_cap),
                "projected_invigilators_needed": max(2, ((proj_reg + avg_hall_cap - 1) // avg_hall_cap) * 2),
                "disclaimer": "Forecasts are statistical estimates from historical aggregate session counts and are clearly separated from actual DB records.",
            }

        incident_stats = list(
            MalpracticeIncident.objects.filter(**f).values("incident_type", "status").annotate(count=Count("id"))
        )

        return Response({
            "actual_historical": {
                "sessions": historical_points,
                "department_absentee_rates": dept_absentee,
                "incident_statistics": incident_stats,
            },
            "predictive_forecast": forecast,
        })
