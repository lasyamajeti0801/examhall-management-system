from django.db import models
from django.db.models import Q
from apps.core.models import TimeStampedModel


class InvigilatorAssignment(TimeStampedModel):
    class DutyRole(models.TextChoices):
        CHIEF = "CHIEF", "Chief Invigilator"
        INVIGILATOR = "INVIGILATOR", "Invigilator"
        RELIEVER = "RELIEVER", "Reliever"

    class Status(models.TextChoices):
        ASSIGNED = "ASSIGNED", "Assigned"
        ACCEPTED = "ACCEPTED", "Accepted"
        COMPLETED = "COMPLETED", "Completed"
        REPLACED = "REPLACED", "Replaced"
        CANCELLED = "CANCELLED", "Cancelled"

    institution = models.ForeignKey("institutions.Institution", on_delete=models.CASCADE, related_name="invigilation_assignments")
    exam_session = models.ForeignKey("examinations.ExamSession", on_delete=models.CASCADE, related_name="invigilation_assignments")
    hall = models.ForeignKey("halls.ExaminationHall", on_delete=models.CASCADE, related_name="invigilation_assignments")
    faculty = models.ForeignKey("faculty.Faculty", on_delete=models.CASCADE, related_name="invigilation_assignments")
    role = models.CharField(max_length=20, choices=DutyRole.choices, default=DutyRole.INVIGILATOR)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.ASSIGNED, db_index=True)
    accepted_at = models.DateTimeField(null=True, blank=True)
    is_substitute = models.BooleanField(default=False)
    replaced_faculty = models.ForeignKey(
        "faculty.Faculty", on_delete=models.SET_NULL, null=True, blank=True, related_name="replaced_assignments"
    )
    notes = models.TextField(blank=True, default="")

    class Meta:
        ordering = ["exam_session__exam_date", "exam_session__start_time", "hall__hall_id"]
        constraints = [
            models.UniqueConstraint(
                fields=["exam_session", "faculty"],
                condition=Q(status__in=["ASSIGNED", "ACCEPTED", "COMPLETED"], is_deleted=False),
                name="uniq_active_faculty_per_session",
            ),
        ]

    def __str__(self):
        return f"{self.faculty.full_name} -> {self.hall.hall_id} ({self.exam_session.session_code})"
