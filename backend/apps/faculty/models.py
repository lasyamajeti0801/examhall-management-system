from django.conf import settings
from django.db import models
from apps.core.models import TimeStampedModel


class Faculty(TimeStampedModel):
    institution = models.ForeignKey("institutions.Institution", on_delete=models.CASCADE, related_name="faculty_members")
    campus = models.ForeignKey("institutions.Campus", on_delete=models.SET_NULL, null=True, blank=True, related_name="faculty_members")
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="faculty_profile")

    faculty_id = models.CharField(max_length=64, db_index=True)
    full_name = models.CharField(max_length=255)
    department = models.ForeignKey("academics.Department", on_delete=models.CASCADE, related_name="faculty_members")
    designation = models.CharField(max_length=120, default="Assistant Professor")
    email = models.EmailField()
    phone = models.CharField(max_length=30, blank=True, default="")
    is_available = models.BooleanField(default=True, db_index=True)
    max_daily_workload = models.PositiveSmallIntegerField(default=2)
    max_weekly_workload = models.PositiveSmallIntegerField(default=6)
    preferred_building_code = models.CharField(max_length=50, blank=True, default="")

    class Meta:
        ordering = ["full_name"]
        verbose_name_plural = "Faculty"
        constraints = [
            models.UniqueConstraint(fields=["institution", "faculty_id"], name="uniq_faculty_id_per_inst"),
        ]

    def __str__(self):
        return f"{self.faculty_id} - {self.full_name}"


class FacultyAvailability(TimeStampedModel):
    institution = models.ForeignKey("institutions.Institution", on_delete=models.CASCADE, related_name="faculty_availabilities")
    faculty = models.ForeignKey(Faculty, on_delete=models.CASCADE, related_name="availabilities")
    date = models.DateField(db_index=True)
    start_time = models.TimeField()
    end_time = models.TimeField()
    is_available = models.BooleanField(default=True)
    notes = models.CharField(max_length=255, blank=True, default="")

    class Meta:
        ordering = ["date", "start_time"]


class FacultyLeave(TimeStampedModel):
    class LeaveStatus(models.TextChoices):
        PENDING = "PENDING", "Pending"
        APPROVED = "APPROVED", "Approved"
        REJECTED = "REJECTED", "Rejected"

    institution = models.ForeignKey("institutions.Institution", on_delete=models.CASCADE, related_name="faculty_leaves")
    faculty = models.ForeignKey(Faculty, on_delete=models.CASCADE, related_name="leaves")
    start_date = models.DateField()
    end_date = models.DateField()
    reason = models.TextField()
    status = models.CharField(max_length=20, choices=LeaveStatus.choices, default=LeaveStatus.PENDING, db_index=True)
    approved_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)

    class Meta:
        ordering = ["-start_date"]
