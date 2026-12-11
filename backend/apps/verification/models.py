from django.conf import settings
from django.db import models
from apps.core.models import TimeStampedModel


class QRVerificationLog(TimeStampedModel):
    class VerificationStatus(models.TextChoices):
        VALID = "VALID", "Valid Hall Ticket"
        INVALID = "INVALID", "Invalid Hall Ticket"
        WRONG_SESSION = "WRONG_SESSION", "Wrong Examination Session"
        WRONG_HALL = "WRONG_HALL", "Wrong Examination Hall"
        ALREADY_CHECKED_IN = "ALREADY_CHECKED_IN", "Already Checked In"
        NOT_ELIGIBLE = "NOT_ELIGIBLE", "Student Not Eligible"
        REVOKED = "REVOKED", "Revoked Hall Ticket"

    institution = models.ForeignKey("institutions.Institution", on_delete=models.CASCADE, related_name="qr_verification_logs")
    hall_ticket = models.ForeignKey("hall_tickets.HallTicket", on_delete=models.SET_NULL, null=True, blank=True, related_name="verification_logs")
    exam_session = models.ForeignKey("examinations.ExamSession", on_delete=models.CASCADE, null=True, blank=True, related_name="verification_logs")
    hall = models.ForeignKey("halls.ExaminationHall", on_delete=models.SET_NULL, null=True, blank=True)
    scanned_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    scanned_token_preview = models.CharField(max_length=120, blank=True, default="")
    registration_number_entered = models.CharField(max_length=64, blank=True, default="")
    status = models.CharField(max_length=32, choices=VerificationStatus.choices, db_index=True)
    message = models.TextField()
    scanned_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-scanned_at"]
