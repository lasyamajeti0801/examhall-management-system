import io
import openpyxl
from django.db import transaction
from django.http import HttpResponse
from django.utils import timezone
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.audit.services import log_audit_event
from apps.core.mixins import TenantScopedMixin
from apps.core.permissions import IsAdminOrReadOnly, IsAdminUserRole, RoleChoices
from apps.halls.models import Seat
from .models import AllocationRun, AllocationVersion, SeatingAllocation
from .serializers import AllocationRunSerializer, AllocationVersionSerializer, SeatingAllocationSerializer


class AllocationRunViewSet(TenantScopedMixin, viewsets.ReadOnlyModelViewSet):
    queryset = AllocationRun.objects.select_related("exam_session", "triggered_by").all()
    serializer_class = AllocationRunSerializer
    filterset_fields = ["exam_session", "strategy", "status"]


class AllocationVersionViewSet(TenantScopedMixin, viewsets.ReadOnlyModelViewSet):
    queryset = AllocationVersion.objects.select_related("exam_session", "allocation_run").all()
    serializer_class = AllocationVersionSerializer
    filterset_fields = ["exam_session", "is_active", "is_published", "is_emergency_version"]

    @action(detail=True, methods=["post"], url_path="approve-publish", permission_classes=[IsAdminUserRole])
    def approve_publish(self, request, pk=None):
        version = self.get_object()
        with transaction.atomic():
            AllocationVersion.objects.filter(exam_session=version.exam_session).exclude(id=version.id).update(is_active=False)
            SeatingAllocation.objects.filter(exam_session=version.exam_session).exclude(allocation_version=version).update(is_active=False)
            SeatingAllocation.objects.filter(allocation_version=version).update(is_active=True)
            version.is_active = True
            version.is_published = True
            version.approved_by = request.user
            version.approved_at = timezone.now()
            version.save()
        log_audit_event(
            action="ALLOCATION_VERSION_PUBLISHED",
            resource_type="AllocationVersion",
            resource_id=str(version.id),
            actor=request.user,
            request=request,
        )
        return Response(AllocationVersionSerializer(version).data)


class SeatingAllocationViewSet(TenantScopedMixin, viewsets.ModelViewSet):
    queryset = SeatingAllocation.objects.select_related(
        "exam_session", "allocation_version", "student", "student__department",
        "hall", "bench", "seat", "subject"
    ).filter(is_active=True)
    serializer_class = SeatingAllocationSerializer
    permission_classes = [IsAdminOrReadOnly]
    search_fields = ["student__registration_number", "student__full_name", "hall__hall_id", "seat__seat_number"]
    filterset_fields = ["exam_session", "hall", "student", "allocation_version", "is_manual_override"]

    def get_queryset(self):
        qs = super().get_queryset()
        user = self.request.user
        if user.role == RoleChoices.STUDENT:
            student = getattr(user, "student_profile", None)
            if not student:
                return qs.none()
            return qs.filter(student=student)
        return qs

    @action(detail=True, methods=["post"], url_path="manual-reassign", permission_classes=[IsAdminUserRole])
    def manual_reassign(self, request, pk=None):
        allocation = self.get_object()
        new_seat_id = request.data.get("seat_id")
        reason = (request.data.get("reason") or "").strip()
        if not new_seat_id or not reason:
            return Response({"detail": "Both seat_id and reason are required."}, status=status.HTTP_400_BAD_REQUEST)

        new_seat = Seat.objects.select_related("hall", "bench").filter(
            id=new_seat_id, hall__institution=allocation.institution
        ).first()
        if not new_seat:
            return Response({"detail": "Target seat not found."}, status=status.HTTP_404_NOT_FOUND)
        if new_seat.status in [Seat.SeatStatus.BLOCKED, Seat.SeatStatus.DAMAGED, Seat.SeatStatus.INACTIVE]:
            return Response({"detail": f"Target seat is {new_seat.status} and cannot be assigned."}, status=status.HTTP_400_BAD_REQUEST)
        if allocation.student.requires_accessible_seat and new_seat.seat_type != Seat.SeatType.ACCESSIBLE:
            return Response({"detail": "Student requires an accessible seat."}, status=status.HTTP_400_BAD_REQUEST)

        with transaction.atomic():
            conflict = SeatingAllocation.objects.select_for_update().filter(
                exam_session=allocation.exam_session, seat=new_seat, is_active=True
            ).exclude(id=allocation.id).first()
            if conflict:
                return Response(
                    {"detail": f"Seat {new_seat.seat_number} is already occupied by {conflict.student.registration_number}."},
                    status=status.HTTP_409_CONFLICT,
                )
            old_seat_num = allocation.seat.seat_number
            allocation.seat = new_seat
            allocation.bench = new_seat.bench
            allocation.hall = new_seat.hall
            allocation.is_manual_override = True
            allocation.override_reason = reason
            allocation.overridden_by = request.user
            allocation.save()

        log_audit_event(
            action="SEATING_MANUAL_OVERRIDE",
            resource_type="SeatingAllocation",
            resource_id=str(allocation.id),
            actor=request.user,
            details={"old_seat": old_seat_num, "new_seat": new_seat.seat_number, "reason": reason},
            request=request,
        )
        return Response(SeatingAllocationSerializer(allocation).data)

    @action(detail=False, methods=["get"], url_path="export-excel")
    def export_excel(self, request):
        qs = self.filter_queryset(self.get_queryset())
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Seating Allocation"
        ws.append(["Session", "Hall", "Room", "Bench", "Seat", "Reg No", "Student Name", "Department", "Subject"])
        for a in qs:
            ws.append([
                a.exam_session.session_code, a.hall.hall_id, a.hall.room_number,
                a.bench.label, a.seat.seat_number, a.student.registration_number,
                a.student.full_name, a.student.department.code,
                a.subject.code if a.subject else "",
            ])
        resp = HttpResponse(content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
        resp["Content-Disposition"] = 'attachment; filename="seating_allocation.xlsx"'
        wb.save(resp)
        return resp

    @action(detail=False, methods=["get"], url_path="export-pdf")
    def export_pdf(self, request):
        qs = self.filter_queryset(self.get_queryset())[:1000]
        buf = io.BytesIO()
        doc = SimpleDocTemplate(buf, pagesize=landscape(A4))
        styles = getSampleStyleSheet()
        elements = [Paragraph("ExamSphere - Seating Allocation Chart", styles["Title"]), Spacer(1, 12)]
        data = [["Session", "Hall", "Bench", "Seat", "Reg No", "Student Name", "Dept", "Subject"]]
        for a in qs:
            data.append([
                a.exam_session.session_code,
                a.hall.hall_id,
                a.bench.label,
                a.seat.seat_number,
                a.student.registration_number,
                a.student.full_name[:28],
                a.student.department.code,
                a.subject.code if a.subject else "-",
            ])
        tbl = Table(data, repeatRows=1)
        tbl.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e3a8a")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
        ]))
        elements.append(tbl)
        doc.build(elements)
        buf.seek(0)
        resp = HttpResponse(buf.read(), content_type="application/pdf")
        resp["Content-Disposition"] = 'attachment; filename="seating_chart.pdf"'
        return resp
