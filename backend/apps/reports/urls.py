from django.urls import path
from .views import GenerateReportView, ReportsCatalogView

urlpatterns = [
    path("", ReportsCatalogView.as_view(), name="reports-catalog"),
    path("<str:report_type>/", GenerateReportView.as_view(), name="reports-generate"),
]
