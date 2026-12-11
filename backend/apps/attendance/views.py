from django.db import transaction
from django.db.models import Count, Q
from django.utils import timezone
from rest_framework import serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.audit.services import log_audit_event
from apps.core.mixins import TenantScopedMixin
from apps.core.permissions import IsAdminUserRole, IsStaffMember, RoleChoices
from apps.notifications.services import broadcast_realtime_event
from apps.seating.models import SeatingAllocation
from .models import Attendance, AttendanceCorrectionRequest


class AttendanceSerializer(serializers.ModelSerializer):
    student_name = serializers.CharField(source="student.full_name", read_only=True)
    registration_number = serializers.CharField(source="student.registration_number", read_only=True)
    department_code = serializers.CharField(source="student.department.code", read_only=True)
    hall_id_code = serializers.CharField(source="hall.hall_id", read_only=True)
    seat_number = serializers.CharField(source="seat.seat_number", read_only=True)
    session_code = serializers.CharField(source="exam_session.session_code", read_only=True)
    marked_by_name = serializers.CharField(source="marked_by.full_name", read_only=True)

    class Meta:
        model = Attendance
        fields = [
            "id", "institution", "exam_session", "session_code", "student",
            "student_name", "registration_number", "department_code",
            "hall", "hall_id_code", "seat", "seat_number", "status",
            "marked_via", "marked_by", "marked_by_name", "marked_at", "remarks",
        ]
        read_only_fields = ["id", "marked_by", "marked_at"]


class AttendanceCorrectionSerializer(serializers.ModelSerializer):
    student_name = serializers.CharField(source="attendance.student.full_name", read_only=True)
    registration_number = serializers.CharField(source="attendance.student.registration_number", read_only=True)
    current_status = serializers.CharField(source="attendance.status", read_only=True)
    requested_by_name = serializers.CharField(source="requested_by.full_name", read_only=True)

    class Meta:
        model = AttendanceCorrectionRequest
        fields = [
            "id", "institution", "attendance", "student_name", "registration_number",
            "current_status", "requested_status", "reason", "requested_by",
            "requested_by_name", "status", "reviewed_by", "review_remarks", "reviewed_at", "created_at",
        ]
        read_only_fields = ["id", "requested_by", "status", "reviewed_by", "reviewed_at", "created_at"]


class AttendanceViewSet(TenantScopedMixin, viewsets.ModelViewSet):
    queryset = Attendance.objects.select_related(
        "exam_session", "student", "student__department", "hall", "seat", "marked_by"
    ).all()
    serializer_class = AttendanceSerializer
    permission_classes = [IsStaffMember]
    search_fields = ["student__registration_number", "student__full_name", "hall__hall_id"]
    filterset_fields = ["exam_session", "hall", "status", "marked_via"]

    def perform_create(self, serializer):
        user = self.request.user
        kwargs = {"marked_by": user}
        if user.role != RoleChoices.SUPER_ADMIN:
            kwargs["institution"] = user.institution
        instance = serializer.save(**kwargs)
        broadcast_realtime_event(
            f"inst_{instance.institution_id}",
            "attendance_update",
            {
                "exam_session_id": str(instance.exam_session_id),
                "student_id": str(instance.student_id),
                "status": instance.status,
            },
        )

    @action(detail=False, methods=["post"], url_path="mark-bulk")
    def mark_bulk(self, request):
        session_id = request.data.get("exam_session_id")
        hall_id = request.data.get("hall_id")
        records = request.data.get("records", [])
        if not session_id or not records:
            return Response({"detail": "exam_session_id and records are required."}, status=status.HTTP_400_BAD_REQUEST)

        updated = 0
        with transaction.atomic():
            for rec in records:
                stu_id = rec.get("student_id")
                att_status = rec.get("status", Attendance.Status.PRESENT)
                alloc = SeatingAllocation.objects.filter(
                    exam_session_id=session_id, student_id=stu_id, is_active=True
                ).first()
                Attendance.objects.update_or_create(
                    exam_session_id=session_id,
                    student_id=stu_id,
                    defaults={
                        "institution": request.user.institution or (alloc.institution if alloc else None),
                        "hall_id": hall_id or (alloc.hall_id if alloc else None),
                        "seat_id": alloc.seat_id if alloc else None,
                        "status": att_status,
                        "marked_via": Attendance.MarkedVia.BULK,
                        "marked_by": request.user,
                        "remarks": rec.get("remarks", ""),
                    },
                )
                updated += 1
        return Response({"updated": updated})

    @action(detail=False, methods=["get"], url_path="stats")
    def stats(self, request):
        qs = self.filter_queryset(self.get_queryset())
        summary = qs.aggregate(
            total=Count("id"),
            present=Count("id", filter=Q(status=Attendance.Status.PRESENT)),
            absent=Count("id", filter=Q(status=Attendance.Status.ABSENT)),
            late=Count("id", filter=Q(status=Attendance.Status.LATE)),
            excused=Count("id", filter=Q(status=Attendance.Status.EXCUSED)),
            malpractice=Count("id", filter=Q(status=Attendance.Status.MALPRACTICE)),
        )
        return Response(summary)


class AttendanceCorrectionViewSet(TenantScopedMixin, viewsets.ModelViewSet):
    queryset = AttendanceCorrectionRequest.objects.select_related(
        "attendance", "attendance__student", "requested_by", "reviewed_by"
    ).all()
    serializer_class = AttendanceCorrectionSerializer
    permission_classes = [IsStaffMember]
    filterset_fields = ["status"]

    def perform_create(self, serializer):
        user = self.request.user
        kwargs = {"requested_by": user}
        if user.role != RoleChoices.SUPER_ADMIN:
            kwargs["institution"] = user.institution
        serializer.save(**kwargs)

    @action(detail=True, methods=["post"], url_path="review", permission_classes=[IsAdminUserRole])
    def review(self, request, pk=None):
        req_obj = self.get_object()
        decision = request.data.get("decision")
        remarks = request.data.get("review_remarks", "")
        if decision not in (AttendanceCorrectionRequest.RequestStatus.APPROVED, AttendanceCorrectionRequest.RequestStatus.REJECTED):
            return Response({"detail": "Decision must be APPROVED or REJECTED."}, status=status.HTTP_400_BAD_REQUEST)

        with transaction.atomic():
            req_obj.status = decision
            req_obj.reviewed_by = request.user
            req_obj.review_remarks = remarks
            req_obj.reviewed_at = timezone.now()
            req_obj.save()
            if decision == AttendanceCorrectionRequest.RequestStatus.APPROVED:
                att = req_obj.attendance
                att.status = req_obj.requested_status
                att.save(update_fields=["status", "updated_at"])

        log_audit_event(
            action=f"ATTENDANCE_CORRECTION_{decision}",
            resource_type="AttendanceCorrectionRequest",
            resource_id=str(req_obj.id),
            actor=request.user,
            request=request,
        )
        return Response(AttendanceCorrectionSerializer(req_obj).data)
