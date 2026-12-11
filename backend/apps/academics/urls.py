from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    AcademicYearViewSet,
    BranchViewSet,
    CourseViewSet,
    DepartmentViewSet,
    SectionViewSet,
    SemesterViewSet,
    SubjectViewSet,
)

dept_router = DefaultRouter()
dept_router.register("", DepartmentViewSet, basename="departments")

subj_router = DefaultRouter()
subj_router.register("", SubjectViewSet, basename="subjects")

acad_router = DefaultRouter()
acad_router.register("academic-years", AcademicYearViewSet, basename="academic-years")
acad_router.register("courses", CourseViewSet, basename="courses")
acad_router.register("branches", BranchViewSet, basename="branches")
acad_router.register("semesters", SemesterViewSet, basename="semesters")
acad_router.register("sections", SectionViewSet, basename="sections")
