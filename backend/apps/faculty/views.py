import csv
import io
import openpyxl
from django.db import transaction
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.response import Response

from apps.academics.models import Department
from apps.audit.services import log_audit_event
from apps.core.mixins import TenantScopedMixin
from apps.core.permissions import IsAdminOrHOD, IsStaffMember, RoleChoices
from .models import Faculty, FacultyAvailability, FacultyLeave
from .serializers import FacultyAvailabilitySerializer, FacultyLeaveSerializer, FacultySerializer


class FacultyViewSet(TenantScopedMixin, viewsets.ModelViewSet):
    queryset = Faculty.objects.select_related("institution", "campus", "department").all()
    serializer_class = FacultySerializer
    permission_classes = [IsAdminOrHOD]
    parser_classes = [JSONParser, MultiPartParser, FormParser]
    search_fields = ["faculty_id", "full_name", "email", "designation", "department__code"]
    filterset_fields = ["department", "is_available", "campus", "designation"]
    ordering_fields = ["full_name", "faculty_id", "max_daily_workload"]

    def get_queryset(self):
        qs = super().get_queryset()
        user = self.request.user
        if user.role == RoleChoices.HOD and user.department_id:
            qs = qs.filter(department_id=user.department_id)
        return qs

    @action(detail=False, methods=["post"], url_path="bulk-import")
    def bulk_import(self, request):
        upload = request.FILES.get("file")
        if not upload:
            return Response({"detail": "Upload a CSV or XLSX file under field 'file'."}, status=status.HTTP_400_BAD_REQUEST)
        institution = request.user.institution
        if not institution:
            return Response({"detail": "Institution context required."}, status=status.HTTP_400_BAD_REQUEST)

        rows = []
        fname = upload.name.lower()
        if fname.endswith(".csv"):
            reader = csv.DictReader(io.StringIO(upload.read().decode("utf-8-sig")))
            rows = list(enumerate(reader, start=2))
        elif fname.endswith(".xlsx"):
            wb = openpyxl.load_workbook(upload, data_only=True)
            ws = wb.active
            headers = [str(c.value or "").strip() for c in next(ws.iter_rows(min_row=1, max_row=1))]
            for idx, r in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
                if any(v is not None for v in r):
                    rows.append((idx, dict(zip(headers, r))))
        else:
            return Response({"detail": "Only CSV or XLSX files supported."}, status=status.HTTP_400_BAD_REQUEST)

        depts = {d.code.upper(): d for d in Department.objects.filter(institution=institution)}
        existing_ids = set(Faculty.objects.filter(institution=institution).values_list("faculty_id", flat=True))
        created = 0
        errors = []
        with transaction.atomic():
            for row_num, raw in rows:
                fid = str(raw.get("faculty_id") or "").strip()
                name = str(raw.get("full_name") or "").strip()
                dcode = str(raw.get("department_code") or "").strip().upper()
                email = str(raw.get("email") or "").strip()
                if not fid or not name or not dcode or not email:
                    errors.append({"row": row_num, "error": "Missing faculty_id, full_name, department_code, or email."})
                    continue
                if fid in existing_ids:
                    errors.append({"row": row_num, "error": f"Duplicate faculty_id '{fid}'."})
                    continue
                dept = depts.get(dcode)
                if not dept:
                    errors.append({"row": row_num, "error": f"Unknown department_code '{dcode}'."})
                    continue
                existing_ids.add(fid)
                Faculty.objects.create(
                    institution=institution,
                    faculty_id=fid,
                    full_name=name,
                    department=dept,
                    designation=str(raw.get("designation") or "Assistant Professor").strip(),
                    email=email,
                    phone=str(raw.get("phone") or "").strip(),
                    max_daily_workload=int(raw.get("max_daily_workload") or 2),
                    max_weekly_workload=int(raw.get("max_weekly_workload") or 6),
                )
                created += 1
        return Response({"created": created, "errors": errors, "total_rows": len(rows)})


class FacultyAvailabilityViewSet(TenantScopedMixin, viewsets.ModelViewSet):
    queryset = FacultyAvailability.objects.select_related("faculty").all()
    serializer_class = FacultyAvailabilitySerializer
    permission_classes = [IsStaffMember]
    filterset_fields = ["faculty", "date", "is_available"]


class FacultyLeaveViewSet(TenantScopedMixin, viewsets.ModelViewSet):
    queryset = FacultyLeave.objects.select_related("faculty", "approved_by").all()
    serializer_class = FacultyLeaveSerializer
    permission_classes = [IsStaffMember]
    filterset_fields = ["faculty", "status"]

    @action(detail=True, methods=["post"], url_path="approve")
    def approve(self, request, pk=None):
        leave = self.get_object()
        leave.status = FacultyLeave.LeaveStatus.APPROVED
        leave.approved_by = request.user
        leave.save(update_fields=["status", "approved_by", "updated_at"])
        log_audit_event(
            action="FACULTY_LEAVE_APPROVED",
            resource_type="FacultyLeave",
            resource_id=str(leave.id),
            actor=request.user,
            request=request,
        )
        return Response(FacultyLeaveSerializer(leave).data)

    @action(detail=True, methods=["post"], url_path="reject")
    def reject(self, request, pk=None):
        leave = self.get_object()
        leave.status = FacultyLeave.LeaveStatus.REJECTED
        leave.approved_by = request.user
        leave.save(update_fields=["status", "approved_by", "updated_at"])
        return Response(FacultyLeaveSerializer(leave).data)
