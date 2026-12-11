from django.urls import path
from .views import ExamAssistantView

urlpatterns = [
    path("ask/", ExamAssistantView.as_view(), name="exam-assistant-ask"),
]
