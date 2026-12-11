from django.db import models
from apps.core.models import TimeStampedModel


class HallTicket(TimeStampedModel):
    class Status(models.TextChoices):
        ACTIVE = "ACTIVE", "Active"
        REVOKED = "REVOKED", "Revoked"
        EXPIRED = "EXPIRED", "Expired"

    institution = models.ForeignKey("institutions.Institution", on_delete=models.CASCADE, related_name="hall_tickets")
    examination = models.ForeignKey("examinations.Examination", on_delete=models.CASCADE, related_name="hall_tickets")
    student = models.ForeignKey("students.Student", on_delete=models.CASCADE, related_name="hall_tickets")
    ticket_number = models.CharField(max_length=64, unique=True, db_index=True)
    qr_token = models.TextField()
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.ACTIVE, db_index=True)
    issued_at = models.DateTimeField(auto_now_add=True)
    revoked_reason = models.TextField(blank=True, default="")
    pdf_generated_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-issued_at"]
        constraints = [
            models.UniqueConstraint(fields=["examination", "student"], name="uniq_hall_ticket_exam_student"),
        ]

    def __str__(self):
        return f"{self.ticket_number} ({self.student.registration_number})"
