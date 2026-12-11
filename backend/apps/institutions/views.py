from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated
from apps.core.mixins import TenantScopedMixin
from apps.core.permissions import IsSuperAdmin, IsAdminUserRole, IsAdminOrReadOnly, RoleChoices
from .models import Institution, Campus, SystemSetting
from .serializers import InstitutionSerializer, CampusSerializer, SystemSettingSerializer


class InstitutionViewSet(TenantScopedMixin, viewsets.ModelViewSet):
    queryset = Institution.objects.all()
    serializer_class = InstitutionSerializer
    institution_field = "self"
    search_fields = ["name", "code", "email"]
    filterset_fields = ["is_active"]
    ordering_fields = ["name", "created_at"]

    def get_permissions(self):
        if self.action in ["create", "destroy"]:
            return [IsSuperAdmin()]
        if self.action in ["update", "partial_update"]:
            return [IsAdminUserRole()]
        return [IsAuthenticated()]


class CampusViewSet(TenantScopedMixin, viewsets.ModelViewSet):
    queryset = Campus.objects.select_related("institution").all()
    serializer_class = CampusSerializer
    permission_classes = [IsAdminOrReadOnly]
    search_fields = ["name", "code", "city"]
    filterset_fields = ["institution", "is_active"]
    ordering_fields = ["name", "created_at"]


class SystemSettingViewSet(TenantScopedMixin, viewsets.ModelViewSet):
    queryset = SystemSetting.objects.select_related("institution").all()
    serializer_class = SystemSettingSerializer
    permission_classes = [IsAdminUserRole]
    search_fields = ["key", "category", "description"]
    filterset_fields = ["category", "institution"]

    def get_queryset(self):
        user = self.request.user
        qs = SystemSetting.objects.select_related("institution").all()
        if user.role == RoleChoices.SUPER_ADMIN:
            return qs
        return qs.filter(institution_id=user.institution_id) | qs.filter(institution__isnull=True)
