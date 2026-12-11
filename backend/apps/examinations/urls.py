from rest_framework.routers import DefaultRouter
from .views import (
    ExaminationRegistrationViewSet,
    ExaminationTypeViewSet,
    ExaminationViewSet,
    ExamSessionViewSet,
)

exam_router = DefaultRouter()
exam_router.register("types", ExaminationTypeViewSet, basename="examination-types")
exam_router.register("registrations", ExaminationRegistrationViewSet, basename="examination-registrations")
exam_router.register("", ExaminationViewSet, basename="examinations")

session_router = DefaultRouter()
session_router.register("", ExamSessionViewSet, basename="exam-sessions")
