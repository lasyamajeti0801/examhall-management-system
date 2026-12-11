from rest_framework.routers import DefaultRouter
from .views import AttendanceCorrectionViewSet, AttendanceViewSet

router = DefaultRouter()
router.register("corrections", AttendanceCorrectionViewSet, basename="attendance-corrections")
router.register("", AttendanceViewSet, basename="attendance")
urlpatterns = router.urls
