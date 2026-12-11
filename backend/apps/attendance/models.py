from django.conf import settings
from django.db import models
from apps.core.models import TimeStampedModel


class Attendance(TimeStampedModel):
    class Status(models.TextChoices):
        PRESENT = "PRESENT", "Present"
        ABSENT = "ABSENT", "Absent"
        LATE = "LATE", "Late"
        EXCUSED = "EXCUSED", "Excused"
        MALPRACTICE = "MALPRACTICE", "Malpractice Reported"

    class MarkedVia(models.TextChoices):
        QR = "QR", "QR Scan"
        MANUAL = "MANUAL", "Manual"
        BULK = "BULK", "Bulk Update"

    institution = models.ForeignKey("institutions.Institution", on_delete=models.CASCADE, related_name="attendances")
    exam_session = models.ForeignKey("examinations.ExamSession", on_delete=models.CASCADE, related_name="attendances")
    student = models.ForeignKey("students.Student", on_delete=models.CASCADE, related_name="attendances")
    hall = models.ForeignKey("halls.ExaminationHall", on_delete=models.SET_NULL, null=True, blank=True, related_name="attendances")
    seat = models.ForeignKey("halls.Seat", on_delete=models.SET_NULL, null=True, blank=True, related_name="attendances")
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PRESENT, db_index=True)
    marked_via = models.CharField(max_length=20, choices=MarkedVia.choices, default=MarkedVia.MANUAL)
    marked_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    marked_at = models.DateTimeField(auto_now_add=True)
    remarks = models.TextField(blank=True, default="")

    class Meta:
        ordering = ["-marked_at"]
        constraints = [
            models.UniqueConstraint(fields=["exam_session", "student"], name="uniq_attendance_student_session"),
        ]


class AttendanceCorrectionRequest(TimeStampedModel):
    class RequestStatus(models.TextChoices):
        PENDING = "PENDING", "Pending"
        APPROVED = "APPROVED", "Approved"
        REJECTED = "REJECTED", "Rejected"

    institution = models.ForeignKey("institutions.Institution", on_delete=models.CASCADE, related_name="attendance_corrections")
    attendance = models.ForeignKey(Attendance, on_delete=models.CASCADE, related_name="correction_requests")
    requested_status = models.CharField(max_length=20, choices=Attendance.Status.choices)
    reason = models.TextField()
    requested_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="attendance_corrections_requested")
    status = models.CharField(max_length=20, choices=RequestStatus.choices, default=RequestStatus.PENDING, db_index=True)
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="attendance_corrections_reviewed"
    )
    review_remarks = models.TextField(blank=True, default="")
    reviewed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
