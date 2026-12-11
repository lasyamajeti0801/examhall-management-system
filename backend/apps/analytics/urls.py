from django.urls import path
from .views import DashboardSummaryView, PredictiveInsightsView

urlpatterns = [
    path("dashboard/", DashboardSummaryView.as_view(), name="analytics-dashboard"),
    path("predictive/", PredictiveInsightsView.as_view(), name="analytics-predictive"),
]
