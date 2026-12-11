from django.db import connection
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from celery.result import AsyncResult


class HealthCheckView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        db_ok = True
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
        except Exception:
            db_ok = False
        return Response({"status": "healthy" if db_ok else "degraded", "database": db_ok, "service": "ExamSphere API"})


class TaskStatusView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, task_id):
        res = AsyncResult(task_id)
        return Response({
            "task_id": task_id,
            "state": res.state,
            "ready": res.ready(),
            "result": res.result if res.ready() and not res.failed() else None,
            "error": str(res.result) if res.failed() else None,
        })
