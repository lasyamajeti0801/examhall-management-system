from rest_framework.routers import DefaultRouter
from .views import AllocationRunViewSet, AllocationVersionViewSet, SeatingAllocationViewSet

router = DefaultRouter()
router.register("runs", AllocationRunViewSet, basename="allocation-runs")
router.register("versions", AllocationVersionViewSet, basename="allocation-versions")
router.register("", SeatingAllocationViewSet, basename="seating-allocations")
urlpatterns = router.urls
