from django.conf import settings
from django.db import models
from apps.core.models import TimeStampedModel


class MalpracticeIncident(TimeStampedModel):
    class ReviewStatus(models.TextChoices):
        REPORTED = "REPORTED", "Reported"
        UNDER_REVIEW = "UNDER_REVIEW", "Under Review"
        INVESTIGATION = "INVESTIGATION", "Investigation"
        RESOLVED = "RESOLVED", "Resolved"
        DISMISSED = "DISMISSED", "Dismissed"

    institution = models.ForeignKey("institutions.Institution", on_delete=models.CASCADE, related_name="incidents")
    exam_session = models.ForeignKey("examinations.ExamSession", on_delete=models.CASCADE, related_name="incidents")
    student = models.ForeignKey("students.Student", on_delete=models.CASCADE, related_name="incidents")
    hall = models.ForeignKey("halls.ExaminationHall", on_delete=models.SET_NULL, null=True, blank=True)
    seat = models.ForeignKey("halls.Seat", on_delete=models.SET_NULL, null=True, blank=True)
    incident_type = models.CharField(max_length=120)
    description = models.TextField()
    evidence_file = models.FileField(upload_to="incidents/evidence/", null=True, blank=True)
    evidence_notes = models.TextField(blank=True, default="")
    reported_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="reported_incidents")
    status = models.CharField(max_length=20, choices=ReviewStatus.choices, default=ReviewStatus.REPORTED, db_index=True)
    admin_remarks = models.TextField(blank=True, default="")
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="reviewed_incidents"
    )
    incident_timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-incident_timestamp"]


class ExaminationCompletionReport(TimeStampedModel):
    institution = models.ForeignKey("institutions.Institution", on_delete=models.CASCADE, related_name="completion_reports")
    exam_session = models.ForeignKey("examinations.ExamSession", on_delete=models.CASCADE, related_name="completion_reports")
    hall = models.ForeignKey("halls.ExaminationHall", on_delete=models.CASCADE, related_name="completion_reports")
    submitted_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    total_expected = models.PositiveIntegerField(default=0)
    total_present = models.PositiveIntegerField(default=0)
    total_absent = models.PositiveIntegerField(default=0)
    incidents_count = models.PositiveIntegerField(default=0)
    answer_scripts_collected = models.PositiveIntegerField(default=0)
    remarks = models.TextField(blank=True, default="")
    emergency_assistance_requested = models.BooleanField(default=False)
    emergency_notes = models.TextField(blank=True, default="")
    submitted_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-submitted_at"]
        constraints = [
            models.UniqueConstraint(fields=["exam_session", "hall"], name="uniq_completion_report_session_hall"),
        ]
