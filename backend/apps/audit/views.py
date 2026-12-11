from rest_framework import serializers, viewsets
from apps.core.mixins import TenantScopedMixin
from apps.core.permissions import IsAdminUserRole
from .models import AuditLog


class AuditLogSerializer(serializers.ModelSerializer):
    actor_email = serializers.EmailField(source="actor.email", read_only=True)
    actor_name = serializers.CharField(source="actor.full_name", read_only=True)
    institution_name = serializers.CharField(source="institution.name", read_only=True)

    class Meta:
        model = AuditLog
        fields = [
            "id", "institution", "institution_name", "actor", "actor_email", "actor_name",
            "action", "resource_type", "resource_id", "details", "ip_address", "created_at",
        ]


class AuditLogViewSet(TenantScopedMixin, viewsets.ReadOnlyModelViewSet):
    queryset = AuditLog.objects.select_related("actor", "institution").all()
    serializer_class = AuditLogSerializer
    permission_classes = [IsAdminUserRole]
    search_fields = ["action", "resource_type", "resource_id", "actor__email", "actor__full_name"]
    filterset_fields = ["action", "resource_type", "institution"]
    ordering_fields = ["created_at", "action"]
