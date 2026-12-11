from django.urls import re_path
from .consumers import ExamEventsConsumer

websocket_urlpatterns = [
    re_path(r"^ws/events/$", ExamEventsConsumer.as_asgi()),
]
