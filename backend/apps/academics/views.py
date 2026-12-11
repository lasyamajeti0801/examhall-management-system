from rest_framework import viewsets
from apps.core.mixins import TenantScopedMixin
from apps.core.permissions import IsAdminOrReadOnly
from .models import AcademicYear, Branch, Course, Department, Section, Semester, Subject
from .serializers import (
    AcademicYearSerializer,
    BranchSerializer,
    CourseSerializer,
    DepartmentSerializer,
    SectionSerializer,
    SemesterSerializer,
    SubjectSerializer,
)


class AcademicYearViewSet(TenantScopedMixin, viewsets.ModelViewSet):
    queryset = AcademicYear.objects.all()
    serializer_class = AcademicYearSerializer
    permission_classes = [IsAdminOrReadOnly]
    search_fields = ["name"]
    filterset_fields = ["is_current"]


class DepartmentViewSet(TenantScopedMixin, viewsets.ModelViewSet):
    queryset = Department.objects.select_related("campus").all()
    serializer_class = DepartmentSerializer
    permission_classes = [IsAdminOrReadOnly]
    search_fields = ["name", "code", "hod_name"]
    filterset_fields = ["campus"]
    ordering_fields = ["name", "code"]


class CourseViewSet(TenantScopedMixin, viewsets.ModelViewSet):
    queryset = Course.objects.select_related("department").all()
    serializer_class = CourseSerializer
    permission_classes = [IsAdminOrReadOnly]
    search_fields = ["name", "code"]
    filterset_fields = ["department"]


class BranchViewSet(TenantScopedMixin, viewsets.ModelViewSet):
    queryset = Branch.objects.select_related("course").all()
    serializer_class = BranchSerializer
    permission_classes = [IsAdminOrReadOnly]
    search_fields = ["name", "code"]
    filterset_fields = ["course"]


class SemesterViewSet(TenantScopedMixin, viewsets.ModelViewSet):
    queryset = Semester.objects.select_related("academic_year").all()
    serializer_class = SemesterSerializer
    permission_classes = [IsAdminOrReadOnly]
    search_fields = ["name"]
    filterset_fields = ["academic_year", "number", "is_current"]


class SectionViewSet(TenantScopedMixin, viewsets.ModelViewSet):
    queryset = Section.objects.select_related("branch", "semester").all()
    serializer_class = SectionSerializer
    permission_classes = [IsAdminOrReadOnly]
    search_fields = ["name"]
    filterset_fields = ["branch", "semester"]


class SubjectViewSet(TenantScopedMixin, viewsets.ModelViewSet):
    queryset = Subject.objects.select_related("department").all()
    serializer_class = SubjectSerializer
    permission_classes = [IsAdminOrReadOnly]
    search_fields = ["code", "name", "department__code", "department__name"]
    filterset_fields = ["department", "semester_number", "is_practical"]
    ordering_fields = ["code", "name", "semester_number"]
