from rest_framework.routers import DefaultRouter
from .views import StudentSubjectRegistrationViewSet, StudentViewSet

router = DefaultRouter()
router.register("subject-registrations", StudentSubjectRegistrationViewSet, basename="student-subject-registrations")
router.register("", StudentViewSet, basename="students")
urlpatterns = router.urls
