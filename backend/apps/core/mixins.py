from rest_framework.exceptions import PermissionDenied
from apps.core.permissions import RoleChoices


class TenantScopedMixin:
    """
    Enforces multi-tenant institutional isolation on ViewSets.
    - SUPER_ADMIN sees all institutions (and can filter by ?institution=...).
    - All other users are restricted to their assigned `institution_id`.
    """

    institution_field = "institution"

    def get_serializer(self, *args, **kwargs):
        if (
            self.action in ("create", "update", "partial_update")
            and "data" in kwargs
            and isinstance(kwargs["data"], dict)
            and self.institution_field
            and self.institution_field != "self"
        ):
            user = getattr(self.request, "user", None)
            if user and user.is_authenticated:
                data = kwargs["data"].copy()
                if user.role != RoleChoices.SUPER_ADMIN:
                    if user.institution_id and not data.get(self.institution_field):
                        data[self.institution_field] = str(user.institution_id)
                else:
                    if not data.get(self.institution_field):
                        inst_id = self.request.query_params.get("institution")
                        if not inst_id:
                            from apps.institutions.models import Institution
                            first_inst = Institution.objects.filter(is_active=True).first()
                            if first_inst:
                                inst_id = str(first_inst.id)
                        if inst_id:
                            data[self.institution_field] = inst_id
                kwargs["data"] = data
        return super().get_serializer(*args, **kwargs)

    def get_queryset(self):
        qs = super().get_queryset()
        user = self.request.user
        if not user or not user.is_authenticated:
            return qs.none()
        if user.role == RoleChoices.SUPER_ADMIN:
            inst_param = self.request.query_params.get("institution")
            if inst_param and self.institution_field:
                return qs.filter(**{f"{self.institution_field}_id": inst_param})
            return qs
        if not user.institution_id:
            return qs.none()
        if self.institution_field == "self":
            return qs.filter(id=user.institution_id)
        if self.institution_field:
            return qs.filter(**{f"{self.institution_field}_id": user.institution_id})
        return qs

    def perform_create(self, serializer):
        user = self.request.user
        if user.role != RoleChoices.SUPER_ADMIN:
            if not user.institution_id:
                raise PermissionDenied("User is not associated with an institution.")
            if self.institution_field and self.institution_field != "self":
                provided = serializer.validated_data.get(self.institution_field)
                if provided and str(provided.id) != str(user.institution_id):
                    raise PermissionDenied("Cross-institution creation is prohibited.")
                serializer.save(**{self.institution_field: user.institution})
                return
        serializer.save()

    def perform_destroy(self, instance):
        if hasattr(instance, "soft_delete"):
            instance.soft_delete()
        else:
            instance.delete()
