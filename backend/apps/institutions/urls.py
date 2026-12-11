from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import InstitutionViewSet, CampusViewSet, SystemSettingViewSet

inst_router = DefaultRouter()
inst_router.register("", InstitutionViewSet, basename="institutions")

campus_router = DefaultRouter()
campus_router.register("", CampusViewSet, basename="campuses")

settings_router = DefaultRouter()
settings_router.register("", SystemSettingViewSet, basename="settings")
