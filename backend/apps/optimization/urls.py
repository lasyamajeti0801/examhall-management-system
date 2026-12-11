from django.urls import include, path
from rest_framework.routers import DefaultRouter
from .views import (
    CompareAlgorithmsView,
    EmergencyReallocateView,
    OptimizationConfigurationViewSet,
    RunSeatingAllocationView,
)

router = DefaultRouter()
router.register("configs", OptimizationConfigurationViewSet, basename="optimization-configs")

urlpatterns = [
    path("run/", RunSeatingAllocationView.as_view(), name="optimization-run"),
    path("compare/", CompareAlgorithmsView.as_view(), name="optimization-compare"),
    path("emergency-reallocate/", EmergencyReallocateView.as_view(), name="optimization-emergency"),
    path("", include(router.urls)),
]
