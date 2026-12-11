from django.urls import include, path
from rest_framework.routers import DefaultRouter
from .views import PublicVerifyHallTicketView, QRVerificationLogViewSet, VerifyHallTicketView

router = DefaultRouter()
router.register("logs", QRVerificationLogViewSet, basename="verification-logs")

urlpatterns = [
    path("scan/", VerifyHallTicketView.as_view(), name="verify-scan"),
    path("public-check/", PublicVerifyHallTicketView.as_view(), name="verify-public"),
    path("", include(router.urls)),
]
