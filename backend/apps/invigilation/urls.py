from rest_framework.routers import DefaultRouter
from .views import InvigilatorAssignmentViewSet

router = DefaultRouter()
router.register("", InvigilatorAssignmentViewSet, basename="invigilation")
urlpatterns = router.urls
