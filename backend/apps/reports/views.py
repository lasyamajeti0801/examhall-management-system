import csv
import io
import openpyxl
from django.db.models import Count, Q
from django.http import HttpResponse
from django.utils import timezone
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.attendance.models import Attendance
from apps.audit.models import AuditLog
from apps.core.permissions import IsAdminOrHOD, RoleChoices
from apps.examinations.models import ExaminationRegistration, ExamSession
from apps.faculty.models import Faculty
from apps.halls.models import ExaminationHall
from apps.incidents.models import ExaminationCompletionReport, MalpracticeIncident
from apps.invigilation.models import InvigilatorAssignment
from apps.seating.models import AllocationRun, SeatingAllocation
from apps.students.models import Student

REPORT_TYPES = [
    {"id": "master_timetable", "name": "Master Examination Timetable", "description": "Complete exam timetable across sessions"},
    {"id": "department_timetable", "name": "Department-wise Timetable", "description": "Timetable filtered by department"},
    {"id": "student_schedule", "name": "Student-wise Examination Schedule", "description": "Individual student exam registrations"},
    {"id": "hall_seating", "name": "Hall-wise Seating Arrangement", "description": "Detailed bench & seat chart per hall"},
    {"id": "consolidated_seating", "name": "Consolidated Seating Allocation", "description": "All active seating assignments"},
    {"id": "student_attendance", "name": "Student Attendance Report", "description": "Recorded exam attendance"},
    {"id": "absentee_report", "name": "Absentee Report", "description": "Students marked absent"},
    {"id": "faculty_invigilation", "name": "Faculty Invigilation Schedule", "description": "Assigned duties by session & hall"},
    {"id": "faculty_workload", "name": "Faculty Workload Report", "description": "Total duties vs workload caps"},
    {"id": "hall_utilization", "name": "Hall Utilization Report", "description": "Hall capacity vs allocated seats"},
    {"id": "incident_report", "name": "Examination Incident Report", "description": "Malpractice & incident logs"},
    {"id": "completion_report", "name": "Examination Completion Report", "description": "Submitted hall completion summaries"},
    {"id": "student_eligibility", "name": "Student Eligibility Report", "description": "Eligible vs ineligible students"},
    {"id": "optimization_performance", "name": "Optimization Performance Report", "description": "Solver metrics & adjacency violations"},
    {"id": "audit_report", "name": "Administrative Audit Report", "description": "Security & administrative audit logs"},
]


def _build_report_dataset(report_type: str, user, params: dict) -> tuple[str, list[str], list[list]]:
    inst_filter = {} if user.role == RoleChoices.SUPER_ADMIN else {"institution_id": user.institution_id}
    dept_id = params.get("department")
    exam_id = params.get("examination")
    session_id = params.get("exam_session")
    hall_id = params.get("hall")
    date_from = params.get("date_from")
    date_to = params.get("date_to")

    if report_type in ("master_timetable", "department_timetable"):
        qs = ExamSession.objects.select_related("examination", "subject", "subject__department").filter(**inst_filter)
        if exam_id:
            qs = qs.filter(examination_id=exam_id)
        if dept_id:
            qs = qs.filter(subject__department_id=dept_id)
        if date_from:
            qs = qs.filter(exam_date__gte=date_from)
        if date_to:
            qs = qs.filter(exam_date__lte=date_to)
        headers = ["Session Code", "Date", "Start", "End", "Subject Code", "Subject Name", "Department", "Status"]
        rows = [
            [
                s.session_code, str(s.exam_date), s.start_time.strftime("%H:%M"), s.end_time.strftime("%H:%M"),
                s.subject.code if s.subject else "-", s.subject.name if s.subject else s.title,
                s.subject.department.code if s.subject else "-", s.status,
            ]
            for s in qs.order_by("exam_date", "start_time")[:1000]
        ]
        return "Examination Timetable Report", headers, rows

    if report_type == "student_schedule":
        qs = ExaminationRegistration.objects.select_related("student", "student__department", "exam_session", "subject").filter(**inst_filter)
        if session_id:
            qs = qs.filter(exam_session_id=session_id)
        if dept_id:
            qs = qs.filter(student__department_id=dept_id)
        headers = ["Reg No", "Student Name", "Dept", "Session", "Date", "Time", "Subject", "Eligible"]
        rows = [
            [
                r.student.registration_number, r.student.full_name, r.student.department.code,
                r.exam_session.session_code, str(r.exam_session.exam_date),
                r.exam_session.start_time.strftime("%H:%M"),
                r.subject.code if r.subject else "-", "Yes" if r.is_eligible else "No",
            ]
            for r in qs[:1000]
        ]
        return "Student-wise Examination Schedule", headers, rows

    if report_type in ("hall_seating", "consolidated_seating"):
        qs = SeatingAllocation.objects.select_related("exam_session", "hall", "bench", "seat", "student", "student__department", "subject").filter(**inst_filter, is_active=True)
        if session_id:
            qs = qs.filter(exam_session_id=session_id)
        if hall_id:
            qs = qs.filter(hall_id=hall_id)
        headers = ["Session", "Hall", "Room", "Bench", "Seat", "Reg No", "Student Name", "Dept", "Subject"]
        rows = [
            [
                a.exam_session.session_code, a.hall.hall_id, a.hall.room_number, a.bench.label,
                a.seat.seat_number, a.student.registration_number, a.student.full_name,
                a.student.department.code, a.subject.code if a.subject else "-",
            ]
            for a in qs[:1500]
        ]
        return "Seating Allocation Report", headers, rows

    if report_type in ("student_attendance", "absentee_report"):
        qs = Attendance.objects.select_related("exam_session", "student", "student__department", "hall", "seat").filter(**inst_filter)
        if report_type == "absentee_report":
            qs = qs.filter(status=Attendance.Status.ABSENT)
        if session_id:
            qs = qs.filter(exam_session_id=session_id)
        if hall_id:
            qs = qs.filter(hall_id=hall_id)
        if dept_id:
            qs = qs.filter(student__department_id=dept_id)
        headers = ["Session", "Reg No", "Student Name", "Dept", "Hall", "Seat", "Status", "Marked Via", "Marked At"]
        rows = [
            [
                a.exam_session.session_code, a.student.registration_number, a.student.full_name,
                a.student.department.code, a.hall.hall_id if a.hall else "-", a.seat.seat_number if a.seat else "-",
                a.status, a.marked_via, a.marked_at.strftime("%Y-%m-%d %H:%M"),
            ]
            for a in qs[:1500]
        ]
        title = "Absentee Report" if report_type == "absentee_report" else "Student Attendance Report"
        return title, headers, rows

    if report_type == "faculty_invigilation":
        qs = InvigilatorAssignment.objects.select_related("exam_session", "hall", "faculty", "faculty__department").filter(**inst_filter)
        if session_id:
            qs = qs.filter(exam_session_id=session_id)
        headers = ["Date", "Time", "Session", "Hall", "Faculty ID", "Faculty Name", "Dept", "Role", "Status"]
        rows = [
            [
                str(i.exam_session.exam_date), i.exam_session.start_time.strftime("%H:%M"),
                i.exam_session.session_code, i.hall.hall_id, i.faculty.faculty_id,
                i.faculty.full_name, i.faculty.department.code, i.role, i.status,
            ]
            for i in qs[:1000]
        ]
        return "Faculty Invigilation Schedule", headers, rows

    if report_type == "faculty_workload":
        qs = Faculty.objects.select_related("department").filter(**inst_filter).annotate(
            duties=Count("invigilation_assignments", filter=Q(invigilation_assignments__status__in=["ASSIGNED", "ACCEPTED", "COMPLETED"]))
        )
        headers = ["Faculty ID", "Name", "Department", "Designation", "Assigned Duties", "Max Daily", "Max Weekly"]
        rows = [
            [f.faculty_id, f.full_name, f.department.code, f.designation, f.duties, f.max_daily_workload, f.max_weekly_workload]
            for f in qs[:1000]
        ]
        return "Faculty Workload Report", headers, rows

    if report_type == "hall_utilization":
        qs = ExaminationHall.objects.select_related("building").filter(**inst_filter).annotate(
            allocated=Count("seating_allocations", filter=Q(seating_allocations__is_active=True))
        )
        headers = ["Hall ID", "Name", "Building", "Room", "Max Cap", "Available Cap", "Allocated", "Utilization %", "Status"]
        rows = [
            [
                h.hall_id, h.name, h.building.code, h.room_number, h.max_capacity,
                h.available_capacity, h.allocated,
                f"{round(h.allocated / h.available_capacity * 100, 1) if h.available_capacity else 0}%",
                h.status,
            ]
            for h in qs[:500]
        ]
        return "Hall Utilization Report", headers, rows

    if report_type == "incident_report":
        qs = MalpracticeIncident.objects.select_related("exam_session", "student", "hall", "reported_by").filter(**inst_filter)
        headers = ["Timestamp", "Session", "Reg No", "Student", "Hall", "Type", "Status", "Reported By"]
        rows = [
            [
                m.incident_timestamp.strftime("%Y-%m-%d %H:%M"), m.exam_session.session_code,
                m.student.registration_number, m.student.full_name, m.hall.hall_id if m.hall else "-",
                m.incident_type, m.status, m.reported_by.full_name if m.reported_by else "-",
            ]
            for m in qs[:1000]
        ]
        return "Examination Incident Report", headers, rows

    if report_type == "completion_report":
        qs = ExaminationCompletionReport.objects.select_related("exam_session", "hall", "submitted_by").filter(**inst_filter)
        headers = ["Session", "Hall", "Expected", "Present", "Absent", "Scripts", "Incidents", "Emergency", "Submitted By"]
        rows = [
            [
                c.exam_session.session_code, c.hall.hall_id, c.total_expected, c.total_present,
                c.total_absent, c.answer_scripts_collected, c.incidents_count,
                "YES" if c.emergency_assistance_requested else "NO",
                c.submitted_by.full_name if c.submitted_by else "-",
            ]
            for c in qs[:1000]
        ]
        return "Examination Completion Report", headers, rows

    if report_type == "student_eligibility":
        qs = Student.objects.select_related("department").filter(**inst_filter)
        if dept_id:
            qs = qs.filter(department_id=dept_id)
        headers = ["Reg No", "Name", "Department", "Semester", "Eligible", "Accessible Seat", "Remarks"]
        rows = [
            [
                s.registration_number, s.full_name, s.department.code, s.semester_number,
                "Yes" if s.is_eligible else "No", "Yes" if s.requires_accessible_seat else "No", s.eligibility_remarks,
            ]
            for s in qs[:1500]
        ]
        return "Student Eligibility Report", headers, rows

    if report_type == "optimization_performance":
        qs = AllocationRun.objects.select_related("exam_session").filter(**inst_filter)
        headers = ["Session", "Strategy", "Status", "Students", "Allocated", "Halls", "Util %", "Same-Subj Adj", "Time (ms)"]
        rows = [
            [
                r.exam_session.session_code, r.strategy, r.status, r.total_students,
                r.allocated_count, r.halls_utilized, r.utilization_percentage,
                r.same_subject_adjacency_violations, r.execution_time_ms,
            ]
            for r in qs[:500]
        ]
        return "Optimization Performance Report", headers, rows

    if report_type == "audit_report":
        qs = AuditLog.objects.select_related("actor").filter(**inst_filter)
        headers = ["Timestamp", "Actor", "Action", "Resource Type", "Resource ID", "IP Address"]
        rows = [
            [
                a.created_at.strftime("%Y-%m-%d %H:%M:%S"),
                a.actor.email if a.actor else "System",
                a.action, a.resource_type, a.resource_id, a.ip_address or "-",
            ]
            for a in qs[:1000]
        ]
        return "Administrative Audit Report", headers, rows

    raise ValueError(f"Unsupported report type: {report_type}")


class ReportsCatalogView(APIView):
    permission_classes = [IsAdminOrHOD]

    def get(self, request):
        return Response({"reports": REPORT_TYPES})


class GenerateReportView(APIView):
    permission_classes = [IsAdminOrHOD]

    def get(self, request, report_type):
        fmt = request.query_params.get("format", "pdf").lower()
        try:
            title, headers, rows = _build_report_dataset(report_type, request.user, request.query_params)
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        inst_name = request.user.institution.name if request.user.institution else "ExamSphere Platform"
        ts = timezone.now().strftime("%Y-%m-%d %H:%M UTC")

        if fmt == "csv":
            resp = HttpResponse(content_type="text/csv")
            resp["Content-Disposition"] = f'attachment; filename="{report_type}.csv"'
            writer = csv.writer(resp)
            writer.writerow([f"{inst_name} - {title} (Generated {ts})"])
            writer.writerow(headers)
            writer.writerows(rows)
            return resp

        if fmt == "xlsx":
            wb = openpyxl.Workbook()
            ws = wb.active
            ws.title = title[:30]
            ws.append([inst_name, title, f"Generated: {ts}"])
            ws.append(headers)
            for row in rows:
                ws.append(row)
            resp = HttpResponse(content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
            resp["Content-Disposition"] = f'attachment; filename="{report_type}.xlsx"'
            wb.save(resp)
            return resp

        if fmt == "json":
            return Response({"title": title, "institution": inst_name, "generated_at": ts, "headers": headers, "rows": rows[:200], "total_rows": len(rows)})

        # Default PDF with pagination footer
        buf = io.BytesIO()
        doc = SimpleDocTemplate(buf, pagesize=landscape(A4))
        styles = getSampleStyleSheet()
        elements = [
            Paragraph(f"<b>{inst_name}</b>", styles["Heading2"]),
            Paragraph(f"{title} — Generated {ts}", styles["Normal"]),
            Spacer(1, 10),
        ]
        table_data = [headers] + (rows[:600] if rows else [["No records matching filters"] + [""] * (len(headers) - 1)])
        tbl = Table(table_data, repeatRows=1)
        tbl.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e3a8a")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 7.5),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
        ]))
        elements.append(tbl)
        doc.build(elements)
        buf.seek(0)
        resp = HttpResponse(buf.read(), content_type="application/pdf")
        resp["Content-Disposition"] = f'attachment; filename="{report_type}.pdf"'
        return resp
