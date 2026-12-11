from django.conf import settings
from django.db import models
from apps.core.models import TimeStampedModel


class Notification(TimeStampedModel):
    class Category(models.TextChoices):
        EXAM_REMINDER = "EXAM_REMINDER", "Exam Reminder"
        HALL_ALLOCATION = "HALL_ALLOCATION", "Hall Allocation"
        HALL_TICKET = "HALL_TICKET", "Hall Ticket"
        FACULTY_DUTY = "FACULTY_DUTY", "Faculty Duty"
        EMERGENCY = "EMERGENCY", "Emergency Alert"
        GRIEVANCE = "GRIEVANCE", "Grievance Update"
        INCIDENT = "INCIDENT", "Incident Alert"
        GENERAL = "GENERAL", "General"

    institution = models.ForeignKey("institutions.Institution", on_delete=models.CASCADE, related_name="notifications", null=True, blank=True)
    recipient = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notifications")
    title = models.CharField(max_length=255)
    message = models.TextField()
    category = models.CharField(max_length=32, choices=Category.choices, default=Category.GENERAL, db_index=True)
    link = models.CharField(max_length=255, blank=True, default="")
    is_read = models.BooleanField(default=False, db_index=True)
    read_at = models.DateTimeField(null=True, blank=True)
    metadata_json = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ["-created_at"]


class Announcement(TimeStampedModel):
    institution = models.ForeignKey("institutions.Institution", on_delete=models.CASCADE, related_name="announcements")
    title = models.CharField(max_length=255)
    message = models.TextField()
    target_roles = models.JSONField(default=list, blank=True)
    is_active = models.BooleanField(default=True, db_index=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    expires_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
