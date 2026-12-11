from django.utils import timezone
from rest_framework import serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.core.mixins import TenantScopedMixin
from apps.core.permissions import IsAdminUserRole, RoleChoices
from apps.notifications.services import notify_users
from .models import Grievance


class GrievanceSerializer(serializers.ModelSerializer):
    student_name = serializers.CharField(source="student.full_name", read_only=True)
    registration_number = serializers.CharField(source="student.registration_number", read_only=True)
    assigned_to_name = serializers.CharField(source="assigned_to.full_name", read_only=True)

    class Meta:
        model = Grievance
        fields = [
            "id", "institution", "ticket_id", "student", "student_name",
            "registration_number", "category", "subject_title", "description",
            "priority", "attachment", "status", "assigned_to", "assigned_to_name",
            "resolution_remarks", "resolved_at", "created_at", "updated_at",
        ]
        read_only_fields = ["id", "ticket_id", "resolved_at", "created_at", "updated_at"]


class GrievanceViewSet(TenantScopedMixin, viewsets.ModelViewSet):
    queryset = Grievance.objects.select_related("student", "assigned_to").all()
    serializer_class = GrievanceSerializer
    permission_classes = [IsAuthenticated]
    parser_classes = [JSONParser, MultiPartParser, FormParser]
    search_fields = ["ticket_id", "subject_title", "student__registration_number", "student__full_name"]
    filterset_fields = ["category", "priority", "status", "student"]

    def get_queryset(self):
        qs = super().get_queryset()
        if self.request.user.role == RoleChoices.STUDENT:
            stu = getattr(self.request.user, "student_profile", None)
            if not stu:
                return qs.none()
            return qs.filter(student=stu)
        return qs

    def perform_create(self, serializer):
        user = self.request.user
        kwargs = {}
        if user.role == RoleChoices.STUDENT:
            stu = getattr(user, "student_profile", None)
            if stu:
                kwargs["student"] = stu
                kwargs["institution"] = stu.institution
        elif user.role != RoleChoices.SUPER_ADMIN:
            kwargs["institution"] = user.institution
        serializer.save(**kwargs)

    @action(detail=True, methods=["post"], url_path="resolve", permission_classes=[IsAdminUserRole])
    def resolve(self, request, pk=None):
        grv = self.get_object()
        new_status = request.data.get("status", Grievance.Status.RESOLVED)
        remarks = request.data.get("resolution_remarks", "")
        if new_status not in dict(Grievance.Status.choices):
            return Response({"detail": "Invalid grievance status."}, status=status.HTTP_400_BAD_REQUEST)
        grv.status = new_status
        grv.resolution_remarks = remarks
        grv.assigned_to = request.user
        if new_status in (Grievance.Status.RESOLVED, Grievance.Status.REJECTED):
            grv.resolved_at = timezone.now()
        grv.save()
        if grv.student.user_id:
            notify_users(
                institution=grv.institution,
                user_ids=[grv.student.user_id],
                title=f"Grievance {grv.ticket_id} Updated",
                message=f"Status changed to {grv.status}. Remarks: {remarks or 'Reviewed by admin.'}",
                category="GRIEVANCE",
                link="/student/grievances",
            )
        return Response(GrievanceSerializer(grv).data)
