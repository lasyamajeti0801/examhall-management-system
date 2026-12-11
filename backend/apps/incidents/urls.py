from rest_framework.routers import DefaultRouter
from .views import CompletionReportViewSet, MalpracticeIncidentViewSet

router = DefaultRouter()
router.register("completion-reports", CompletionReportViewSet, basename="completion-reports")
router.register("", MalpracticeIncidentViewSet, basename="incidents")
urlpatterns = router.urls
