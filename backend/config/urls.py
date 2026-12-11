from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

from apps.academics.urls import acad_router, dept_router, subj_router
from apps.core.views import HealthCheckView, TaskStatusView
from apps.examinations.urls import exam_router, session_router
from apps.halls.urls import hall_router, layout_router
from apps.institutions.urls import campus_router, inst_router, settings_router

api_v1_patterns = [
    path("health/", HealthCheckView.as_view(), name="health-check"),
    path("tasks/<str:task_id>/", TaskStatusView.as_view(), name="task-status"),
    path("auth/", include("apps.accounts.urls")),
    path("users/", include("apps.accounts.user_urls")),
    path("institutions/", include(inst_router.urls)),
    path("campuses/", include(campus_router.urls)),
    path("settings/", include(settings_router.urls)),
    path("departments/", include(dept_router.urls)),
    path("subjects/", include(subj_router.urls)),
    path("academics/", include(acad_router.urls)),
    path("students/", include("apps.students.urls")),
    path("faculty/", include("apps.faculty.urls")),
    path("examinations/", include(exam_router.urls)),
    path("exam-sessions/", include(session_router.urls)),
    path("halls/", include(hall_router.urls)),
    path("hall-layouts/", include(layout_router.urls)),
    path("scheduling/", include("apps.scheduling.urls")),
    path("seating/", include("apps.seating.urls")),
    path("optimization/", include("apps.optimization.urls")),
    path("invigilation/", include("apps.invigilation.urls")),
    path("hall-tickets/", include("apps.hall_tickets.urls")),
    path("verification/", include("apps.verification.urls")),
    path("attendance/", include("apps.attendance.urls")),
    path("incidents/", include("apps.incidents.urls")),
    path("grievances/", include("apps.grievances.urls")),
    path("notifications/", include("apps.notifications.urls")),
    path("assistant/", include("apps.assistant.urls")),
    path("analytics/", include("apps.analytics.urls")),
    path("reports/", include("apps.reports.urls")),
    path("audit-logs/", include("apps.audit.urls")),
]

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/v1/", include(api_v1_patterns)),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
