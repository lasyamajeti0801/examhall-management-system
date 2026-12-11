from rest_framework.permissions import BasePermission, SAFE_METHODS


class RoleChoices:
    SUPER_ADMIN = "SUPER_ADMIN"
    EXAM_ADMIN = "EXAM_ADMIN"
    HOD = "HOD"
    INVIGILATOR = "INVIGILATOR"
    STUDENT = "STUDENT"

    CHOICES = [
        (SUPER_ADMIN, "Super Admin"),
        (EXAM_ADMIN, "Examination Administrator"),
        (HOD, "Head of Department"),
        (INVIGILATOR, "Invigilator"),
        (STUDENT, "Student"),
    ]

    ADMIN_ROLES = {SUPER_ADMIN, EXAM_ADMIN}
    STAFF_ROLES = {SUPER_ADMIN, EXAM_ADMIN, HOD, INVIGILATOR}


class IsSuperAdmin(BasePermission):
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.role == RoleChoices.SUPER_ADMIN)


class IsAdminUserRole(BasePermission):
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.role in RoleChoices.ADMIN_ROLES)


class IsAdminOrReadOnly(BasePermission):
    def has_permission(self, request, view):
        if not (request.user and request.user.is_authenticated):
            return False
        if request.method in SAFE_METHODS:
            return True
        return request.user.role in RoleChoices.ADMIN_ROLES


class IsAdminOrHOD(BasePermission):
    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.role in {RoleChoices.SUPER_ADMIN, RoleChoices.EXAM_ADMIN, RoleChoices.HOD}
        )


class IsStaffMember(BasePermission):
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.role in RoleChoices.STAFF_ROLES)


class HasRoles(BasePermission):
    """View-level role check using `allowed_roles` attribute on the view."""

    def has_permission(self, request, view):
        if not (request.user and request.user.is_authenticated):
            return False
        allowed = getattr(view, "allowed_roles", None)
        if allowed is None:
            return True
        return request.user.role in allowed
