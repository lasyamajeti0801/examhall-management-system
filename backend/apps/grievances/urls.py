from rest_framework.routers import DefaultRouter
from .views import GrievanceViewSet

router = DefaultRouter()
router.register("", GrievanceViewSet, basename="grievances")
urlpatterns = router.urls
