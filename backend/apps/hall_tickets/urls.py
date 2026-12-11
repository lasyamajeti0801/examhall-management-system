from rest_framework.routers import DefaultRouter
from .views import HallTicketViewSet

router = DefaultRouter()
router.register("", HallTicketViewSet, basename="hall-tickets")
urlpatterns = router.urls
