import uuid
from django.conf import settings
from django.db import models
from apps.core.models import TimeStampedModel


class Grievance(TimeStampedModel):
    class Category(models.TextChoices):
        HALL_TICKET = "HALL_TICKET", "Incorrect Hall Ticket Details"
        MISSING_SUBJECT = "MISSING_SUBJECT", "Missing Examination Subject"
        SEATING = "SEATING", "Incorrect Seating Allocation"
        ACCESSIBILITY = "ACCESSIBILITY", "Accessibility Requirement"
        SCHEDULE_CONFLICT = "SCHEDULE_CONFLICT", "Schedule Conflict"
        ATTENDANCE = "ATTENDANCE", "Attendance Discrepancy"
        OTHER = "OTHER", "Other"

    class Priority(models.TextChoices):
        LOW = "LOW", "Low"
        MEDIUM = "MEDIUM", "Medium"
        HIGH = "HIGH", "High"
        URGENT = "URGENT", "Urgent"

    class Status(models.TextChoices):
        OPEN = "OPEN", "Open"
        IN_PROGRESS = "IN_PROGRESS", "In Progress"
        RESOLVED = "RESOLVED", "Resolved"
        REJECTED = "REJECTED", "Rejected"

    institution = models.ForeignKey("institutions.Institution", on_delete=models.CASCADE, related_name="grievances")
    ticket_id = models.CharField(max_length=40, unique=True, db_index=True)
    student = models.ForeignKey("students.Student", on_delete=models.CASCADE, related_name="grievances")
    category = models.CharField(max_length=32, choices=Category.choices, default=Category.OTHER)
    subject_title = models.CharField(max_length=255)
    description = models.TextField()
    priority = models.CharField(max_length=20, choices=Priority.choices, default=Priority.MEDIUM)
    attachment = models.FileField(upload_to="grievances/attachments/", null=True, blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.OPEN, db_index=True)
    assigned_to = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    resolution_remarks = models.TextField(blank=True, default="")
    resolved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def save(self, *args, **kwargs):
        if not self.ticket_id:
            self.ticket_id = f"GRV-{uuid.uuid4().hex[:8].upper()}"
        super().save(*args, **kwargs)
