from rest_framework.routers import DefaultRouter
from .views import BuildingViewSet, ExaminationHallViewSet, HallAvailabilityViewSet, HallLayoutViewSet

hall_router = DefaultRouter()
hall_router.register("buildings", BuildingViewSet, basename="buildings")
hall_router.register("availabilities", HallAvailabilityViewSet, basename="hall-availabilities")
hall_router.register("", ExaminationHallViewSet, basename="halls")

layout_router = DefaultRouter()
layout_router.register("", HallLayoutViewSet, basename="hall-layouts")
