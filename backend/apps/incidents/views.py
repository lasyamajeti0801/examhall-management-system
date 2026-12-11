from rest_framework import serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.response import Response

from apps.accounts.models import User
from apps.audit.services import log_audit_event
from apps.core.mixins import TenantScopedMixin
from apps.core.permissions import IsAdminUserRole, IsStaffMember, RoleChoices
from apps.notifications.services import broadcast_realtime_event, notify_users
from .models import ExaminationCompletionReport, MalpracticeIncident


class MalpracticeIncidentSerializer(serializers.ModelSerializer):
    student_name = serializers.CharField(source="student.full_name", read_only=True)
    registration_number = serializers.CharField(source="student.registration_number", read_only=True)
    hall_id_code = serializers.CharField(source="hall.hall_id", read_only=True)
    seat_number = serializers.CharField(source="seat.seat_number", read_only=True)
    session_code = serializers.CharField(source="exam_session.session_code", read_only=True)
    reported_by_name = serializers.CharField(source="reported_by.full_name", read_only=True)

    class Meta:
        model = MalpracticeIncident
        fields = [
            "id", "institution", "exam_session", "session_code", "student",
            "student_name", "registration_number", "hall", "hall_id_code",
            "seat", "seat_number", "incident_type", "description",
            "evidence_file", "evidence_notes", "reported_by", "reported_by_name",
            "status", "admin_remarks", "reviewed_by", "incident_timestamp",
        ]
        read_only_fields = ["id", "reported_by", "reviewed_by", "incident_timestamp"]


class CompletionReportSerializer(serializers.ModelSerializer):
    session_code = serializers.CharField(source="exam_session.session_code", read_only=True)
    hall_id_code = serializers.CharField(source="hall.hall_id", read_only=True)
    submitted_by_name = serializers.CharField(source="submitted_by.full_name", read_only=True)

    class Meta:
        model = ExaminationCompletionReport
        fields = [
            "id", "institution", "exam_session", "session_code", "hall", "hall_id_code",
            "submitted_by", "submitted_by_name", "total_expected", "total_present",
            "total_absent", "incidents_count", "answer_scripts_collected", "remarks",
            "emergency_assistance_requested", "emergency_notes", "submitted_at",
        ]
        read_only_fields = ["id", "submitted_by", "submitted_at"]


class MalpracticeIncidentViewSet(TenantScopedMixin, viewsets.ModelViewSet):
    queryset = MalpracticeIncident.objects.select_related(
        "exam_session", "student", "hall", "seat", "reported_by", "reviewed_by"
    ).all()
    serializer_class = MalpracticeIncidentSerializer
    permission_classes = [IsStaffMember]
    parser_classes = [JSONParser, MultiPartParser, FormParser]
    search_fields = ["student__registration_number", "student__full_name", "incident_type", "description"]
    filterset_fields = ["exam_session", "hall", "status", "incident_type"]

    def perform_create(self, serializer):
        user = self.request.user
        kwargs = {"reported_by": user}
        if user.role != RoleChoices.SUPER_ADMIN:
            kwargs["institution"] = user.institution
        incident = serializer.save(**kwargs)
        broadcast_realtime_event(
            f"inst_{incident.institution_id}",
            "incident_alert",
            {
                "id": str(incident.id),
                "incident_type": incident.incident_type,
                "student": incident.student.registration_number,
                "hall": incident.hall.hall_id if incident.hall else None,
            },
        )
        admin_ids = list(
            User.objects.filter(
                institution=incident.institution, role__in=[RoleChoices.EXAM_ADMIN, RoleChoices.SUPER_ADMIN], is_active=True
            ).values_list("id", flat=True)
        )
        notify_users(
            institution=incident.institution,
            user_ids=admin_ids,
            title=f"Incident Reported: {incident.incident_type}",
            message=f"Reported for {incident.student.registration_number} in session {incident.exam_session.session_code}.",
            category="INCIDENT",
            link="/admin/incidents",
        )

    @action(detail=True, methods=["post"], url_path="transition", permission_classes=[IsAdminUserRole])
    def transition(self, request, pk=None):
        incident = self.get_object()
        new_status = request.data.get("status")
        remarks = request.data.get("admin_remarks", "")
        if new_status not in dict(MalpracticeIncident.ReviewStatus.choices):
            return Response({"detail": "Invalid review status."}, status=status.HTTP_400_BAD_REQUEST)
        incident.status = new_status
        incident.admin_remarks = remarks or incident.admin_remarks
        incident.reviewed_by = request.user
        incident.save(update_fields=["status", "admin_remarks", "reviewed_by", "updated_at"])
        log_audit_event(
            action=f"INCIDENT_STATUS_{new_status}",
            resource_type="MalpracticeIncident",
            resource_id=str(incident.id),
            actor=request.user,
            request=request,
        )
        return Response(MalpracticeIncidentSerializer(incident).data)


class CompletionReportViewSet(TenantScopedMixin, viewsets.ModelViewSet):
    queryset = ExaminationCompletionReport.objects.select_related("exam_session", "hall", "submitted_by").all()
    serializer_class = CompletionReportSerializer
    permission_classes = [IsStaffMember]
    filterset_fields = ["exam_session", "hall", "emergency_assistance_requested"]

    def perform_create(self, serializer):
        user = self.request.user
        kwargs = {"submitted_by": user}
        if user.role != RoleChoices.SUPER_ADMIN:
            kwargs["institution"] = user.institution
        report = serializer.save(**kwargs)
        if report.emergency_assistance_requested:
            admin_ids = list(
                User.objects.filter(
                    institution=report.institution, role__in=[RoleChoices.EXAM_ADMIN, RoleChoices.SUPER_ADMIN], is_active=True
                ).values_list("id", flat=True)
            )
            notify_users(
                institution=report.institution,
                user_ids=admin_ids,
                title=f"Emergency Assistance Requested: {report.hall.hall_id}",
                message=report.emergency_notes or "Invigilator requested immediate assistance.",
                category="EMERGENCY",
                link="/admin/emergency",
            )
