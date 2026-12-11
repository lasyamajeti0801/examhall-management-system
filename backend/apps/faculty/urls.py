from rest_framework.routers import DefaultRouter
from .views import FacultyAvailabilityViewSet, FacultyLeaveViewSet, FacultyViewSet

router = DefaultRouter()
router.register("availabilities", FacultyAvailabilityViewSet, basename="faculty-availabilities")
router.register("leaves", FacultyLeaveViewSet, basename="faculty-leaves")
router.register("", FacultyViewSet, basename="faculty")
urlpatterns = router.urls
