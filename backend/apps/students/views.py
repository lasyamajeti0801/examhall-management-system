import csv
import io
import openpyxl
from django.db import transaction
from django.http import HttpResponse
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
from rest_framework.response import Response

from apps.academics.models import Department
from apps.audit.services import log_audit_event
from apps.core.mixins import TenantScopedMixin
from apps.core.permissions import IsAdminOrHOD, RoleChoices
from .models import Student, StudentSubjectRegistration
from .serializers import StudentSerializer, StudentSubjectRegistrationSerializer


class StudentViewSet(TenantScopedMixin, viewsets.ModelViewSet):
    queryset = Student.objects.select_related(
        "institution", "campus", "department", "course", "branch", "academic_year", "semester", "section"
    ).prefetch_related("subject_registrations__subject").all()
    serializer_class = StudentSerializer
    permission_classes = [IsAdminOrHOD]
    parser_classes = [JSONParser, MultiPartParser, FormParser]
    search_fields = ["registration_number", "student_id", "roll_number", "full_name", "email"]
    filterset_fields = ["department", "semester_number", "section_name", "is_eligible", "requires_accessible_seat", "account_status", "campus"]
    ordering_fields = ["registration_number", "full_name", "semester_number", "created_at"]

    def get_queryset(self):
        qs = super().get_queryset()
        user = self.request.user
        if user.role == RoleChoices.HOD and user.department_id:
            qs = qs.filter(department_id=user.department_id)
        return qs

    @action(detail=False, methods=["get"], url_path="import-template")
    def import_template(self, request):
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "StudentsTemplate"
        headers = [
            "student_id", "registration_number", "roll_number", "full_name",
            "department_code", "year_of_study", "semester_number", "section_name",
            "email", "phone", "is_eligible", "requires_accessible_seat", "accessibility_needs",
        ]
        ws.append(headers)
        ws.append([
            "STU-2026-001", "REG2026001", "R001", "Aarav Sharma",
            "CSE", 2, 4, "A", "aarav.sharma@example.edu", "+91-9876543210", "true", "false", "",
        ])
        response = HttpResponse(
            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )
        response["Content-Disposition"] = 'attachment; filename="students_import_template.xlsx"'
        wb.save(response)
        return response

    @action(detail=False, methods=["post"], url_path="bulk-import")
    def bulk_import(self, request):
        upload = request.FILES.get("file")
        if not upload:
            return Response({"detail": "Upload a CSV or XLSX file under field 'file'."}, status=status.HTTP_400_BAD_REQUEST)

        institution = request.user.institution
        if not institution and request.user.role == RoleChoices.SUPER_ADMIN:
            inst_id = request.data.get("institution")
            if inst_id:
                from apps.institutions.models import Institution
                institution = Institution.objects.filter(id=inst_id).first()
        if not institution:
            return Response({"detail": "Institution context is required for import."}, status=status.HTTP_400_BAD_REQUEST)

        filename = upload.name.lower()
        rows = []
        try:
            if filename.endswith(".csv"):
                decoded = upload.read().decode("utf-8-sig")
                reader = csv.DictReader(io.StringIO(decoded))
                for idx, row in enumerate(reader, start=2):
                    rows.append((idx, row))
            elif filename.endswith(".xlsx"):
                wb = openpyxl.load_workbook(upload, data_only=True)
                ws = wb.active
                header_cells = [str(c.value or "").strip() for c in next(ws.iter_rows(min_row=1, max_row=1))]
                for idx, row_vals in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
                    if all(v is None or str(v).strip() == "" for v in row_vals):
                        continue
                    row_dict = dict(zip(header_cells, row_vals))
                    rows.append((idx, row_dict))
            else:
                return Response({"detail": "Only .csv or .xlsx files are supported."}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as exc:
            return Response({"detail": f"Unable to parse uploaded file: {exc}"}, status=status.HTTP_400_BAD_REQUEST)

        departments = {d.code.upper(): d for d in Department.objects.filter(institution=institution)}
        existing_regs = set(
            Student.objects.filter(institution=institution).values_list("registration_number", flat=True)
        )
        seen_in_file = set()
        errors = []
        created_count = 0

        with transaction.atomic():
            for row_num, raw in rows:
                reg = str(raw.get("registration_number") or "").strip()
                sid = str(raw.get("student_id") or reg).strip()
                name = str(raw.get("full_name") or "").strip()
                dept_code = str(raw.get("department_code") or "").strip().upper()
                email = str(raw.get("email") or "").strip()

                if not reg or not name or not dept_code or not email:
                    errors.append({"row": row_num, "error": "Missing required fields (registration_number, full_name, department_code, email)."})
                    continue
                if reg in existing_regs or reg in seen_in_file:
                    errors.append({"row": row_num, "registration_number": reg, "error": f"Duplicate registration number '{reg}'."})
                    continue
                dept = departments.get(dept_code)
                if not dept:
                    errors.append({"row": row_num, "error": f"Unknown department_code '{dept_code}'."})
                    continue

                seen_in_file.add(reg)
                is_elig = str(raw.get("is_eligible", "true")).strip().lower() in ("true", "1", "yes", "")
                req_acc = str(raw.get("requires_accessible_seat", "false")).strip().lower() in ("true", "1", "yes")
                Student.objects.create(
                    institution=institution,
                    student_id=sid,
                    registration_number=reg,
                    roll_number=str(raw.get("roll_number") or "").strip(),
                    full_name=name,
                    department=dept,
                    year_of_study=int(raw.get("year_of_study") or 1),
                    semester_number=int(raw.get("semester_number") or 1),
                    section_name=str(raw.get("section_name") or "A").strip(),
                    email=email,
                    phone=str(raw.get("phone") or "").strip(),
                    is_eligible=is_elig,
                    requires_accessible_seat=req_acc,
                    accessibility_needs=str(raw.get("accessibility_needs") or "").strip(),
                )
                created_count += 1

        log_audit_event(
            action="STUDENTS_BULK_IMPORTED",
            resource_type="Student",
            actor=request.user,
            institution=institution,
            details={"created": created_count, "errors_count": len(errors)},
            request=request,
        )
        return Response({"created": created_count, "errors": errors, "total_rows": len(rows)})

    @action(detail=False, methods=["get"], url_path="export")
    def export_students(self, request):
        fmt = request.query_params.get("format", "csv").lower()
        qs = self.filter_queryset(self.get_queryset())
        if fmt == "xlsx":
            wb = openpyxl.Workbook()
            ws = wb.active
            ws.title = "Students"
            ws.append(["Student ID", "Reg No", "Roll No", "Full Name", "Department", "Semester", "Section", "Email", "Eligible", "Accessible Seat"])
            for s in qs:
                ws.append([
                    s.student_id, s.registration_number, s.roll_number, s.full_name,
                    s.department.code, s.semester_number, s.section_name, s.email,
                    "Yes" if s.is_eligible else "No", "Yes" if s.requires_accessible_seat else "No",
                ])
            resp = HttpResponse(content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
            resp["Content-Disposition"] = 'attachment; filename="students_export.xlsx"'
            wb.save(resp)
            return resp

        resp = HttpResponse(content_type="text/csv")
        resp["Content-Disposition"] = 'attachment; filename="students_export.csv"'
        writer = csv.writer(resp)
        writer.writerow(["student_id", "registration_number", "roll_number", "full_name", "department", "semester_number", "section_name", "email", "is_eligible"])
        for s in qs:
            writer.writerow([s.student_id, s.registration_number, s.roll_number, s.full_name, s.department.code, s.semester_number, s.section_name, s.email, s.is_eligible])
        return resp

    @action(detail=False, methods=["post"], url_path="promote")
    def promote(self, request):
        student_ids = request.data.get("student_ids", [])
        qs = self.get_queryset()
        if student_ids:
            qs = qs.filter(id__in=student_ids)
        updated = 0
        for student in qs:
            student.semester_number += 1
            student.year_of_study = (student.semester_number + 1) // 2
            student.save(update_fields=["semester_number", "year_of_study", "updated_at"])
            updated += 1
        return Response({"promoted_count": updated})


class StudentSubjectRegistrationViewSet(TenantScopedMixin, viewsets.ModelViewSet):
    queryset = StudentSubjectRegistration.objects.select_related("student", "subject").all()
    serializer_class = StudentSubjectRegistrationSerializer
    permission_classes = [IsAdminOrHOD]
    filterset_fields = ["student", "subject", "semester_number", "registration_type", "is_approved"]
